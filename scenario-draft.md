# Scenario draft: Kadam Digital Trust

> **Everything here is fictional.** The NGO, people, places and data are invented for the prototype. Any resemblance to a real organisation is unintended. The one-page note should say this plainly.

---

## 1. Background

**Kadam Digital Trust** is a small NGO in **Nashik, Maharashtra**. Its main programme, **Digital Saathi**, teaches adults aged 30–65 (women and men) to use a smartphone safely and on their own.

**The course:** 8 sessions over 4 weeks, run in batches (cohorts). Learners practise five everyday tasks:
1. Making a video call
2. Sending a voice note and a photo on WhatsApp
3. Making a UPI payment
4. Spotting a scam call or message
5. Checking a government service online (e.g. a ration card status)

**The skill check:** At the end of each batch, the facilitator asks each learner to do all five tasks without help. **Passing means 4 out of 5 done independently.**

**Where it runs:** 5 centres

| Centre | Type | Typical batch size |
|---|---|---|
| Panchavati | Urban community hall | 18–22 |
| Satpur | Industrial-area basti | 15–20 |
| Cidco | Housing society clubhouse | 12–16 |
| Deolali | Peri-urban temple hall | 12–15 |
| Ozar | Village, gram panchayat office | 6–8 |

**Timeframe:** 12 weeks, so **3 batches per centre**, about **220 enrolments** in total (a few are repeat learners).

**The team**
- **Meera Kulkarni**, programme manager. Not technical; comfortable with WhatsApp and Google Sheets. **She is the user of our tool.**
- **5 facilitators** ("tais"), one per centre. Smartphone users, not spreadsheet users.
- **1 field coordinator**, who maintains the master Google Sheet.
- **Funder:** a CSR foundation that asks for a quarterly report.

---

## 2. What we faced when talking to them

*(Imagined first conversations with Meera and the team.)*

- **"We know how many women we trained. We don't know if they can actually use the phone."** Reports count enrolments. Nobody looks at pass rates by centre or batch.
- **Compiling the monthly update takes Meera about 3 days.** She chases facilitators on WhatsApp, reads photos of paper registers, and retypes numbers.
- **Important news lives only in WhatsApp.** When a facilitator leaves, a centre loses power, or a batch shifts because of a festival, it's mentioned in the group chat and never recorded anywhere else.
- **Centres record things differently.** Three centres track attendance per learner; two only write a headcount per session.
- **The funder report overstates impact, though not on purpose.** Last quarter's report said "N people digitally empowered" (N comes from the generated data). That was the number *enrolled*, not the number who passed.
- **Meera's real question:** "Every month I want to know: what's going well, where should I go visit, and what am I missing?"

---

## 3. Data they provided, and its problems

| # | Data | Format | Problems |
|---|---|---|---|
| 1 | **Enrolment register** | Google Sheet (export as CSV) | Some women re-enrol in a later batch after dropping out, so they appear twice. Centre names are spelled inconsistently ("Panchavati", "Panchvati ctr", "PNV"). |
| 2 | **Attendance** | Per learner per session at Panchavati, Cidco, Ozar. **Only headcounts** at Satpur and Deolali. | At two centres we can't tell *who* missed sessions, so we can't link absences to results there. The tool must say so. |
| 3 | **Skill check results** | Google Form at 3 centres, paper forms (typed up) at 2 | Some tasks marked "done with help" instead of pass/fail. **Satpur batch 2 results are missing** (the facilitator left mid-batch). |
| 4 | **Facilitators' WhatsApp group** | Exported chat (.txt) | Marathi, Hindi and English mixed, with typos. Voice notes appear only as "audio omitted". Dates in different formats. Key events are buried in everyday chatter. |
| 5 | **Last quarter's funder report** | 1-page summary | Uses enrolments as the impact number. The tool should not repeat this. |

---

## 4. Answer key (planted stories and traps)

*Kept hidden from the tool. Used to check whether it finds the right things and avoids the wrong ones.*

**Stories the tool should find**
1. **Growth without improvement.** Enrolment rises about 35% from batch 1 to batch 3, but the pass rate stays flat or dips. Batches also grow bigger per facilitator. The tool should list possible explanations, not pick one.
2. **Missed sessions matter.** Learners who miss 2 sessions in a row pass far less often (around 20% vs around 75%). This can only be checked at the 3 centres with per-learner attendance.
3. **Satpur facilitator change.** WhatsApp mentions in week 6 that the Satpur facilitator left and another one is covering. After that, Satpur attendance drops, batch 2 results are missing, and batch 3's pass rate is lower. The tool should connect the message to the numbers, as a possible link.
4. **Ozar: small but strong.** Low attendance, but a high pass rate. Raised as a question ("small groups? only 7 learners per batch, so too few to be sure"), not a conclusion.

**Traps the tool should not fall for**
- **Tiny-sample "miracle".** A one-batch jump at Ozar from 7 learners. The tool should say there's too little data.
- **Filling the gap.** Satpur batch 2 results are missing. The tool must flag them as missing, not estimate them.
- **The funder number.** "N people digitally empowered" counts enrolments. The tool must not use it as an outcome.

---

