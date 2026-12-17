"""Step 1 (LLM): look at samples of each file and write a data map.

Code profiles the files; Gemini says what each file is, which column means what,
what the codes mean and which centre spellings are the same place. Anything it
isn't sure of becomes a question for Meera.
"""
import json
import pathlib

import pandas as pd

from llm import ask_json

KINDS = ["enrolment", "attendance_per_learner", "attendance_headcount", "skill_check", "chat", "report", "other"]
ROLES = ["learner_id", "name", "gender", "age", "phone", "centre", "batch", "enrol_date", "session", "date",
         "present_count", "timestamp", "remarks"]
MEANINGS = ["present", "absent", "cancelled", "independent", "with_help", "not_done"]


def profile(path: pathlib.Path):
    p = {"file": path.name}
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        p["type"] = "table"
        p["rows"] = len(df)
        p["columns"] = list(df.columns)
        p["first_rows"] = df.head(6).to_dict(orient="records")
        p["column_values"] = {}
        for c in df.columns:
            vals = df[c].value_counts()
            if len(vals) <= 25:  # low-cardinality: show every distinct value
                p["column_values"][c] = vals.to_dict()
            else:
                p["column_values"][c] = {"distinct": int(len(vals)), "examples": list(vals.index[:5])}
    else:
        lines = path.read_text(encoding="utf-8").splitlines()
        p["type"] = "text"
        p["lines"] = len(lines)
        p["first_lines"] = lines[:40]
    return p


SYSTEM = """You help a small NGO make sense of its programme data. You are careful and honest:
when you are not sure what something means, you say so and ask, instead of guessing silently.
Answer only with JSON."""


def build_map(data_dir: pathlib.Path, programme: dict, previous_map: dict | None = None):
    profiles = [profile(p) for p in sorted(data_dir.iterdir()) if p.is_file()]
    prev = ""
    if previous_map:
        prev = ("\nLast month's confirmed data map is below. Reuse it wherever the files still match, and only "
                "ask questions about what is new or different:\n" + json.dumps(previous_map, ensure_ascii=False))

    prompt = f"""Programme: {json.dumps(programme, ensure_ascii=False)}

These files arrived this month. For each one you see a profile: columns, first rows and, for columns with
few distinct values, every distinct value with its count.

{json.dumps(profiles, ensure_ascii=False, indent=1)}
{prev}

Write a DATA MAP as JSON with exactly this shape:
{{
 "files": [{{
    "file": "<file name>",
    "kind": one of {KINDS},
    "description": "<one plain-language sentence for a non-technical manager>",
    "columns": [{{"column": "<exact column name>", "role": one of {ROLES}}}],
    "session_columns": ["<exact column names that each hold one session's attendance, in session order>"],
    "task_columns": [{{"column": "<exact column name>", "task": "<short task name>"}}],
    "values": [{{"raw": "<exact cell value>", "meaning": one of {MEANINGS}}}],
    "date_format": "<python strptime format of the main date column, or null>"
 }}],
 "centres": [{{"name": "<canonical centre name>", "aliases": ["<every other exact spelling seen>"]}}],
 "questions": [{{"id": "q1", "question": "<question for the manager, plain language>",
                 "best_guess": "<what you will assume if they agree>"}}]
}}

Rules:
- kind "attendance_per_learner": one row per learner, one column per session. List those in session_columns
  and map every attendance code in "values" (present / absent / cancelled).
- kind "attendance_headcount": one row per session with a count of people present. If the count column can
  also say a session was cancelled, map that value to "cancelled".
- kind "skill_check": one column per task. List them in task_columns, and map every result code in
  "values" (independent / with_help / not_done).
- Leave session_columns, task_columns and values empty when they don't apply.
- Use only roles that exist in that file. "batch" is the batch or cohort number; "session" is a session number.
- Centres: include every spelling of every centre you see in any file, matching case exactly as written.
- Ask a question for every mapping you are less than sure about (codes, merged centre names, which file
  is which). Keep questions short and answerable with yes/no. 2 to 6 questions is typical.
"""

    def validate(m):
        problems = []
        names = {p["file"] for p in profiles}
        for f in m.get("files", []):
            if f.get("file") not in names:
                problems.append(f"Unknown file {f.get('file')}")
                continue
            if f.get("kind") not in KINDS:
                problems.append(f"{f['file']}: kind must be one of {KINDS}")
            prof = next(p for p in profiles if p["file"] == f["file"])
            cols = set(prof.get("columns", []))
            for c in f.get("columns", []) + f.get("task_columns", []):
                if cols and c.get("column") not in cols:
                    problems.append(f"{f['file']}: column '{c.get('column')}' does not exist")
                if "role" in c and c["role"] not in ROLES:
                    problems.append(f"{f['file']}: role '{c['role']}' not allowed")
            for c in f.get("session_columns", []):
                if c not in cols:
                    problems.append(f"{f['file']}: session column '{c}' does not exist")
            for v in f.get("values", []):
                if v.get("meaning") not in MEANINGS:
                    problems.append(f"{f['file']}: meaning '{v.get('meaning')}' not allowed")
        missing = names - {f.get("file") for f in m.get("files", [])}
        if missing:
            problems.append(f"Files missing from the map: {sorted(missing)}")
        return problems

    data_map = ask_json("read_map", prompt, system=SYSTEM, validate=validate)
    return data_map, profiles


def confirm(data_map, auto=False):
    """Meera answers the tool's questions. In the demo (auto=True) the best guesses
    are accepted and recorded as such, so nobody is misled about who confirmed what."""
    answers = []
    for q in data_map.get("questions", []):
        if auto:
            answers.append({**q, "answer": "yes", "by": "demo run: best guess accepted"})
        else:
            print(f"\n{q['question']}\n  (If yes: {q['best_guess']})")
            a = input("  yes / no + correction > ").strip() or "yes"
            answers.append({**q, "answer": a, "by": "Meera"})
    data_map["confirmed"] = answers
    return data_map
