# Brief: Programme Pulse, Kadam Digital Trust's monthly review tool (fresh start, 2026-12-17)

## Mode
**Operate.** This is an internal tool, used once a month, for about an hour each time. The home page is the tool's front door, not a marketing page.

## Subject
Kadam Digital Trust's own tool. Each month the programme lead puts in the records the centres already keep. The tool reads them, cleans them and checks them. It ends with a ranked agenda for the monthly review meeting and a checked version of the funder report.

## Audience and scene
- **Who:** Meera Kulkarni, Programme Lead for Digital Saathi (fictional). She "curates" the month: she collects the registers, the paper sheets the facilitators typed up, and the WhatsApp group export, then runs the review with 5 facilitators and the coordinator.
- **Expertise:** knows the programme deeply, is comfortable with Excel and WhatsApp, and is not a data person.
- **Awareness:** 5, most aware. She knows the problem and has used the tool before; this is month N.
- **What she'd use otherwise:** an evening in Excel, copying WhatsApp counts by hand and writing the funder report from memory.
- **Where and when:** the office laptop in Nashik, an afternoon in the last week of the month, two days before the review meeting. Bright room. She glances at it on her phone during the meeting.
- **State of mind:** busy and slightly anxious about the funder. She wants it done right, and she wants to know what she can safely say.
- **What she already knows:** which centres are struggling, roughly. She doesn't know whether the numbers back her hunch.

## Job
- **Core tasks:** (1) start this month's review, (2) put in the files, (3) answer the few questions the tool can't settle, (4) read what to discuss and what not to claim, (5) copy safe wording for the funder.
- **Success:** she walks into the meeting with three things to discuss, knows what's too thin to claim, and has funder wording she can defend.
- **Primary action:** "Start the November review", i.e. put in this month's files.

## Content architecture
Questions she has, in the order the doubts arise:
1. Is this month's review started, and what's missing?
2. Did it read my files correctly, and what did it assume?
3. What should we discuss first?
4. Can I trust this number? (Every number must open its source.)
5. What must I not tell the funder?

**Bite / Snack / Meal:**
- **Bite:** the summary line and the top 3 items.
- **Snack:** each item's comparison and its possible reasons.
- **Meal:** evidence rows, the query, the checks, and the data map.

**Data and the form that fits it:**
- Centres and batches: 5 centres × 3 batches.
- Comparisons: two groups with a part and a whole.
- Checks: pass or fail plus detail.
- Funder claims: report said / data shows / use instead.
- Run progress: determinate steps that take minutes.

**Cut list:** KPI tile rows, "AI insights", decorative charts, marketing copy, a testimonial carousel, stock photos.

## Application ergonomics
- **Posture:** transient-to-sovereign. A monthly ritual, Comfortable density (40–44px controls), mainly pointer use on a laptop. The results are read on a phone too.
- **Navigation:** a slim top bar (organisation, programme, Reviews, Data, Help). Home = this month's status plus past reviews. The run view is linear. Results get a section index; evidence opens in a side inspector that keeps the scroll position.
- **States:**
  - Home: first run (no reviews yet), a review in progress, a review ready.
  - Upload: empty, files added, unreadable file, duplicate file, missing expected file (with "continue anyway").
  - Run: running (> 10 s, so determinate, with Cancel), waiting for you (questions), Gemini busy/retrying, failed (inputs kept, retry), done.
  - Results: a check failed, too few to tell, missing data.

## The world
1. **The hajeri register:** long ruled attendance notebooks, P/A in blue ballpoint, totals circled in red.
2. **The rubber stamp and ink pad** on the office table: "RECEIVED", "VERIFIED", date stamps.
3. **The WhatsApp group** "Digital Saathi Facilitators": attendance photos, "aaj 14 hote", the voice notes.
4. **Kadam (कदम) means "a step".** The organisation's name is about steps, and the course is 8 sessions, one step at a time.
5. **The centres:** Panchavati (temple-town lanes by the Godavari ghats), Satpur (industrial basti), Cidco (housing colony clubhouse), Deolali (camp), Ozar (gram panchayat hall, 20 km out).
6. **The P/H/F skill-check sheet,** filled in pencil by facilitators.
7. **The first UPI payment, the first video call:** the five tasks are the programme's real outcomes.
8. **The monthly review meeting:** a table, chai in steel cups, the printed agenda, one laptop.
9. **The funder report:** a printed PDF with a cover page and "people digitally empowered".
10. **Marathi and English** side by side on notices, the Devanagari numerals on the wall calendar, the date written as 28/8.

**Feeling:** "The month is in order, and I know what I can stand behind."
**Metaphor:** an organisation's own record-keeping, made trustworthy.

## Slop zone (the generic version to avoid)
- **Font:** Inter or Geist everywhere; a serif display for "warmth".
- **Palette:** SaaS purple with a gradient; NGO-teal plus sunflower; Tasteful Cream with terracotta.
- **Hero:** "Turn your data into impact ✨" over a dashboard mockup in a fake browser.
- **Layout:** sidebar plus 4 KPI tiles plus donut and line charts plus "AI insights" card; or a landing page with 3 feature cards.
- **Motion:** a spinner with "Analyzing…" and fake percentages; cards fading up on scroll.
- **Copy:** "Empower your impact", "AI-powered insights", "seamless".

## Content and assets
- **Real copy:** the programme config and real run outputs (results.json).
- **Imagery:** none; the records themselves are the imagery.
- **Proof:** only computed numbers.
- **Placeholders:** organisation logo (an invented wordmark is fine because the organisation is fictional); no photos.

## Hard constraints
- **Honesty:** the organisation and data are fictional, and that must still be stated (in the footer and About), although the tool is written as the organisation's own. No invented results. Gemini never types numbers. No causal claims.
- **Privacy:** real learner data can't go to the free Gemini tier. Uploads in the hosted version stay in the browser. Live mode runs only on the organisation's own machine.
- **Accessibility:** WCAG 2.2 AA; APCA targets.
- **Tech:** static HTML/CSS/JS with no build step, plus a stdlib-only Python local server for live mode.
- **Languages:** English UI with Marathi touches. Avoid fake Marathi; use only short, correct phrases.
- **User taste rules (carried over):** calm over loud; calm doesn't mean flat (hierarchy from ranking and structure); violet is ink, never a glow; no KPI tiles; no decorative charts.

## Dials (1–10)
| Dial | Setting |
|---|---|
| Experimentality | 5 |
| Motion | 3 |
| Density | 5 |
| Color intensity | 4 |
| Playfulness | 3 |

## What would make a polished result feel wrong?
- It looks like a startup's SaaS dashboard, or like a hackathon demo.
- It makes the programme look better than the data says.
