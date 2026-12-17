"""Run the whole Programme Pulse pipeline and write site/results.js.

    python pipeline/run.py            # asks Meera's questions in the terminal
    python pipeline/run.py --yes      # demo: accept the tool's best guesses (recorded as such)
"""
import argparse
import datetime as dt
import json
import pathlib
import sys

import duckdb

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import llm  # noqa: E402
from analyse import core, explore, funder_claims, run_sql  # noqa: E402
from clean import Cleaner, extract_events  # noqa: E402
from read import build_map, confirm  # noqa: E402
from write import check, write_findings  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent


def step(msg):
    print(f"\n▸ {msg}", flush=True)


def code_gaps(con, events):
    """Gaps found by code, not the LLM: these are always shown."""
    gaps = []
    _, rows = run_sql(con, """SELECT centre, batch, COUNT(*) AS enrolled,
        SUM(CASE WHEN check_status <> 'not_checked' THEN 1 ELSE 0 END) AS checked
        FROM learners GROUP BY centre, batch HAVING checked = 0 ORDER BY centre, batch""")
    for r in rows:
        lines = [e["line"] for e in events if e.get("centre") == r["centre"]
                 and e.get("kind") in ("test_not_done", "facilitator_change", "session_cancelled")]
        gaps.append({"title": [{"t": f"No skill check results for {r['centre']}, batch {r['batch']}"}],
                     "body": [{"t": "None of the "}, {"v": r["enrolled"], "ok": True, "q": "G"},
                              {"t": " people enrolled in this batch have a result. Whether they learned anything "
                                    "is unknown, and these numbers have been left out, not estimated."}],
                     "why": "No results in any skill check file for this batch.",
                     "evidence_lines": lines, "evidence_queries": [], "explanations": [],
                     "next_step": [{"t": "Ask whether a test can still be done, or note the gap in reports."}]})
    _, rows = run_sql(con, """SELECT DISTINCT centre FROM learners WHERE attendance_tracking = 'headcount_only'
                              ORDER BY centre""")
    if rows:
        names = " and ".join(r["centre"] for r in rows)
        gaps.append({"title": [{"t": f"Who missed sessions at {names}"}],
                     "body": [{"t": f"{names} record only how many people came, not who. So any link between "
                                    "missed sessions and results can only be checked at the other centres."}],
                     "why": "Attendance at these centres is a headcount per session.",
                     "evidence_lines": [], "evidence_queries": [], "explanations": [],
                     "next_step": [{"t": "Consider a simple name-wise register (even a photo of it) at these centres."}]})
    return gaps


def sanity(con, cleaner, profiles, queries):
    checks = []

    def add(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    n_learners = con.execute("SELECT COUNT(*) FROM learners").fetchone()[0]
    enrol_rows = sum(p["rows"] for p in profiles if any(f["file"] == p["file"] and f["kind"] == "enrolment"
                                                         for f in cleaner.map["files"]))
    add("Every enrolment row is in the clean data", n_learners == enrol_rows,
        f"{n_learners} learners in clean data, {enrol_rows} rows in enrolment files")

    check_rows = sum(p["rows"] for p in profiles if any(f["file"] == p["file"] and f["kind"] == "skill_check"
                                                        for f in cleaner.map["files"]))
    n_checks, n_linked = con.execute("SELECT COUNT(*), COUNT(learner_id) FROM skill_checks").fetchone()
    add("Every skill check form is kept", n_checks == check_rows,
        f"{n_checks} of {check_rows} forms kept; {n_linked} linked to a learner, {n_checks - n_linked} could not be linked")

    a = con.execute("""SELECT SUM(CASE WHEN check_status='passed' THEN 1 ELSE 0 END),
        SUM(CASE WHEN check_status='not_passed' THEN 1 ELSE 0 END),
        SUM(CASE WHEN check_status='not_checked' THEN 1 ELSE 0 END), COUNT(*) FROM learners""").fetchone()
    add("Passed + not passed + not checked = enrolled", a[0] + a[1] + a[2] == a[3],
        f"{a[0]} + {a[1]} + {a[2]} = {a[3]}")

    try:
        rows = con.execute("""SELECT w.line, w.centre, w.date, w.count, s.present
            FROM whatsapp_headcounts w LEFT JOIN sessions s
            ON lower(s.centre) = lower(w.centre) AND CAST(s.date AS DATE) = CAST(w.date AS DATE)""").fetchall()
        matched = [r for r in rows if r[4] is not None]
        agree = [r for r in matched if int(r[3]) == int(r[4])]
        add("Headcounts posted on WhatsApp match the registers", len(agree) == len(matched) and matched,
            f"{len(agree)} of {len(matched)} WhatsApp headcounts match the register for that session"
            + (f"; differences at lines {[r[0] for r in matched if int(r[3]) != int(r[4])]}" if len(agree) != len(matched) else ""))
    except Exception as e:
        add("Headcounts posted on WhatsApp match the registers", False, f"Could not compare: {e}")

    errors = [q["id"] for q in queries.values() if q.get("error")]
    add("Every query ran", not errors, "All queries ran" if not errors else f"Failed: {errors}")
    return checks


class Cancelled(Exception):
    pass


def centre_coverage(con):
    """Per centre: what the cleaned data holds. Drawn on the map while the run is going."""
    rows = {}
    for sql, key in [
        ("SELECT centre, COUNT(*) FROM learners GROUP BY centre", "learners"),
        ("SELECT centre, SUM(CASE WHEN held THEN 1 ELSE 0 END) FROM sessions GROUP BY centre", "sessions"),
        ("SELECT centre, COUNT(*) FROM skill_checks GROUP BY centre", "checks"),
    ]:
        try:
            for c, n in con.execute(sql).fetchall():
                if c:
                    rows.setdefault(c, {"centre": c})[key] = int(n or 0)
        except Exception:
            pass
    return sorted(rows.values(), key=lambda r: r["centre"])


def run_pipeline(data_dir, out, emit=None, ask=None, cancelled=None, previous_map=None, write_site=True):
    """The whole pipeline. emit(event) reports progress; ask(questions) returns answers
    (None = accept best guesses, recorded as such); cancelled() is checked between steps."""
    data_dir, out = pathlib.Path(data_dir), pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    emit = emit or (lambda ev: None)
    llm.CALLS.clear()

    def stage(sid, text):
        if cancelled and cancelled():
            raise Cancelled()
        step(text)
        emit({"type": "step", "step": sid, "state": "start"})

    programme = json.loads((ROOT / "config" / "programme.json").read_text(encoding="utf-8"))
    prev = previous_map

    stage("read", "1. Reading the files (Gemini)")
    data_map, profiles = build_map(data_dir, programme, prev)
    for f in data_map["files"]:
        rows = next((p.get("rows", p.get("lines")) for p in profiles if p["file"] == f["file"]), None)
        emit({"type": "file", "file": f["file"], "kind": f["kind"], "description": f.get("description", ""), "rows": rows})
        print(f"  {f['file']}: {f['kind']}")
    emit({"type": "centres_named", "centres": data_map.get("centres", [])})
    emit({"type": "step", "step": "read", "state": "done"})

    stage("ask", "   Questions for the programme lead")
    rounds = 0
    while True:
        qs = data_map.get("questions", [])
        if ask is None:
            data_map = confirm(data_map, auto=True)
            break
        emit({"type": "questions", "questions": qs})
        answers = ask(qs) if qs else []
        by_id = {a["id"]: a for a in answers}
        confirmed = [{**q, "answer": by_id.get(q["id"], {}).get("answer", "yes"),
                      "correction": by_id.get(q["id"], {}).get("correction", ""), "by": "Programme lead"} for q in qs]
        data_map["confirmed"] = data_map.get("confirmed", []) + confirmed
        fixes = [c for c in confirmed if c["answer"] == "no" and c.get("correction")]
        if not fixes or rounds >= 1:
            break
        rounds += 1
        emit({"type": "log", "text": f"Re-reading the files with your {len(fixes)} correction(s)."})
        kept = data_map["confirmed"]
        data_map, profiles = build_map(data_dir, programme, {**data_map, "corrections_from_programme_lead": fixes})
        data_map["confirmed"] = kept
    (out / "data_map.json").write_text(json.dumps(data_map, ensure_ascii=False, indent=1), encoding="utf-8")
    emit({"type": "step", "step": "ask", "state": "done"})

    stage("clean", "2. Cleaning (code) + WhatsApp events (Gemini)")
    events, posts, chat_lines = [], [], []
    for f in data_map["files"]:
        if f["kind"] == "chat":
            e, p, chat_lines = extract_events(data_dir / f["file"], [c["name"] for c in data_map["centres"]], llm.ask_json)
            events += e
            posts += p
    cleaner = Cleaner(data_dir, data_map, programme)
    db = out / "pulse.duckdb"
    cleaner.run(db, events, posts)
    con = duckdb.connect(str(db), read_only=True)
    print(f"  {len(cleaner.merges)} repeat learners linked, {len(cleaner.matches)} paper results matched by name, "
          f"{len(cleaner.issues)} issues, {len(events)} events")
    emit({"type": "cleaned", "merges": len(cleaner.merges), "name_matches": len(cleaner.matches),
          "issues": cleaner.issues, "events": len(events), "example_merge": cleaner.merges[0] if cleaner.merges else None})
    emit({"type": "centres", "rows": centre_coverage(con)})
    emit({"type": "step", "step": "clean", "state": "done"})

    stage("analyse", "3. Analysing: fixed core (code) + exploration (Gemini plans, code runs)")
    queries = core(con)
    emit({"type": "queries", "queries": [{"id": q["id"], "title": q["title"], "by": q["by"]} for q in queries.values()]})
    seen = set(queries)
    explore(con, llm.ask_json, programme, queries, events)
    emit({"type": "queries", "queries": [{"id": q["id"], "title": q["title"], "by": q["by"]} for k, q in queries.items() if k not in seen]})
    seen = set(queries)
    report_text = "\n".join((data_dir / f["file"]).read_text(encoding="utf-8")
                            for f in data_map["files"] if f["kind"] == "report")
    funder = funder_claims(con, llm.ask_json, report_text, queries) if report_text else []
    emit({"type": "queries", "queries": [{"id": q["id"], "title": q["title"], "by": q["by"]} for k, q in queries.items() if k not in seen]})
    print(f"  {len(queries)} queries")
    emit({"type": "step", "step": "analyse", "state": "done"})

    stage("write", "4. Writing (Gemini, placeholders only)")
    gaps = code_gaps(con, events)
    draft, problems = write_findings(llm.ask_json, programme, queries, events, gaps, funder)
    emit({"type": "step", "step": "write", "state": "done"})

    stage("check", "5. Checking (code)")
    result = check(draft, queries, events, gaps, programme, problems)
    sanity_checks = sanity(con, cleaner, profiles, queries)
    for s in sanity_checks:
        print(f"  {'✓' if s['ok'] else '✗'} {s['name']}: {s['detail']}")
        emit({"type": "check", **s})
    print(f"  numbers verified: {result['numbers']['verified']}/{result['numbers']['total']}")

    used_lines = sorted({l for c in result["cards"] for l in c.get("evidence_lines", [])})
    payload = {
        "generated": dt.datetime.now().isoformat(timespec="minutes"),
        "programme": programme,
        "model": llm.models_used(),
        **result,
        "queries": queries,
        "events": events,
        "chat": {str(i): chat_lines[i - 1] for i in used_lines if 0 < i <= len(chat_lines)},
        "data_health": {
            "files": [{"file": f["file"], "kind": f["kind"], "description": f.get("description", ""),
                       "rows": next((p.get("rows", p.get("lines")) for p in profiles if p["file"] == f["file"]), None)}
                      for f in data_map["files"]],
            "centres": data_map["centres"],
            "questions": data_map.get("confirmed", []),
            "merges": cleaner.merges, "name_matches": len(cleaner.matches), "issues": cleaner.issues,
            "sanity": sanity_checks,
        },
        "llm_calls": list(llm.CALLS),
    }
    (out / "results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    if write_site:
        site = ROOT / "site"
        site.mkdir(exist_ok=True)
        (site / "results.js").write_text("window.PULSE = " + json.dumps(payload, ensure_ascii=False, default=str) + ";\n",
                                         encoding="utf-8")
    emit({"type": "numbers", **result["numbers"]})
    emit({"type": "step", "step": "check", "state": "done"})
    print(f"\nDone. {len(llm.CALLS)} Gemini calls ({sum(c['cached'] for c in llm.CALLS)} from cache).")
    con.close()
    return payload


def _ask_terminal(questions):
    out = []
    for q in questions:
        print(f"\n{q['question']}\n  (If yes: {q['best_guess']})")
        a = input("  yes / no + correction > ").strip() or "yes"
        out.append({"id": q["id"], "answer": "yes" if a.lower().startswith("y") else "no",
                    "correction": "" if a.lower().startswith("y") else a})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--previous-map", default=None)
    ap.add_argument("--yes", action="store_true", help="accept the tool's best guesses (demo)")
    args = ap.parse_args()
    prev = json.loads(pathlib.Path(args.previous_map).read_text(encoding="utf-8")) if args.previous_map else None
    run_pipeline(args.data, args.out, ask=None if args.yes else _ask_terminal, previous_map=prev)


if __name__ == "__main__":
    main()
