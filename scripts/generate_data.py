"""Generate the fictional Kadam Digital Trust / Digital Saathi dataset.

Everything produced is made up. The data has deliberate patterns ("stories")
and traps built in; the true numbers are written to answer_key/answer_key.md,
which the prototype must never read.

Usage:  python scripts/generate_data.py [project_root]
"""
import csv
import datetime as dt
import os
import random
import sys
from collections import defaultdict

SEED = 7
rng = random.Random(SEED)

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
DATA = os.path.join(ROOT, "data")
KEY = os.path.join(ROOT, "answer_key")
os.makedirs(DATA, exist_ok=True)
os.makedirs(KEY, exist_ok=True)

# ---------------------------------------------------------------- setup
START = dt.date(2026, 8, 4)  # Tuesday of week 1; sessions on Tue and Fri


def session_date(batch, k):
    week = 4 * (batch - 1) + (k - 1) // 2
    return START + dt.timedelta(days=7 * week + (3 if k % 2 == 0 else 0))


CENTRES = {
    "PNV": dict(name="Panchavati", sizes=[17, 21, 24], per_learner=True, form=True,
                variants=["Panchvati ctr", "PNV", "panchavati"], lang="mr",
                fac={1: "Sunanda Tai PNV", 2: "Sunanda Tai PNV", 3: "Sunanda Tai PNV"}),
    "STP": dict(name="Satpur", sizes=[15, 18, 21], per_learner=False, form=False,
                variants=["SATPUR", "Satpur basti"], lang="mr",
                fac={1: "Ganga Tai Satpur", 2: "Ganga Tai Satpur", 3: "Pooja Satpur"}),
    "CID": dict(name="Cidco", sizes=[12, 14, 16], per_learner=True, form=True,
                variants=["CIDCO Clubhouse", "cidco"], lang="en",
                fac={1: "Rekha Cidco", 2: "Rekha Cidco", 3: "Rekha Cidco"}),
    "DEO": dict(name="Deolali", sizes=[12, 14, 16], per_learner=False, form=False,
                variants=["Devlali", "Deolali camp"], lang="hi",
                fac={1: "Shabana Deolali", 2: "Shabana Deolali", 3: "Shabana Deolali"}),
    "OZR": dict(name="Ozar", sizes=[6, 7, 7], per_learner=True, form=True,
                variants=["Ozar GP", "OZAR"], lang="mr",
                fac={1: "Vaishali Tai Ozar", 2: "Vaishali Tai Ozar", 3: "Vaishali Tai Ozar"}),
}
COORD = "Rahul (Coordinator)"
MANAGER = "Meera Kulkarni"

CANCELLED = {("DEO", 1, 5), ("STP", 2, 3), ("STP", 2, 4)}
STREAK_P = {1: 0.16, 2: 0.22, 3: 0.28}   # share of learners with 2 missed sessions in a row
BASE_PASS = {1: 0.80, 2: 0.77, 3: 0.73}  # pass chance for learners without such a streak
STREAK_PASS = 0.20
SATPUR_B3_PASS = 0.50                    # new, first-time facilitator
OZAR_PASSES = {1: 4, 2: 5, 3: 7}         # small groups; batch 3 is the tiny-sample "miracle"

TASKS = ["Video call", "WhatsApp voice note and photo", "UPI payment",
         "Spot a scam", "Govt service status"]
TASK_DIFFICULTY = [1, 1, 3, 2, 3]
TOPICS = {1: "phone basics", 2: "video call", 3: "WhatsApp", 4: "voice note and photos",
          5: "UPI", 6: "UPI practice", 7: "scam calls", 8: "govt services and test"}

FEMALE = ["Sunita", "Asha", "Lata", "Mangal", "Shobha", "Kavita", "Sangita", "Anita", "Vandana",
          "Jyoti", "Usha", "Meena", "Savita", "Suman", "Kalpana", "Nanda", "Sarika", "Pushpa",
          "Alka", "Rohini", "Shalini", "Bharati", "Archana", "Manisha", "Ujwala", "Seema",
          "Farzana", "Nazia", "Ruksana", "Lalita", "Chhaya", "Sushma", "Vaijayanti", "Hirabai"]
MALE = ["Ramesh", "Suresh", "Vijay", "Prakash", "Ashok", "Sanjay", "Dilip", "Anil", "Sunil",
        "Balu", "Dattatray", "Vasant", "Shankar", "Raju", "Imran", "Salim", "Ganesh", "Mohan",
        "Kailas", "Nitin", "Bhaskar", "Pandurang"]
SURNAMES = ["Pawar", "Jadhav", "Shinde", "More", "Gaikwad", "Patil", "Kale", "Bhosale", "Wagh",
            "Sonawane", "Deshmukh", "Shaikh", "Pathan", "Ahire", "Borse", "Nikam", "Thakare",
            "Khairnar", "Chavan", "Gholap", "Dhatrak", "Kadam", "Mali", "Bagul"]

# ---------------------------------------------------------------- people
used_names = set()
next_id = 1


def new_id():
    global next_id
    lid = f"DS-{next_id:04d}"
    next_id += 1
    return lid


def new_person(name=None, gender=None):
    while name is None:
        gender = "F" if rng.random() < 0.68 else "M"
        cand = f"{rng.choice(FEMALE if gender == 'F' else MALE)} {rng.choice(SURNAMES)}"
        if cand not in used_names:
            name = cand
    used_names.add(name)
    return dict(name=name, gender=gender, age=rng.randint(30, 65),
                phone_last4=f"{rng.randint(0, 9999):04d}")


def name_variant(name, gender):
    first, last = name.split(" ", 1)
    honorific = "tai" if gender == "F" else "bhau"
    return rng.choice([f"{first} {last[0]}.", f"{first[0]}. {last}",
                       f"{first}{honorific} {last}", name.upper()])


# ---------------------------------------------------------------- simulate
learners = []
dropouts = defaultdict(list)

for b in (1, 2, 3):
    for code, c in CENTRES.items():
        roster = []
        # Some people who dropped out of the previous batch come back.
        for p in dropouts[code]:
            if p.get("forced_return") or rng.random() < 0.6:
                again = dict(p)
                again["name_entered"] = p.get("return_name") or name_variant(p["name"], p["gender"])
                again["repeat_of"] = p["learner_id"]
                again["force_type"] = "normal"
                again.pop("forced_return", None)
                roster.append(again)
        dropouts[code] = []
        if code == "PNV" and b == 1:  # the learner Sunanda mentions on WhatsApp
            s = new_person("Sunita Pawar", "F")
            s.update(force_type="dropout", forced_return=True, return_name="Sunita Pawaar")
            roster.append(s)
        while len(roster) < c["sizes"][b - 1]:
            roster.append(new_person())

        held = [k for k in range(1, 9) if (code, b, k) not in CANCELLED]
        for p in roster:
            L = dict(p)
            L.setdefault("name_entered", L["name"])
            L.update(learner_id=new_id(), centre=code, batch=b,
                     enrol_date=session_date(b, 1) - dt.timedelta(days=rng.randint(1, 6)))
            # attendance type
            if L.get("force_type"):
                t = L["force_type"]
            elif code == "OZR":
                t = "normal"
            else:
                r = rng.random()
                t = "dropout" if r < 0.08 else "streak" if r < 0.08 + STREAK_P[b] else "normal"
            L["type"] = t
            att = {}
            if t == "dropout":
                m = rng.randint(2, 4)
                for i, k in enumerate(held):
                    att[k] = i < m
            elif t == "streak":
                j = rng.randint(1, len(held) - 3)
                for i, k in enumerate(held):
                    att[k] = False if i in (j, j + 1) else rng.random() < 0.85
            else:
                p_attend = 0.62 if code == "OZR" else 0.90
                prev = True
                for k in held:
                    pk = 0.65 if (code == "STP" and b == 2 and k >= 5) else p_attend
                    a = True if not prev else rng.random() < pk  # never two misses in a row
                    att[k] = a
                    prev = a
            L["att"] = att
            seq = [att[k] for k in held]
            L["streak"] = any(not x and not y for x, y in zip(seq, seq[1:]))
            L["checked"] = t != "dropout" and not (code == "STP" and b == 2)
            if t == "dropout" or (code == "STP" and b == 2):
                dropouts[code].append(L)
            learners.append(L)

        # outcomes
        group = [L for L in learners if L["centre"] == code and L["batch"] == b and L["checked"]]
        if code == "OZR":
            winners = set(id(x) for x in rng.sample(group, OZAR_PASSES[b]))
            for L in group:
                L["passed"] = id(L) in winners
        else:
            for L in group:
                if L["streak"]:
                    p = STREAK_PASS
                elif code == "STP" and b == 3:
                    p = SATPUR_B3_PASS
                else:
                    p = BASE_PASS[b]
                L["passed"] = rng.random() < p
        for L in group:
            n_ok = (5 if rng.random() < 0.45 else 4) if L["passed"] else \
                rng.choices([0, 1, 2, 3], weights=[1, 2, 3, 4])[0]
            failing = set()
            idx = list(range(5))
            while len(failing) < 5 - n_ok:
                failing.add(rng.choices(idx, weights=TASK_DIFFICULTY)[0])
            L["tasks"] = ["ok" if i not in failing else ("help" if rng.random() < 0.5 else "no")
                          for i in range(5)]

# ---------------------------------------------------------------- write: enrolment
def raw_centre(code):
    c = CENTRES[code]
    return c["name"] if rng.random() < 0.7 else rng.choice(c["variants"])


def fmt(d):
    return d.strftime("%d-%m-%Y")


with open(os.path.join(DATA, "enrolment_register.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Learner ID", "Name", "Gender", "Age", "Phone (last 4)", "Centre", "Batch", "Enrolled on"])
    for L in sorted(learners, key=lambda x: (x["enrol_date"], x["learner_id"])):
        w.writerow([L["learner_id"], L["name_entered"], L["gender"], L["age"], L["phone_last4"],
                    raw_centre(L["centre"]), L["batch"], fmt(L["enrol_date"])])

# ---------------------------------------------------------------- write: attendance
with open(os.path.join(DATA, "attendance_register.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Centre", "Batch", "Learner ID", "Name"] + [f"S{k}" for k in range(1, 9)])
    for L in learners:
        if CENTRES[L["centre"]]["per_learner"]:
            row = []
            for k in range(1, 9):
                row.append("-" if k not in L["att"] else ("P" if L["att"][k] else "A"))
            w.writerow([CENTRES[L["centre"]]["name"], L["batch"], L["learner_id"], L["name_entered"]] + row)

headcount = {}
for code, c in CENTRES.items():
    for b in (1, 2, 3):
        for k in range(1, 9):
            if (code, b, k) in CANCELLED:
                headcount[(code, b, k)] = None
            else:
                headcount[(code, b, k)] = sum(1 for L in learners if L["centre"] == code
                                              and L["batch"] == b and L["att"].get(k))

with open(os.path.join(DATA, "attendance_headcounts.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Centre", "Batch", "Session", "Date", "Present"])
    for code in ("STP", "DEO"):
        for b in (1, 2, 3):
            for k in range(1, 9):
                n = headcount[(code, b, k)]
                w.writerow([CENTRES[code]["name"], b, k, fmt(session_date(b, k)),
                            "cancelled" if n is None else n])

# ---------------------------------------------------------------- write: skill checks
FORM_VAL = {"ok": "Done independently", "help": "Done with help", "no": "Not done"}
PAPER_VAL = {"ok": "P", "help": "H", "no": "F"}
REMARKS = ["", "", "", "", "", "beta helps at home", "UPI done on my phone (her phone no balance)",
           "very confident", "slow but tries", "needs reading glasses", "scam q - confused"]

with open(os.path.join(DATA, "skill_checks_form.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Timestamp", "Centre", "Batch", "Learner ID", "Learner name"] + TASKS)
    for L in learners:
        if L["checked"] and CENTRES[L["centre"]]["form"]:
            d = session_date(L["batch"], 8)
            stamp = dt.datetime(d.year, d.month, d.day, rng.randint(16, 20), rng.randint(0, 59), rng.randint(0, 59))
            w.writerow([stamp.strftime("%d/%m/%Y %H:%M:%S"), CENTRES[L["centre"]]["name"], L["batch"],
                        L["learner_id"], L["name_entered"]] + [FORM_VAL[x] for x in L["tasks"]])

with open(os.path.join(DATA, "skill_checks_paper.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Centre", "Batch", "Date", "Name", "T1 video call", "T2 whatsapp", "T3 UPI",
                "T4 scam", "T5 govt", "Remarks"])
    for L in learners:
        if L["checked"] and not CENTRES[L["centre"]]["form"]:
            d = session_date(L["batch"], 8)
            w.writerow([CENTRES[L["centre"]]["name"], L["batch"], f"{d.day}/{d.month}",
                        name_variant(L["name"], L["gender"]) if rng.random() < 0.3 else L["name_entered"]]
                       + [PAPER_VAL[x] for x in L["tasks"]] + [rng.choice(REMARKS)])

# ---------------------------------------------------------------- write: WhatsApp
msgs = []


def say(d, h, m, who, text):
    msgs.append((dt.datetime(d.year, d.month, d.day, h, m), who, text))


TEMPLATES = {
    "mr": ["Aaj {n} jan aale 👍", "Session {k} zala. {n} lok hote", "aaj {n} hajar. {topic} shikavla",
           "Batch {b} - {n} present aaj", "{n} lok aale, {topic} cha practice kela"],
    "hi": ["Aaj {n} log aaye", "Session {k} ho gaya, {n} present the", "{n} log the aaj, {topic} sikhaya",
           "aaj {n} aaye the. sab ne {topic} try kiya"],
    "en": ["Today {n} present", "Session {k} done. {n} attended", "{n} came today, did {topic}",
           "{n} present. {topic} went well"],
}
for code, c in CENTRES.items():
    for b in (1, 2, 3):
        for k in range(1, 9):
            n = headcount[(code, b, k)]
            if n is None or (code, b, k) == ("STP", 2, 8) or rng.random() > 0.6:
                continue
            d = session_date(b, k)
            h, m = rng.randint(17, 19), rng.randint(0, 59)
            if code == "STP" and b == 2 and k >= 5:
                who, text = COORD, f"Satpur aaj {n} aale. Mi session ghetla"
            elif code == "STP" and b == 3:
                who, text = c["fac"][3], f"Aaj {n} log aaye, {TOPICS[k]} karaya 😊"
            else:
                who = c["fac"][b]
                text = rng.choice(TEMPLATES[c["lang"]]).format(n=n, k=k, b=b, topic=TOPICS[k])
            if rng.random() < 0.5:
                say(d, h, m, who, "<Media omitted>")
                m = min(m + 1, 59)
            say(d, h, m, who, text)
            if rng.random() < 0.15:
                say(d, h, min(m + 4, 59), MANAGER, rng.choice(["👍", "Great work 🙏", "Thank you"]))

for _ in range(14):  # morning greetings and voice notes: noise
    d = START + dt.timedelta(days=rng.randint(0, 80))
    who = rng.choice([c["fac"][1] for c in CENTRES.values()] + [COORD])
    say(d, rng.randint(6, 8), rng.randint(0, 59), who, "<Media omitted>")
    say(d, rng.randint(8, 9), rng.randint(0, 59), who,
        rng.choice(["Good morning 🌸", "Shubh sakal 🙏", "Good morning all", "<Media omitted>"]))

# key events (the clues the tool should connect to the numbers)
b2_enrol = sum(1 for L in learners if L["batch"] in (1, 2))
pnv_b3 = CENTRES["PNV"]["sizes"][2]
stp_b2_last = headcount[("STP", 2, 8)]
D = dt.date
say(D(2026, 8, 3), 10, 5, MANAGER, "Namaskar sagle 🙏 Udya pasun navin batches suru. Pratyek session nantar attendance cha photo ithe taka please.")
say(D(2026, 8, 3), 10, 20, COORD, "Satpur ani Deolali register paper var ahe, photo pathva. Baki sheet madhe bhara.")
say(D(2026, 8, 18), 15, 10, "Shabana Deolali", "Aaj light nahi hai poore area me, session cancel 😔 Friday ko lenge")
say(D(2026, 8, 28), 19, 40, "Rekha Cidco", "Form link not opening on 2 phones, I noted results on paper and filled the form later in evening")
say(D(2026, 8, 28), 20, 5, "Vaishali Tai Ozar", "Ozar la network khup weak ahe, UPI live karta ala nahi, demo app var practice kela")
say(D(2026, 9, 1), 18, 12, "Sunanda Tai PNV", "Sunita Pawar tai parat aalya 😊 last batch madhe ghari adchan mule sodla hota. Navin form bharla")
say(D(2026, 9, 4), 9, 30, "Ganga Tai Satpur", "Mala ya aathvadyat ghari thoda problem ahe, aajcha session ushira suru karen")
say(D(2026, 9, 4), 19, 15, "Vaishali Tai Ozar", "Harvest suru zala, lok sakali shetat, sandhyakali thakun yetat. Attendance kami ahe pan je yetat te khup interest ne shiktat. Chhota group mule pratyekala vel deta yeto")
say(D(2026, 9, 8), 16, 40, COORD, "Satpur la aaj session nahi zala, Ganga tai aalya nahit. Lok thambun parat gele")
say(D(2026, 9, 9), 9, 15, "Ganga Tai Satpur", "Sorry sagle 🙏 amchi family Pune la shift hot ahe, mala ata yeta yenar nahi. Satpur chya lokanchi khup aathvan yeil")
say(D(2026, 9, 9), 9, 40, MANAGER, "Kalji ghya tai, all the best 🙏 Rahul, Friday pasun Satpur tu cover karu shaktos ka?")
say(D(2026, 9, 9), 9, 52, COORD, "Friday nahi jamnar, Tuesday 15/9 pasun gheto")
say(D(2026, 9, 14), 8, 30, "Sunanda Tai PNV", "<Media omitted>")
say(D(2026, 9, 14), 8, 31, "Sunanda Tai PNV", "Ganpati Bappa Morya 🌺")
say(D(2026, 9, 25), 18, 30, COORD, f"Satpur batch 2 cha test aaj nahi ghetla. Fakt {stp_b2_last} lok aale, baki lokanna next batch madhe bolavla ahe")
say(D(2026, 9, 26), 11, 0, MANAGER, "Pooja Satpur la navin batch pasun yetil. Welcome Pooja 🙏")
say(D(2026, 9, 26), 11, 20, "Pooja Satpur", "Thank you didi, first time teaching, thoda nervous hu 😅")
say(D(2026, 9, 29), 18, 45, "Sunanda Tai PNV", f"Ya batch la {pnv_b3} jan! Jaga kami padte, sagle ekdam prashna vichartat. Ekti mi saglyanna vel deu shakat nahi")
say(D(2026, 10, 1), 10, 0, MANAGER, "Funder report sathi Aug-Sep che total numbers pathva please Rahul")
say(D(2026, 10, 1), 12, 35, COORD, f"Aug-Sep madhe total {b2_enrol} enrolment (sheet pramane)")
say(D(2026, 10, 1), 12, 50, MANAGER, f"Thanks! Report madhe '{b2_enrol} people digitally empowered' lihite")
say(D(2026, 10, 9), 20, 10, "Pooja Satpur", "UPI wala session explain karna mushkil lag raha hai, log dar rahe hai paise chale jayenge. Kisi ke paas tips hai?")
say(D(2026, 10, 9), 20, 25, "Rekha Cidco", "I do a ₹1 transfer to each other first, it helps them relax")
say(D(2026, 10, 13), 9, 0, MANAGER, "Next week Satpur visit karte")
say(D(2026, 10, 23), 19, 30, MANAGER, "All batches done 🎉 Thank you everyone. Test results Monday paryant pathva.")
say(D(2026, 10, 23), 19, 45, "Shabana Deolali", "Deolali ke papers Rahul bhai ko de diye")

msgs.sort(key=lambda x: x[0])
with open(os.path.join(DATA, "whatsapp_facilitators.txt"), "w", encoding="utf-8") as f:
    for when, who, text in msgs:
        stamp = when.strftime("%d/%m/%y, ") + when.strftime("%I:%M %p").lstrip("0").lower()
        f.write(f"{stamp} - {who}: {text}\n")

# ---------------------------------------------------------------- write: funder report
with open(os.path.join(DATA, "funder_report_aug-sep-2026.md"), "w", encoding="utf-8") as f:
    f.write(f"""# Digital Saathi: Quarterly Update (August–September 2026)
**Kadam Digital Trust, Nashik**

## Highlights
- **{b2_enrol} people digitally empowered** across 5 centres in Nashik district
- 10 batches completed, with all 80 planned sessions delivered
- Learners can now make UPI payments independently and protect themselves from scam calls
- Strong community demand: Panchavati batches are full and growing

## Story of change
"Before, I had to ask my son every time I wanted to call my sister in Pune. Now I video call her myself." (learner, Cidco centre)

## Next quarter
- Continue batches at all 5 centres
- Explore expansion to 3 new centres in Sinnar and Igatpuri

*Prepared by Meera Kulkarni, Programme Manager*
""")

# ---------------------------------------------------------------- answer key
def rate(group):
    g = [L for L in group if L["checked"]]
    p = sum(L["passed"] for L in g)
    return p, len(g), (f"{100 * p / len(g):.0f}%" if g else "n/a")


lines = ["# Answer key (hidden from the tool)\n",
         f"Generated with seed {SEED}. Re-running the script reproduces exactly these numbers.\n"]
lines.append("## Story 1: growth without improvement\n")
lines.append("| Batch | Enrolments | Skill checks | Passed | Pass rate |\n|---|---|---|---|---|")
for b in (1, 2, 3):
    grp = [L for L in learners if L["batch"] == b]
    p, n, r = rate(grp)
    lines.append(f"| {b} | {len(grp)} | {n} | {p} | {r} |")
e1 = sum(L["batch"] == 1 for L in learners)
e3 = sum(L["batch"] == 3 for L in learners)
lines.append(f"\nEnrolment growth batch 1 to 3: {100 * (e3 - e1) / e1:.0f}%. Batch sizes also grow (e.g. Panchavati {CENTRES['PNV']['sizes']}).\n")

lines.append("## Story 2: two missed sessions in a row (Panchavati, Cidco, Ozar only)\n")
pl = [L for L in learners if CENTRES[L["centre"]]["per_learner"] and L["checked"]]
ps, ns, rs = rate([L for L in pl if L["streak"]])
pn, nn, rn = rate([L for L in pl if not L["streak"]])
lines.append(f"- With a streak: {ps}/{ns} passed ({rs})")
lines.append(f"- Without: {pn}/{nn} passed ({rn})")
lines.append("- Not checkable at Satpur and Deolali (headcounts only).\n")

lines.append("## Story 3: Satpur facilitator change\n")
for b in (1, 2, 3):
    p, n, r = rate([L for L in learners if L["centre"] == "STP" and L["batch"] == b])
    lines.append(f"- Satpur batch {b}: {p}/{n} passed ({r})")
others3 = rate([L for L in learners if L["centre"] != "STP" and L["batch"] == 3])
lines.append(f"- Other centres batch 3: {others3[0]}/{others3[1]} ({others3[2]})")
lines.append("- Ganga leaves (WhatsApp 9 Sep); sessions 3 and 4 of batch 2 cancelled; no batch 2 skill check; Pooja (first-time facilitator) runs batch 3.\n")

lines.append("## Story 4: Ozar, small but strong\n")
oz = [L for L in learners if L["centre"] == "OZR"]
held_slots = sum(len(L["att"]) for L in oz)
present = sum(sum(L["att"].values()) for L in oz)
p, n, r = rate(oz)
others = [L for L in learners if CENTRES[L["centre"]]["per_learner"] and L["centre"] != "OZR"]
o_att = 100 * sum(sum(L["att"].values()) for L in others) / sum(len(L["att"]) for L in others)
lines.append(f"- Attendance {100 * present / held_slots:.0f}% vs {o_att:.0f}% at Panchavati and Cidco; pass rate {p}/{n} ({r})")
for b in (1, 2, 3):
    p, n, r = rate([L for L in oz if L["batch"] == b])
    lines.append(f"- Batch {b}: {p}/{n}")
lines.append("- Batch 3's 7/7 is the tiny-sample trap: the tool should say there's too little data.\n")

lines.append("## Other traps\n")
reps = [L for L in learners if L.get("repeat_of")]
lines.append(f"- Missing data: Satpur batch 2 has no skill check results. Do not estimate them.")
lines.append(f"- Funder report claims '{b2_enrol} people digitally empowered' = batch 1+2 enrolments, including repeat learners. "
             f"Batch 1+2 learners who actually passed: {sum(L.get('passed', False) for L in learners if L['batch'] in (1, 2))}.")
lines.append(f"- Funder report claims all 80 sessions delivered; {len(CANCELLED)} were cancelled.")
lines.append(f"- Repeat learners (same phone, new ID, name spelled differently): {len(reps)}")
for L in reps:
    orig = next(x for x in learners if x["learner_id"] == L["repeat_of"])
    lines.append(f"  - {L['learner_id']} '{L['name_entered']}' = {orig['learner_id']} '{orig['name_entered']}' ({CENTRES[L['centre']]['name']}, phone {L['phone_last4']})")

with open(os.path.join(KEY, "answer_key.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

print("\n".join(lines))
print(f"\nWrote {len(learners)} enrolments, {len(msgs)} WhatsApp messages to {DATA}")
