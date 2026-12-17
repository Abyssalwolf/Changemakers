# DESIGN: Programme Pulse, "Violet Stamp"

**World:** the manila office file opened at the monthly review. Carbon-copy slips, violet office-stamp ink, register ledgers.
**Layout concept:** the page is a file. A cover sheet, then clipped stacks of slips (one stack per section), the funder report with corrections in the margin, an annexure ledger and a routing slip.
**Signature:** violet rubber stamps are code's checks. They land with a short thunk as each slip comes into view. Tap one to see exactly what was checked. Every number is underlined in violet; tap it to see the row it came from. Each slip can flip to its carbon copy, which is Gemini's draft with placeholders.
**Delight thesis:** Meera should feel she can trust and defend every number, because this tool is about honest checking. So the signature interaction is a stamp on every finding that shows what was checked.

## Tokens
| Role | Value | Use |
|---|---|---|
| `--file` | `oklch(.84 .05 78)` | page background (manila file board), with fibre grain |
| `--file-ink` | `oklch(.40 .05 70)` | short labels on the file |
| `--slip` | `oklch(.985 .006 95)` | white slip: cover, What changed, funder, annexure |
| `--slip-yellow` | `oklch(.945 .065 95)` | Worth a look |
| `--slip-pink` | `oklch(.93 .04 355)` | Can't tell yet |
| `--ink` | `oklch(.27 .035 268)` | carbon ink: all body text |
| `--muted` | per surface: `.46 .03 268` (white), `.45 .05 80` (yellow), `.42 .05 355` (pink) | secondary text, tinted from its surface |
| `--stamp` | `oklch(.44 .19 298)` | stamps, verified numbers, focus, selection, links. Never a gradient. |

**Proportions:** about 55% file, 40% slips, 5% violet.

**Type**
- Instrument Sans, variable widths 75–100 and weights 400–700. Display text is condensed at width 75, weight 700, tracking −0.03em. Body is 18px/1.55 at width 100.
- Tiro Devanagari Marathi is used only for the Marathi masthead line.
- Scale: 15 / 18 / 24 / 26 (summary) / clamp(2.2–3.6rem) section titles / clamp(3.2–8.5rem) masthead.
- Numbers use `tabular-nums`.

**Space:** a 4px scale (4, 8, 12, 16, 24, 32, 48, 64, 96, 128). Slips stack 24px apart, and sections are 128px apart.

**Surfaces**
- Paper corners have a 2px radius.
- The drawer has a 14px radius where it meets the screen edge.
- Stamps have a 3px radius, or are oval (too few) or dashed (missing). Meaning is carried by shape and words, never by colour alone.

**Shadow:** paper on board uses `0 1px 0 oklch(.6 .05 70/.35), 0 10px 24px -14px oklch(.35 .05 60/.5)`.

**Motion**
- Material: paper and rubber.
- Stamp landing: 320ms, scale 1.6 → 0.96 → 1 with ink blur 2px → 0, using `cubic-bezier(.16,1,.3,1)`. It plays once per slip, when the slip is 40% in view.
- Drawer: 240ms in, 180ms out.
- Reduced motion: stamps appear with no movement.

**Voice:** plain, warm, short. Name the centre. Never claim a cause.

## Taste rules
- **Calm over loud** (user, 2026-12-14: v1 felt "too in-your-face and overwhelming"). The content leads and the world is a quiet backdrop. The masthead is modest, there's one stamp per finding at most, and details sit behind disclosure. No rotated papers, no sticky coloured tabs, no heavy grain. v1 is kept in site/v1/ for comparison.
- No KPI tile row, no charts for decoration, no "AI insights ✨".
- Violet is ink. It never becomes a gradient or a glow.

---
# v2 "Quiet File" (current)
Same world, with the volume turned down. Read mode: one calm column, findings as plain rows, detail on demand.

**Layout concept:** a typed review memo clipped inside the file. A single column of 720px, left-aligned. The manila file shows only as a narrow cover strip at the very top.

**What changed from v1**
- Masthead: 9rem → 2.75rem. The summary leads.
- Slips on manila → findings as rows on one sheet, separated by hairlines. Section paper colour (white, yellow, pink) survives only as a small paper chip beside each section heading, always with its text label.
- Stamps: from 1–2 per slip, rotated, animated → one small stamp per finding (the most important one), rotated −2°. Only the cover stamp lands.
- Numbers: from heavy dotted underline → weight 600 with a 1px violet underline at 45% opacity, turning solid violet on hover.
- Tabs: sticky coloured tabs → a quiet contents line under the cover.
- Detail: reasons, next step, evidence and draft sit behind "Details" (`aria-expanded`). Annexure and "How this was made" are collapsed by default.

**Tokens (v2)**
- `--page`: oklch(.975 .01 90), register paper, used as the whole canvas
- `--sheet`: oklch(.99 .004 95)
- `--file`: oklch(.93 .035 80), used only for the cover strip and the "Fictional" label
- `--ink`, `--stamp`: as v1
- `--muted`: oklch(.47 .025 268)
- `--rule`: ink at 10%

**Type:** masthead 44px at width 75 and weight 700; section headings 26px at width 85 and weight 650; finding titles 20px at weight 600; body 18px/1.6; small text 15px.

**Motion:** the cover stamp lands once (260ms, scale 1.25 → 1). Details expand over 220ms by animating grid rows. Nothing else moves.

---
# v3 "Review Agenda" (current)
**User feedback on v2 (2026-12-14):** "no proper separation or particular hierarchy… feels like the previous design was just stripped down." The user chose the Review Agenda structure from 3 options; Register-with-margins and Colour bands were not chosen.

**Taste rule:** calm doesn't mean flat. Hierarchy must come from *ranking and structure*, not decoration: an obvious first thing to read, clearly separated zones, and proof visible next to each claim.

**Layout concept:** the page is the agenda for Meera's monthly review meeting.

**Zones, each a distinct full-width band**
1. **Masthead** (manila): file label, title, period, summary, cover stamp.
2. **Agenda** (white sheet): "Things to discuss at this review", ranked 1–3 by Gemini. This is a real sequence, so the numbering is legitimate. Each item has a large agenda numeral, a title, a short body, a **comparison figure** (bars with big percentages and counts), possible reasons and a next step side by side, and evidence links.
3. **Also this month** (page colour): the remaining findings as compact two-column entries.
4. **Watch list** (pink band): things we can't tell yet, as compact rows with their stamp.
5. **Funder report** (white sheet): a three-column table: "Report said", "What the data shows", "Use instead".
6. **Back of the file** (manila): Annexure and "How this was made", folded.

**Hierarchy scale:** agenda numeral 72px at width 75 and weight 300; agenda title 28px/650; figure percentages 40px/650; band headings 30px at width 80 and weight 700; body 18px; small text 15px.

**Bars:** ink for the group the finding is about, muted ink for the comparison group. Each value is printed as text, never shown by bar length alone.

---
# Start page and processing view (v3 system, added 2026-12-15)
**Why:** the report alone skipped the product's front half. The flow is now start page (index.html) → processing (index.html#run) → agenda (report.html).

**Start page:** the manila band holds the pitch on the left and the **tray** on the right: a white sheet with a "This month" folder tab, a dashed drop zone, and one violet primary button, "Use the sample month". Below that: "What it promises" (4 ruled pairs, not cards), the sample files with download links, and a footer.

**Honesty:** the static site has no Gemini key. If you drop your own files, they're profiled in the browser only (rows, columns) and never sent anywhere. The page then says plainly that the online demo can't analyse them, and points to `python pipeline/run.py`.

**Processing view:** a **replay** of the recorded run, labelled as such, with real Gemini minutes and the number of cached calls. Everything it shows comes from results.js.
- A steps rail: 6 steps, each naming who does it (Gemini, You, Code). On mobile it becomes a segmented bar.
- The log follows new lines, and stops following if the reader scrolls up.
- "Checking with you" pauses for the person: Gemini's real questions, each with its best guess. "Not quite" explains what the full tool would do.
- "Skip to the end" fast-forwards.

**Signature, the blanks:** in the Writing step, the summary appears with `{{C1.2.pass_pct}}` blanks, and code inks the numbers in one by one (300ms ink fade). It shows the core promise rather than just stating it.

**Loading motion:** the current step gets a pen line that writes under its name (1.6s loop). Lines enter at 220ms with a 6px rise, and counters tick for 650ms. There are no spinners. With reduced motion everything appears instantly.
