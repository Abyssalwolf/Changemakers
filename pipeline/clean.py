"""Step 2 (code): apply the confirmed data map and build clean tables in DuckDB.

No LLM here except event extraction from the chat. Every merge, match and gap
is recorded so the website can show it under "Data health".
"""
import datetime as dt
import pathlib
import re

import duckdb
import pandas as pd
from rapidfuzz import fuzz

HONORIFICS = ("tai", "bhau", "rao", "bai", "ji")


def _norm_name(s):
    s = re.sub(r"[^a-z\s]", " ", str(s).lower())
    toks = s.split()
    out = []
    for i, t in enumerate(toks):
        if i == 0:
            for h in HONORIFICS:
                if t.endswith(h) and len(t) > len(h) + 2:
                    t = t[: -len(h)]
        out.append(t)
    return out


def same_name(a, b):
    """True if two spellings plausibly name the same person: 'Sunita Pawar' ~
    'Sunita Pawaar' ~ 'S. Pawar' ~ 'Sunitatai Pawar' ~ 'SUNITA PAWAR' ~ 'Sunita P.'"""
    ta, tb = _norm_name(a), _norm_name(b)
    if len(ta) < 2 or len(tb) < 2:
        return False
    fa, la, fb, lb = ta[0], ta[-1], tb[0], tb[-1]

    def part(x, y):
        if len(x) == 1 or len(y) == 1:
            return x[0] == y[0]
        return fuzz.ratio(x, y) >= 80

    return part(fa, fb) and part(la, lb)


class Cleaner:
    def __init__(self, data_dir: pathlib.Path, data_map: dict, programme: dict):
        self.dir = data_dir
        self.map = data_map
        self.prog = programme
        self.issues = []      # things Meera should know about the data
        self.merges = []      # repeat learners linked
        self.matches = []     # paper results linked to learners by name
        self.alias = {}
        for c in data_map.get("centres", []):
            self.alias[c["name"].strip().lower()] = c["name"]
            for a in c.get("aliases", []):
                self.alias[a.strip().lower()] = c["name"]

    # ---------------------------------------------------------------- helpers
    def files(self, kind):
        return [f for f in self.map["files"] if f["kind"] == kind]

    @staticmethod
    def col(fm, role):
        return next((c["column"] for c in fm.get("columns", []) if c["role"] == role), None)

    @staticmethod
    def values(fm):
        return {v["raw"].strip().lower(): v["meaning"] for v in fm.get("values", [])}

    def centre(self, raw, where):
        key = str(raw).strip().lower()
        if key in self.alias:
            return self.alias[key]
        self.issues.append({"type": "unknown_centre", "detail": f"'{raw}' in {where} is not a known centre"})
        return str(raw).strip()

    def read(self, fm):
        return pd.read_csv(self.dir / fm["file"], dtype=str, keep_default_na=False)

    @staticmethod
    def parse_date(s, fmt):
        s = str(s).strip()
        if not s:
            return None
        for f in [fmt, "%d-%m-%Y", "%d/%m/%Y", "%d/%m/%Y %H:%M:%S", "%Y-%m-%d"]:
            if not f:
                continue
            try:
                return dt.datetime.strptime(s, f).date()
            except ValueError:
                pass
        return None

    # ---------------------------------------------------------------- tables
    def learners(self):
        rows = []
        for fm in self.files("enrolment"):
            df = self.read(fm)
            c = lambda r: self.col(fm, r)
            for _, r in df.iterrows():
                rows.append(dict(
                    learner_id=r[c("learner_id")].strip(), name=r[c("name")].strip(),
                    gender=r[c("gender")].strip().upper()[:1] if c("gender") else None,
                    age=int(r[c("age")]) if c("age") and r[c("age")].strip().isdigit() else None,
                    phone=r[c("phone")].strip() if c("phone") else None,
                    centre=self.centre(r[c("centre")], fm["file"]),
                    batch=int(re.sub(r"\D", "", r[c("batch")]) or 0),
                    enrol_date=self.parse_date(r[c("enrol_date")], fm.get("date_format")) if c("enrol_date") else None,
                    source_file=fm["file"]))
        L = pd.DataFrame(rows)
        self.enrolment_rows = len(L)
        # repeat learners: same centre + same phone + plausibly the same name
        L = L.sort_values(["enrol_date", "learner_id"]).reset_index(drop=True)
        L["person_id"] = L["learner_id"]
        for (_, phone), g in L.groupby(["centre", "phone"]):
            if not phone or len(g) < 2:
                continue
            first = g.iloc[0]
            for i, r in g.iloc[1:].iterrows():
                if same_name(first["name"], r["name"]):
                    L.at[i, "person_id"] = first["learner_id"]
                    self.merges.append({"learner_id": r["learner_id"], "name": r["name"],
                                        "same_as": first["learner_id"], "same_as_name": first["name"],
                                        "centre": r["centre"], "why": "same phone, same centre, similar name"})
                else:
                    self.issues.append({"type": "possible_repeat", "detail":
                                        f"{r['learner_id']} '{r['name']}' shares a phone with {first['learner_id']} "
                                        f"'{first['name']}' at {r['centre']} but the names differ. Not merged."})
        L["is_repeat"] = L["person_id"] != L["learner_id"]
        return L

    def attendance(self, L):
        att, sessions = [], []
        tracked = set()
        for fm in self.files("attendance_per_learner"):
            df = self.read(fm)
            vals = self.values(fm)
            idc, cc, bc = self.col(fm, "learner_id"), self.col(fm, "centre"), self.col(fm, "batch")
            for _, r in df.iterrows():
                centre = self.centre(r[cc], fm["file"])
                batch = int(re.sub(r"\D", "", r[bc]) or 0)
                tracked.add((centre, batch))
                for k, sc in enumerate(fm["session_columns"], start=1):
                    meaning = vals.get(r[sc].strip().lower())
                    if meaning is None:
                        self.issues.append({"type": "unknown_code", "detail": f"'{r[sc]}' in {fm['file']} column {sc}"})
                    att.append(dict(learner_id=r[idc].strip(), centre=centre, batch=batch, session=k,
                                    status=meaning or "unknown"))
        A = pd.DataFrame(att, columns=["learner_id", "centre", "batch", "session", "status"])
        if len(A):
            g = A.groupby(["centre", "batch", "session"])
            for (centre, batch, k), grp in g:
                cancelled = (grp["status"] == "cancelled").all()
                sessions.append(dict(centre=centre, batch=batch, session=k, date=None, held=not cancelled,
                                     present=None if cancelled else int((grp["status"] == "present").sum()),
                                     tracking="per_learner"))
        for fm in self.files("attendance_headcount"):
            df = self.read(fm)
            vals = self.values(fm)
            cc, bc, sc = self.col(fm, "centre"), self.col(fm, "batch"), self.col(fm, "session")
            pc, dc = self.col(fm, "present_count"), self.col(fm, "date")
            for _, r in df.iterrows():
                raw = r[pc].strip()
                cancelled = vals.get(raw.lower()) == "cancelled" or not raw.isdigit()
                sessions.append(dict(centre=self.centre(r[cc], fm["file"]), batch=int(re.sub(r"\D", "", r[bc]) or 0),
                                     session=int(re.sub(r"\D", "", r[sc]) or 0),
                                     date=self.parse_date(r[dc], fm.get("date_format")) if dc else None,
                                     held=not cancelled, present=None if cancelled else int(raw),
                                     tracking="headcount_only"))
        S = pd.DataFrame(sessions)
        # all centres share one timetable, so per-learner sessions borrow dates from the headcount sheet
        known = S.dropna(subset=["date"]).drop_duplicates(["batch", "session"]).set_index(["batch", "session"])["date"]
        S["date"] = [d if d is not None else known.get((b, k)) for d, b, k in zip(S["date"], S["batch"], S["session"])]

        # per-learner attendance summary, over sessions that were actually held
        L["attendance_tracking"] = [("per_learner" if (c, b) in tracked else "headcount_only")
                                    for c, b in zip(L["centre"], L["batch"])]
        held_a = A[A["status"] != "cancelled"].sort_values(["learner_id", "session"])
        summ = {}
        for lid, grp in held_a.groupby("learner_id"):
            run = best = 0
            for s in grp["status"]:
                run = run + 1 if s == "absent" else 0
                best = max(best, run)
            summ[lid] = (len(grp), int((grp["status"] == "present").sum()), best)
        L["sessions_held"] = [summ.get(i, (None,))[0] for i in L["learner_id"]]
        L["sessions_attended"] = [summ.get(i, (None, None))[1] for i in L["learner_id"]]
        L["max_consecutive_absences"] = [summ.get(i, (None, None, None))[2] for i in L["learner_id"]]
        return A, S

    def skill_checks(self, L):
        rule = self.prog["pass_rule"]["independent_tasks_needed"]
        results, checks = [], []
        for fm in self.files("skill_check"):
            df = self.read(fm)
            vals = self.values(fm)
            idc, nc = self.col(fm, "learner_id"), self.col(fm, "name")
            cc, bc = self.col(fm, "centre"), self.col(fm, "batch")
            for _, r in df.iterrows():
                centre = self.centre(r[cc], fm["file"])
                batch = int(re.sub(r"\D", "", r[bc]) or 0)
                name = r[nc].strip() if nc else ""
                lid, how = None, None
                if idc and r[idc].strip() in set(L["learner_id"]):
                    lid, how = r[idc].strip(), "learner ID"
                else:
                    pool = L[(L["centre"] == centre) & (L["batch"] == batch)]
                    hits = [x for x, n in zip(pool["learner_id"], pool["name"]) if same_name(n, name)]
                    if len(hits) == 1:
                        lid, how = hits[0], "name match"
                        self.matches.append({"name_on_form": name, "learner_id": lid, "centre": centre, "batch": batch,
                                             "matched_name": pool.loc[pool["learner_id"] == lid, "name"].iloc[0]})
                    else:
                        self.issues.append({"type": "unmatched_result", "detail":
                                            f"Skill check for '{name}' ({centre}, batch {batch}) matches "
                                            f"{len(hits)} learners. Kept, but not linked."})
                counts = {"independent": 0, "with_help": 0, "not_done": 0}
                for tc in fm["task_columns"]:
                    meaning = vals.get(r[tc["column"]].strip().lower(), "unknown")
                    if meaning in counts:
                        counts[meaning] += 1
                    else:
                        self.issues.append({"type": "unknown_code", "detail": f"'{r[tc['column']]}' in {fm['file']}"})
                    results.append(dict(learner_id=lid, name_on_form=name, centre=centre, batch=batch,
                                        task=tc["task"], outcome=meaning))
                checks.append(dict(learner_id=lid, name_on_form=name, centre=centre, batch=batch,
                                   independent_tasks=counts["independent"], with_help_tasks=counts["with_help"],
                                   not_done_tasks=counts["not_done"], passed=counts["independent"] >= rule,
                                   matched_by=how, source_file=fm["file"]))
        C = pd.DataFrame(checks)
        R = pd.DataFrame(results)
        linked = C.dropna(subset=["learner_id"]).drop_duplicates("learner_id").set_index("learner_id")
        L["check_status"] = ["passed" if i in linked.index and linked.at[i, "passed"] else
                             "not_passed" if i in linked.index else "not_checked" for i in L["learner_id"]]
        return C, R

    def run(self, db_path, events=None, headcount_posts=None):
        L = self.learners()
        A, S = self.attendance(L)
        C, R = self.skill_checks(L)
        db_path = pathlib.Path(db_path)
        if db_path.exists():
            db_path.unlink()
        con = duckdb.connect(str(db_path))
        for name, df in [("learners", L), ("attendance", A), ("sessions", S), ("skill_checks", C),
                         ("skill_results", R), ("events", pd.DataFrame(events or [])),
                         ("whatsapp_headcounts", pd.DataFrame(headcount_posts or []))]:
            if len(df):
                con.register("tmp_df", df)
                con.execute(f"CREATE TABLE {name} AS SELECT * FROM tmp_df")
                con.unregister("tmp_df")
        con.close()
        return dict(learners=L, attendance=A, sessions=S, checks=C, results=R)


# ---------------------------------------------------------------- chat events (LLM)
def extract_events(chat_path: pathlib.Path, centres: list, ask_json):
    lines = chat_path.read_text(encoding="utf-8").splitlines()
    numbered = "\n".join(f"{i}: {l}" for i, l in enumerate(lines, start=1))
    prompt = f"""This is the facilitators' WhatsApp group of an NGO, exported to text. Each line starts with its
line number. Messages mix Marathi, Hindi and English, written in Latin script.
Known centres: {centres}. A sender's name often includes their centre.

{numbered}

Return JSON:
{{
 "events": [{{"line": <line number>, "date": "YYYY-MM-DD", "centre": "<centre name or null>",
              "kind": one of ["facilitator_change", "session_cancelled", "test_not_done", "attendance_issue",
                              "learner_note", "teaching_difficulty", "context", "reporting"],
              "summary": "<one plain English sentence, no numbers unless they are in the message>"}}],
 "headcount_posts": [{{"line": <line number>, "date": "YYYY-MM-DD", "centre": "<centre name>", "count": <int>}}]
}}
Rules: "events" are things a programme manager should know about (people leaving or joining, cancelled
sessions, missed tests, reasons for low attendance, repeat learners, difficulties, how numbers were
reported). Skip greetings, media placeholders and routine attendance posts. Put every message that
reports how many people came to a session in "headcount_posts". Dates are dd/mm/yy in the export.
Translate meaning faithfully; do not add facts that aren't in the message."""

    def validate(d):
        probs = []
        for e in d.get("events", []) + d.get("headcount_posts", []):
            if not isinstance(e.get("line"), int) or not (1 <= e["line"] <= len(lines)):
                probs.append(f"bad line number {e.get('line')}")
        return probs

    out = ask_json("chat_events", prompt, validate=validate)
    for e in out.get("events", []):
        e["message"] = lines[e["line"] - 1]
    for h in out.get("headcount_posts", []):
        h["message"] = lines[h["line"] - 1]
    return out.get("events", []), out.get("headcount_posts", []), lines
