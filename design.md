# Design: Programme Pulse (prototype)

**For:** Meera, programme manager at Kadam Digital Trust (fictional)
**Question it answers each month:** What changed? What's worth a look? What can't we tell yet?

---

## Core principle
**The LLM understands and reasons. Code does every calculation.**
- The LLM reads messy files, works out what they mean, decides what to look into, writes the queries and writes the summary.
- Code runs every query. No number reaches Meera unless code produced it.

---

## How it works

```
 messy files ──► 1. Read ──► data map ──► Meera confirms ──► 2. Clean ──► clean tables
                   (LLM)      (saved)                          (code)          │
                                                                               ▼
 results.json ◄── 5. Check ◄── 4. Write ◄── 3. Analyse: fixed core + LLM-planned queries
  (website)        (code)       (LLM)          (code runs every query)
```

### 1. Read (LLM)
- For each file, code sends the LLM a sample: the first rows, column stats, and a slice of the chat.
- The LLM returns a **data map** in a fixed JSON format, covering:
  - what each file is: enrolment, per-learner attendance, headcounts, skill checks, chat or report
  - which column means what
  - what each code means ("H" → with help)
  - centre aliases ("Devlali" → Deolali)
  - **questions for Meera** wherever it isn't sure
- The confirmed map is saved. The next month starts from it, so the LLM only flags what's new or different.

### 2. Clean (code)
Code applies the map and builds clean tables in **DuckDB**, a small local database:
- `learners`, `attendance`, `headcounts`, `skill_results`
- **Repeat learners:** code matches on centre + phone + similar name. Any uncertain match is listed for Meera to confirm.
- **Paper results:** these have names only, so code links them to learner records by centre + batch + name (handling initials and spelling). Unmatched rows are kept and flagged, never dropped.
- **WhatsApp:** the LLM pulls events into an `events` table (date, centre, type, summary, the message they came from). Examples: a facilitator leaving, a cancelled session, a missed test, a festival, power cuts.

### 3. Analyse (LLM plans, code calculates)
- **Fixed core (always runs):** enrolment, repeat learners, attendance rate, sessions held vs cancelled, and pass rate, by centre and batch.
- **Exploration:** the LLM sees the table structure, the core results and the events, then suggests questions and writes **read-only SQL** for each. Code runs the SQL, and the LLM sees the results and can ask follow-ups. This is capped at about 2 rounds and 12 queries.
- Every query and its result is saved with an ID (Q1, Q2…).

### 4. Write (LLM)
- The LLM writes the findings as cards, but **it cannot type numbers.** It inserts placeholders such as `{{Q4.passed}}/{{Q4.total}}`, and code fills them in from the saved results.

### 5. Check (code)
- **Number check:** any number in the text that didn't come from a placeholder means the card is flagged, and the stray number is highlighted.
- **Small-sample rule:** if any count a card relies on is under 10, code relabels the card *"Too few to tell"*, whatever the LLM wrote.
- **Required parts:** every "worth a look" card must list at least 2 possible explanations and a next step. Otherwise it is rejected and rewritten once.
- **Gaps:** missing data such as Satpur batch 2 always appears under *"What we can't tell yet"*.
- **Sanity checks** catch a wrong query:
  - learners in clean tables = rows in the enrolment file
  - pass + fail + not checked = enrolled
  - headcounts match the counts facilitators posted on WhatsApp
- **Funder report check:** the LLM pulls out the report's claims, each claim is matched to a query, and the two are compared. Example: "136 people digitally empowered" vs 136 enrolled (16 repeats) and 67 passed.

---

## The website (static)
A single page for a non-technical reader, in plain language.

1. **Header:** month, programme, and a one-line summary
2. **Three sections:** What changed · Worth a look · What we can't tell yet
3. **Finding cards:** each has
   - a one-sentence claim
   - the evidence (click a number to see the rows or WhatsApp messages behind it)
   - the sample size
   - other possible explanations
   - a suggested next step
4. **Data health:** files received, what was merged or fixed, what's missing, what Meera confirmed
5. **Funder report check:** each claim beside what the data supports, with suggested wording
6. **"How this was made"** (for the judges): the pipeline, which steps were AI and which were code, and the check results

---

## Setup and constraints
- **Pipeline:** Python run locally, using `google-genai` (Gemini free tier) and `duckdb`.
  - The model name is a setting, and I'll check which models are available when building.
  - The API key comes from an environment variable and is never committed.
- **Saved LLM responses:** every response is cached to disk, so re-runs are free, give the same results, and stay within rate limits.
- **Submission:** the pipeline runs once and the results are baked into the static site. Upload-and-run is shown as a recorded demo.
- **Hosting:** any free static host (GitHub Pages, Netlify or Vercel), or a published artifact.
- **Privacy note for the one-page note:** Gemini's free tier may use submitted data to improve Google's products. That's fine for made-up data, but **real beneficiary data should use a paid or no-training tier, or be anonymised first.**

---

## Testing against the answer key
`answer_key/` is never read by the pipeline. A separate script compares the pipeline's output with it:
- Did it find stories 1–4?
- Did it avoid all 3 traps?
- Do the numbers match?

The result ("found 4/4, avoided 3/3") goes into the one-page note.

---

## Phases
1. **Core:** pipeline steps 1–5 on the August–October data, and the static site
2. **Answer-key test**
3. **Stretch, to show it adapts to format changes:** a second month (November) with renamed columns, Cidco moving to paper, a new centre and a new facilitator. The tool should reuse the saved map and ask only about the changes.

## Out of scope
- Logins
- Live upload on the public site
- Multiple NGOs
- Real data
