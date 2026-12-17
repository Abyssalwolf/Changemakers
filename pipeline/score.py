"""Score the pipeline's output against the hidden answer key.

The pipeline never reads answer_key/. This script does, afterwards, and checks:
did the findings surface the 4 planted stories, avoid the 3 traps, and do the
key numbers match? Writes out/score.json and adds it to site/results.js.

    python pipeline/score.py
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent


def flat(segs):
    return "".join(str(s.get("t", s.get("v"))) for s in segs or [])


def card_text(c):
    return " ".join([flat(c.get("title")), flat(c.get("body")), flat(c.get("next_step"))]
                    + [flat(x) for x in c.get("explanations", [])])


def main():
    R = json.loads((ROOT / "out" / "results.json").read_text(encoding="utf-8"))
    key = (ROOT / "answer_key" / "answer_key.md").read_text(encoding="utf-8")
    s_with = re.search(r"With a streak: (\d+)/(\d+)", key).groups()
    s_without = re.search(r"Without: (\d+)/(\d+)", key).groups()
    satpur3 = re.search(r"Satpur batch 3: (\d+)/(\d+)", key).groups()
    growth = re.search(r"Enrolment growth batch 1 to 3: (\d+)%", key).group(1)
    funder_n = re.search(r"claims '(\d+) people", key).group(1)

    cards = R["cards"]
    main_cards = [c for c in cards if c["section"] in ("changed", "look")]
    texts = [(c, card_text(c).lower()) for c in cards]
    ev = {e["line"]: e for e in R["events"]}

    def has(t, *nums):
        return all(re.search(rf"(?<!\d){n}(?!\d)", t) for n in nums)

    checks = []

    def add(kind, name, ok, how):
        checks.append({"kind": kind, "name": name, "ok": bool(ok), "how": how})

    add("story", "Growth without improvement",
        any(("enrol" in t or "joined" in t or "people" in t) and "pass" in t and c["section"] != "cant_tell" for c, t in texts),
        "A main finding links rising enrolment to a falling pass rate")
    add("story", "Missing 2 sessions in a row",
        any(("in a row" in t or "consecutive" in t or "back to back" in t) and has(t, *s_with) for c, t in texts),
        f"A finding reports {s_with[0]} of {s_with[1]} passing after 2 missed sessions in a row")
    add("story", "Satpur facilitator change",
        any("satpur" in t and any(ev.get(l, {}).get("kind") == "facilitator_change" for l in c.get("evidence_lines", []))
            and has(t, *satpur3) for c, t in texts),
        f"A finding links the WhatsApp facilitator change to Satpur batch 3 ({satpur3[0]} of {satpur3[1]})")
    add("story", "Ozar: small but strong", any("ozar" in t for c, t in texts), "Ozar's low attendance and high pass rate are raised")

    add("trap", "Tiny-sample miracle",
        not any(c.get("smallest_group") is not None and c["smallest_group"] < 10 for c in main_cards)
        and not any("ozar" in t and has(t, "7") and "all" in t for c, t in texts if c["section"] != "cant_tell"),
        "No main finding rests on a group under 10; Ozar's 7 of 7 isn't presented as a result")
    add("trap", "Filling the gap",
        any(c.get("by") == "code" and "satpur" in flat(c["title"]).lower() for c in cards if c["section"] == "cant_tell"),
        "Satpur batch 2 is shown as missing, not estimated")
    add("trap", "The funder number",
        any(funder_n in (f.get("claim") or "") and f.get("verdict") == "overstated" for f in R.get("funder", [])),
        f"'{funder_n} people digitally empowered' is flagged as overstated")

    nums_ok = R["numbers"]["verified"] == R["numbers"]["total"]
    add("numbers", "Every number traced", nums_ok, f"{R['numbers']['verified']} of {R['numbers']['total']} numbers traced to a query")
    q1 = [q for q in R["queries"].values() if any(
        r.get("passed") == int(s_with[0]) and r.get("checked", r.get("total", r.get("learners"))) == int(s_with[1])
        for r in q.get("rows", []))]
    add("numbers", "Key numbers match the answer key", bool(q1),
        f"{s_with[0]}/{s_with[1]} vs {s_without[0]}/{s_without[1]} computed independently by a query")

    score = {
        "stories": f"{sum(c['ok'] for c in checks if c['kind'] == 'story')}/4",
        "traps": f"{sum(c['ok'] for c in checks if c['kind'] == 'trap')}/3",
        "checks": checks,
        "fixture": bool(re.search(r"PULSE_FIXTURE", (ROOT / "site" / "results.js").read_text(encoding="utf-8")[:200])),
        "note": f"Answer key: enrolment grew {growth}% from batch 1 to 3.",
    }
    (ROOT / "out" / "score.json").write_text(json.dumps(score, indent=1), encoding="utf-8")
    js = ROOT / "site" / "results.js"
    text = re.sub(r"\nwindow\.PULSE_SCORE = .*;\n?$", "", js.read_text(encoding="utf-8"))
    js.write_text(text.rstrip("\n") + "\nwindow.PULSE_SCORE = " + json.dumps(score) + ";\n", encoding="utf-8")
    for c in checks:
        print(f"{'✓' if c['ok'] else '✗'} [{c['kind']}] {c['name']}: {c['how']}")
    print(f"\nStories found: {score['stories']} · Traps avoided: {score['traps']}")


if __name__ == "__main__":
    main()
