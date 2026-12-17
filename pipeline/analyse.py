"""Step 3: a fixed core of queries, then Gemini-planned queries. Code runs all SQL.

Gemini never computes a number. It writes read-only SQL; DuckDB runs it; the
result (with its ID) is what every later number must come from.
"""
import json
import re

import duckdb

CORE = {
    "C1": ("Enrolment and skill check results by batch", """
        SELECT batch, COUNT(*) AS enrolled, SUM(CASE WHEN is_repeat THEN 1 ELSE 0 END) AS repeat_learners,
               SUM(CASE WHEN check_status <> 'not_checked' THEN 1 ELSE 0 END) AS checked,
               SUM(CASE WHEN check_status = 'passed' THEN 1 ELSE 0 END) AS passed,
               SUM(CASE WHEN check_status = 'not_checked' THEN 1 ELSE 0 END) AS not_checked,
               ROUND(100.0 * SUM(CASE WHEN check_status = 'passed' THEN 1 ELSE 0 END)
                     / NULLIF(SUM(CASE WHEN check_status <> 'not_checked' THEN 1 ELSE 0 END), 0)) AS pass_pct
        FROM learners GROUP BY batch ORDER BY batch"""),
    "C2": ("Each centre and batch: enrolment, sessions, attendance, results", """
        WITH s AS (SELECT centre, batch, SUM(CASE WHEN held THEN 1 ELSE 0 END) AS sessions_held,
                          SUM(CASE WHEN held THEN 0 ELSE 1 END) AS sessions_cancelled,
                          SUM(present) AS attendances, MIN(tracking) AS attendance_tracking
                   FROM sessions GROUP BY centre, batch),
             l AS (SELECT centre, batch, COUNT(*) AS enrolled,
                          SUM(CASE WHEN check_status <> 'not_checked' THEN 1 ELSE 0 END) AS checked,
                          SUM(CASE WHEN check_status = 'passed' THEN 1 ELSE 0 END) AS passed
                   FROM learners GROUP BY centre, batch)
        SELECT l.centre, l.batch, l.enrolled, s.sessions_held, s.sessions_cancelled, s.attendance_tracking,
               ROUND(100.0 * s.attendances / NULLIF(l.enrolled * s.sessions_held, 0)) AS attendance_pct,
               l.checked, l.passed, ROUND(100.0 * l.passed / NULLIF(l.checked, 0)) AS pass_pct
        FROM l LEFT JOIN s USING (centre, batch) ORDER BY l.centre, l.batch"""),
    "C3": ("Programme totals", """
        SELECT COUNT(*) AS enrolments, COUNT(DISTINCT person_id) AS people,
               SUM(CASE WHEN is_repeat THEN 1 ELSE 0 END) AS repeat_enrolments,
               SUM(CASE WHEN check_status <> 'not_checked' THEN 1 ELSE 0 END) AS checked,
               SUM(CASE WHEN check_status = 'passed' THEN 1 ELSE 0 END) AS passed,
               (SELECT COUNT(*) FROM sessions) AS sessions_planned,
               (SELECT SUM(CASE WHEN held THEN 1 ELSE 0 END) FROM sessions) AS sessions_held,
               (SELECT SUM(CASE WHEN held THEN 0 ELSE 1 END) FROM sessions) AS sessions_cancelled
        FROM learners"""),
    "C4": ("Which tasks learners find hardest", """
        SELECT task, COUNT(*) AS attempts,
               SUM(CASE WHEN outcome = 'independent' THEN 1 ELSE 0 END) AS done_alone,
               ROUND(100.0 * SUM(CASE WHEN outcome = 'independent' THEN 1 ELSE 0 END) / COUNT(*)) AS done_alone_pct
        FROM skill_results GROUP BY task ORDER BY done_alone_pct"""),
}

SCHEMA_NOTES = """Tables (DuckDB):
- learners: one row per enrolment. learner_id, name, gender (F/M), age, phone, centre, batch (1-3), enrol_date,
  person_id (same for repeat enrolments of one person), is_repeat (true for the 2nd+ enrolment),
  attendance_tracking ('per_learner' or 'headcount_only'), sessions_held, sessions_attended,
  max_consecutive_absences (longest run of missed sessions in a row; NULL where only headcounts exist),
  check_status ('passed', 'not_passed', 'not_checked').
- attendance: learner_id, centre, batch, session (1-8), status ('present','absent','cancelled'). Only per_learner centres.
- sessions: centre, batch, session, date (may be NULL), held (bool), present (count, NULL if cancelled), tracking.
- skill_checks: one row per skill check form. learner_id (NULL if it couldn't be linked), name_on_form, centre,
  batch, independent_tasks, with_help_tasks, not_done_tasks, passed (bool), matched_by.
- skill_results: learner_id, name_on_form, centre, batch, task, outcome ('independent','with_help','not_done').
- events: line, date, centre, kind, summary, message. Things facilitators reported on WhatsApp.
- whatsapp_headcounts: line, date, centre, count, message. Attendance numbers posted in the chat."""

QUERY_RULES = """SQL rules: DuckDB dialect. One SELECT (WITH is fine) per query. Read-only.
Return small results (at most 30 rows). Percentages: ROUND(100.0 * part / NULLIF(whole, 0)) AS something_pct.
ALWAYS also return the counts behind every percentage (e.g. passed and checked), so sample sizes are visible.
Use clear snake_case column names."""


def run_sql(con, sql):
    s = sql.strip().rstrip(";")
    if not re.match(r"(?is)^\s*(with|select)\b", s) or re.search(
            r"(?i)\b(insert|update|delete|drop|create|alter|attach|copy|pragma|install|load)\b", s):
        raise ValueError("Only read-only SELECT queries are allowed")
    cur = con.execute(s)
    cols = [d[0] for d in cur.description]
    raw = cur.fetchall()
    if not re.search(r"(?i)\border\s+by\b", s):
        # DuckDB runs in parallel, so unordered results come back in a different order each run.
        # Sort them so the same data always produces the same prompt (and the cache stays valid).
        raw = sorted(raw, key=lambda r: tuple("" if v is None else str(v) for v in r))
    rows = [dict(zip(cols, [_plain(v) for v in r])) for r in raw[:50]]
    return cols, rows


def _plain(v):
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if hasattr(v, "item"):
        return v.item()
    return v


def core(con):
    out = {}
    for qid, (title, sql) in CORE.items():
        cols, rows = run_sql(con, sql)
        out[qid] = {"id": qid, "title": title, "sql": " ".join(sql.split()), "columns": cols, "rows": rows,
                    "by": "code (fixed core)"}
    return out


def _compact(q):
    return {"id": q["id"], "question": q["title"], "columns": q["columns"], "rows": q["rows"][:30]}


def explore(con, ask_json, programme, queries, events, max_round1=8, max_round2=4):
    """Two rounds: Gemini proposes questions + SQL, code runs them, Gemini sees results and follows up."""
    n = [0]

    def run_batch(proposals, round_no):
        done = []
        for p in proposals:
            n[0] += 1
            qid = f"Q{n[0]}"
            entry = {"id": qid, "title": p.get("question", ""), "why": p.get("why", ""), "sql": p.get("sql", ""),
                     "by": f"Gemini (round {round_no})"}
            try:
                entry["columns"], entry["rows"] = run_sql(con, entry["sql"])
            except Exception as e:
                # one repair attempt with the error message
                fix = ask_json(f"sql_fix_{qid}", f"""This DuckDB query failed.
{SCHEMA_NOTES}
{QUERY_RULES}
Question: {entry['title']}
SQL: {entry['sql']}
Error: {e}
Return JSON {{"sql": "<corrected query>"}}.""")
                entry["sql"] = fix.get("sql", "")
                try:
                    entry["columns"], entry["rows"] = run_sql(con, entry["sql"])
                    entry["repaired"] = True
                except Exception as e2:
                    entry["error"] = str(e2)
                    entry["columns"], entry["rows"] = [], []
            queries[qid] = entry
            done.append(entry)
        return done

    base = f"""Programme: {json.dumps(programme, ensure_ascii=False)}
{SCHEMA_NOTES}

Results so far:
{json.dumps([_compact(q) for q in queries.values()], ensure_ascii=False)}

Events from the facilitators' WhatsApp group:
{json.dumps([{k: e[k] for k in ('line', 'date', 'centre', 'kind', 'summary')} for e in events], ensure_ascii=False)}
"""
    r1 = ask_json("explore_round1", base + f"""
You are helping the programme manager learn from her own data, not write a funder report.
Propose up to {max_round1} questions worth checking: where outcomes differ, what might explain gaps between
reach and results, whether things reported on WhatsApp line up with changes in the numbers, and where data
is too thin to conclude anything. Prefer questions she could act on.
{QUERY_RULES}
Return JSON {{"queries": [{{"question": "...", "why": "...", "sql": "..."}}]}}""",
                  validate=lambda d: [] if d.get("queries") else ["no queries"])
    first = run_batch(r1["queries"][:max_round1], 1)

    r2 = ask_json("explore_round2", base + f"""
Your first-round questions and their results:
{json.dumps([{**_compact(q), 'error': q.get('error')} for q in first], ensure_ascii=False)}

Now propose up to {max_round2} FOLLOW-UP queries that test or challenge what you found: check other
explanations, look at sample sizes, or split a pattern by centre or batch to see if it holds.
Return an empty list if nothing more is worth checking.
{QUERY_RULES}
Return JSON {{"queries": [{{"question": "...", "why": "...", "sql": "..."}}]}}""")
    run_batch(r2.get("queries", [])[:max_round2], 2)
    return queries


def funder_claims(con, ask_json, report_text, queries):
    """Pull the claims out of the funder report and write a query to check each one."""
    d = ask_json("funder_claims", f"""This is the NGO's last report to its funder:
---
{report_text}
---
{SCHEMA_NOTES}
List each factual claim in the report that the data could check (numbers, "all sessions delivered",
"learners can now do X"). For each, write one query that shows what the data actually says.
{QUERY_RULES}
Return JSON {{"claims": [{{"claim": "<exact words from the report>", "sql": "..."}}]}}""",
                 validate=lambda d: [] if d.get("claims") else ["no claims"])
    out = []
    for i, c in enumerate(d["claims"], start=1):
        qid = f"F{i}"
        entry = {"id": qid, "title": f"Check: {c['claim']}", "sql": c["sql"], "by": "Gemini (funder check)",
                 "claim": c["claim"]}
        try:
            entry["columns"], entry["rows"] = run_sql(con, c["sql"])
        except Exception as e:
            entry["error"], entry["columns"], entry["rows"] = str(e), [], []
        queries[qid] = entry
        out.append(entry)
    return out
