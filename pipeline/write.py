"""Steps 4 and 5: Gemini writes the findings using placeholders; code fills and checks them.

Gemini may not type data numbers. It writes {{Q5.0.pass_pct}} (query, row, column)
and code substitutes the value. Code then enforces the honesty rules.
"""
import json
import re

PH = re.compile(r"\{\{\s*([A-Z]\d+)\.(\d+)\.([A-Za-z_][\w]*)\s*\}\}")
NUM = re.compile(r"(?<![\w{.])(\d+(?:[.,]\d+)?)(\s*%)?")
TEXT_FIELDS = ("title", "body", "next_step")
SECTIONS = ("changed", "look", "cant_tell")


def lookup(queries, qid, row, col):
    q = queries.get(qid)
    if not q or row >= len(q.get("rows", [])) or col not in q["rows"][row]:
        return None
    return q["rows"][row][col]


def stray_numbers(text):
    """Numbers typed directly by the LLM. Small integers (batch 2, 2 sessions in a
    row, 4 of 5 tasks) and years are allowed; anything else must be a placeholder."""
    bad = []
    for m in NUM.finditer(PH.sub("", text or "")):
        raw, pct = m.group(1), m.group(2)
        if pct or not raw.isdigit():
            bad.append(m.group(0).strip())
        else:
            v = int(raw)
            if v > 10 and not (2020 <= v <= 2030):
                bad.append(raw)
    return bad


def segments(text, queries):
    """Split text into plain parts and verified number parts for the website."""
    out, pos = [], 0
    for m in PH.finditer(text or ""):
        if m.start() > pos:
            out.append({"t": text[pos:m.start()]})
        v = lookup(queries, m.group(1), int(m.group(2)), m.group(3))
        out.append({"v": "[missing]" if v is None else v, "ref": f"{m.group(1)}.{m.group(2)}.{m.group(3)}",
                    "q": m.group(1), "ok": v is not None})
        pos = m.end()
    if pos < len(text or ""):
        out.append({"t": text[pos:]})
    return out


def flat(segs):
    return "".join(str(s.get("t", s.get("v"))) for s in segs)


# Rule 9: describe patterns, never causes. Checked by code so a slip goes back to Gemini to rewrite.
CAUSAL = re.compile(
    r"\b(because(?! of (?:the )?(?:small|too few|few|missing|no|limited)\b)|due to(?! (?:the )?(?:small|too few|few|missing|no|limited)\b)|caused?|causing|led to|leads to|leading to|as a result|resulted in|results in|driven by|owing to|thanks to)\b"
    r"|\b(lowers|raises|reduces|improves|hurts|boosts|affects|drives|undermines|harms)\b"
    r"|\b(strongly|clearly|directly|sharply)\s+(lower|raise|reduce|improve|affect|hurt|boost|drive|harm)\b"
    r"|\bas\s+(?:the\s+)?(?:class|classes|class sizes?|batch(?:es)?|batch sizes?|enrol\w*|numbers?|attendance|sizes?|groups?)\b[^.]{0,40}\b(grew|rose|increased|fell|dropped|declined|shrank|went up|went down)\b",
    re.I)
HEDGE = re.compile(r"\b(may|might|could|perhaps|possibly)\b", re.I)


def causal_phrase(text):
    m = CAUSAL.search(PH.sub("N", text or ""))
    return m.group(0) if m else None


def causal_texts(d):
    yield "summary", d.get("summary", "")
    for i, c in enumerate(d.get("cards", [])):
        yield f"card {i} title", c.get("title", "")
        yield f"card {i} body", c.get("body", "")
    for i, f in enumerate(d.get("funder", [])):
        yield f"funder {i} finding", f.get("finding", "")
        yield f"funder {i} suggested_wording", f.get("suggested_wording", "")


def write_findings(ask_json, programme, queries, events, gaps, funder):
    catalogue = [{"id": q["id"], "question": q["title"], "columns": q.get("columns", []),
                  "rows": [{"row": i, **r} for i, r in enumerate(q.get("rows", [])[:30])]}
                 for q in queries.values() if not q.get("error")]
    prompt = f"""Programme: {json.dumps(programme, ensure_ascii=False)}

Query results (every number you use must come from here):
{json.dumps(catalogue, ensure_ascii=False)}

WhatsApp events (cite by line number):
{json.dumps([{k: e[k] for k in ('line', 'date', 'centre', 'kind', 'summary')} for e in events], ensure_ascii=False)}

Gaps the code already found and will show itself (do NOT write cards for these):
{json.dumps([g['title'] for g in gaps], ensure_ascii=False)}

Claims from the last funder report, each with a checking query: {json.dumps([{'claim': f['claim'], 'query': f['id']} for f in funder], ensure_ascii=False)}

Write this month's Programme Pulse for {programme['reader']}

HARD RULES
1. Never type a number taken from the data. Insert it as a placeholder {{{{QUERY_ID.ROW.COLUMN}}}}, for
   example {{{{C1.2.pass_pct}}}}% or {{{{Q3.0.passed}}}} of {{{{Q3.0.checked}}}}. ROW is the "row" index shown.
   Small labels like "batch 2" or "2 sessions in a row" may be typed.
2. Every percentage must be shown with its counts nearby, using placeholders.
3. Never claim a cause. Say "may", "could", and give at least 2 possible explanations for every pattern.
4. Plain, warm, short sentences for a non-technical reader. No jargon (no "correlation", "cohort",
   "statistically"). No hype words. Use the centre names.
5. A WhatsApp message can be linked to a change in the numbers as a POSSIBLE link only, citing its line.
6. Don't repeat the funder report's wording as fact.
7. Say nothing the query results or WhatsApp events don't show. No added facts (e.g. "make-up classes were arranged"),
   and no general judgements ("attendance stayed healthy") unless a placeholder number right there supports it.
8. Funder "suggested_wording" may only restate what that claim's "finding" shows. A quote, story or anecdote
   cannot be checked against the data: its verdict is "cannot_check", not "supported".
9. Describe patterns as things seen together, never as one thing causing another. In the summary, titles,
   bodies and funder wording, don't join two facts with "as", "because", "due to", "led to", "so", "driven by",
   "as a result", and don't use cause verbs ("lowers", "raises", "improves", "hurts", "affects").
   Write "Pass rates were lower in batch 3, which was also the largest batch", not "pass rates declined as
   class sizes grew". Possible reasons belong only in "explanations", each worded with "may", "might" or "could".

Return JSON:
{{
 "summary": "<one or two sentences: the month in plain words, with placeholders>",
 "cards": [{{
   "section": "changed" | "look" | "cant_tell",
   "title": "<short, specific, may include placeholders>",
   "body": "<2-3 sentences with placeholders>",
   "evidence_queries": ["<query ids used>"],
   "evidence_lines": [<WhatsApp line numbers, if any>],
   "sample_sizes": ["<placeholders for the group sizes this rests on, e.g. {{{{Q3.0.checked}}}}>"],
   "explanations": ["<possible explanation>", "<another>"],
   "next_step": "<one concrete thing Meera could do or check>",
   "rank": <for "changed" and "look" cards: 1 = most worth discussing at the review, 2 = next, ...; null for "cant_tell">,
   "figure": {{
     "caption": "<what is being compared, plain words>",
     "bars": [{{"label": "<group name>", "pct": "{{{{Q.ROW.some_pct}}}}", "part": "{{{{Q.ROW.count}}}}", "whole": "{{{{Q.ROW.total}}}}",
                "focus": true if this is the group the finding is about}}]
   }} or null
 }}],
 "funder": [{{
   "claim": "<the claim>", "query": "<F id>",
   "verdict": "supported" | "overstated" | "cannot_check",
   "finding": "<what the data shows, with placeholders>",
   "suggested_wording": "<honest wording she could use instead, with placeholders>"
 }}]
}}
"changed" = the main movements this period (2-3 cards). "look" = patterns worth her attention (2-4 cards).
"cant_tell" = things that look interesting but where the data is too thin or too mixed (1-3 cards).
Rank every "changed" and "look" card by how much it deserves discussion at the review (what she could act on,
how big the gap is, how solid the evidence is). Give each ranked card a "figure": 2-4 bars comparing groups,
every value a placeholder, so the comparison can be drawn. Use null if no fair comparison exists.
"""

    def validate(d):
        probs = []
        for where, t in causal_texts(d):
            hit = causal_phrase(t)
            if hit:
                probs.append(f"{where}: '{hit}' reads as a cause (rule 9). Rewrite as two facts seen together")
        for i, c in enumerate(d.get("cards", [])):
            for e in c.get("explanations", []) or []:
                if not HEDGE.search(e or ""):
                    probs.append(f"card {i} explanation '{(e or '')[:50]}' must be worded with may, might or could")
        for i, c in enumerate(d.get("cards", [])):
            if c.get("section") not in SECTIONS:
                probs.append(f"card {i}: section must be one of {SECTIONS}")
            for f in TEXT_FIELDS + ("explanations",):
                vals = c.get(f) if isinstance(c.get(f), list) else [c.get(f) or ""]
                for t in vals:
                    for m in PH.finditer(t):
                        if lookup(queries, m.group(1), int(m.group(2)), m.group(3)) is None:
                            probs.append(f"card {i} {f}: placeholder {m.group(0)} does not exist")
                    s = stray_numbers(t)
                    if s:
                        probs.append(f"card {i} {f}: typed numbers {s}; use placeholders")
            for b in ((c.get("figure") or {}).get("bars") or []):
                for k in ("pct", "part", "whole"):
                    m = PH.fullmatch(str(b.get(k, "")).strip())
                    if b.get(k) and (not m or lookup(queries, m.group(1), int(m.group(2)), m.group(3)) is None):
                        probs.append(f"card {i} figure: '{b.get(k)}' must be one existing placeholder")
            if c.get("section") == "look" and (len(c.get("explanations", [])) < 2 or not c.get("next_step")):
                probs.append(f"card {i}: 'look' cards need at least 2 explanations and a next_step")
        for t in [d.get("summary", "")] + [x.get(k, "") for x in d.get("funder", []) for k in ("finding", "suggested_wording")]:
            for m in PH.finditer(t):
                if lookup(queries, m.group(1), int(m.group(2)), m.group(3)) is None:
                    probs.append(f"placeholder {m.group(0)} does not exist")
            if stray_numbers(t):
                probs.append(f"typed numbers {stray_numbers(t)} in '{t[:60]}'; use placeholders")
        return probs

    try:
        return ask_json("write_findings", prompt, validate=validate, temperature=0.3), []
    except RuntimeError as e:
        # still invalid after one retry: keep the second answer, but the checker will mark every problem
        d = ask_json("write_findings", prompt, temperature=0.3)
        return d, [str(e)]


def check(draft, queries, events, gaps, programme, writer_problems):
    """Code's checks. Each produces a stamp the website shows."""
    min_n = programme["min_sample"]
    ev = {e["line"]: e for e in events}
    cards = []
    total_numbers = verified = 0
    for c in draft.get("cards", []):
        card = {"section": c["section"], "stamps": [], "evidence_queries": c.get("evidence_queries", []),
                "evidence_lines": [l for l in c.get("evidence_lines", []) if l in ev], "by": "Gemini",
                "draft": {"title": c.get("title", ""), "body": c.get("body", ""), "next_step": c.get("next_step", ""),
                          "explanations": c.get("explanations", [])}}
        for f in TEXT_FIELDS:
            card[f] = segments(c.get(f, ""), queries)
        card["explanations"] = [segments(x, queries) for x in c.get("explanations", [])]
        card["rank"] = c.get("rank") if c["section"] != "cant_tell" else None
        fig = c.get("figure") or None
        fig_nums = []
        if fig and fig.get("bars"):
            bars = []
            for b in fig["bars"]:
                bar = {"label": b.get("label", ""), "focus": bool(b.get("focus"))}
                for k in ("pct", "part", "whole"):
                    segs = segments(str(b.get(k) or ""), queries)
                    num = next((x for x in segs if "v" in x), None)
                    bar[k] = num
                    if num:
                        fig_nums.append(num)
                bars.append(bar)
            card["figure"] = {"caption": fig.get("caption", ""), "bars": bars}
        strays = [n for f in TEXT_FIELDS for n in stray_numbers(c.get(f, ""))]
        nums = [s for f in TEXT_FIELDS for s in card[f] if "v" in s] + \
               [s for x in card["explanations"] for s in x if "v" in s] + fig_nums
        total_numbers += len(nums) + len(strays)
        ok = sum(1 for s in nums if s["ok"])
        verified += ok
        card["numbers"] = {"verified": ok, "total": len(nums) + len(strays), "unverified": strays}
        sizes = [lookup(queries, *[(m.group(1), int(m.group(2)), m.group(3)) for m in PH.finditer(s)][0])
                 for s in c.get("sample_sizes", []) if PH.search(s)]
        sizes = [s for s in sizes if isinstance(s, (int, float))]
        card["smallest_group"] = min(sizes) if sizes else None
        if card["smallest_group"] is not None and card["smallest_group"] < min_n:
            card["stamps"].append({"kind": "too_few", "text": "Too few to tell",
                                   "detail": f"The smallest group here has {card['smallest_group']} people. "
                                             f"Below {min_n}, a pattern can easily be chance."})
            if card["section"] != "cant_tell":
                card["moved_from"] = card["section"]
                card["section"] = "cant_tell"
                card["rank"] = None
        if strays:
            card["stamps"].append({"kind": "unverified", "text": "Number not checked",
                                   "detail": f"These numbers were not traced to the data: {', '.join(strays)}"})
        elif nums:
            card["stamps"].append({"kind": "checked", "text": f"Checked {ok}/{len(nums)}",
                                   "detail": "Every number on this card was calculated by code from your files."})
        if card["section"] == "look" and len(card["explanations"]) < 2:
            card["stamps"].append({"kind": "unverified", "text": "Needs more explanations",
                                   "detail": "Fewer than 2 possible explanations were given."})
        cards.append(card)

    for g in gaps:  # code-generated, always shown
        cards.append({**g, "section": "cant_tell", "by": "code",
                      "stamps": [{"kind": "missing", "text": "Data missing", "detail": g["why"]}]})

    funder = []
    for f in draft.get("funder", []):
        funder.append({"claim": f.get("claim"), "query": f.get("query"), "verdict": f.get("verdict"),
                       "finding": segments(f.get("finding", ""), queries),
                       "suggested_wording": segments(f.get("suggested_wording", ""), queries)})
    return {"summary": segments(draft.get("summary", ""), queries), "cards": cards, "funder": funder,
            "numbers": {"verified": verified, "total": total_numbers}, "writer_problems": writer_problems}
