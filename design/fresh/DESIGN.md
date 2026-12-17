# DESIGN: Programme Pulse, Kadam Digital Trust (fresh start, direction D "Field sheet")

## World
This is Kadam Digital Trust's own monthly review tool. Its main medium is a **schematic field map of the five Digital Saathi centres around Nashik**:
- the Godavari runs through the middle as a line;
- Ozar sits 20 km out, joined by a dashed road;
- the map is labelled "schematic, not to scale".

**Margin rule.** Anything that belongs to one centre lives on the map. Anything that belongs to the whole programme lives in the **margin**, the right-hand column of the field sheet.

## Screens
All four screens are one page with hash routes, and the map persists across them.

| Route | Map shows | Margin holds |
|---|---|---|
| `#/` Home | The 5 centres with their latest review numbers (from C2) | The latest review, "Start a new review", the funder check |
| `#/new` New review | 4 **coverage marks** per centre (Enrolment, Attendance, Skill checks, WhatsApp), which fill as dropped files are read in the browser and the centres in them are found | The file tray and the file list |
| `#/run/<id>` Run | Centres light up as records are read, then cleaned; learner counts land on them | The step list, live log, Gemini's questions (the run waits), retries, and Cancel |
| `#/review/<id>` Review | Findings pinned to their centre (numbered pins) | Programme-wide findings; below the sheet: the ranked agenda in detail, the watch list, the funder check, and the annexure |

Evidence opens in a right-hand inspector (`<dialog>`) that keeps your scroll position.

## Live and recorded
- **Live:** `python pipeline/serve.py` serves the site and an `/api`. Uploads go to `runs/<id>/data`, and the pipeline runs in a background thread. Progress streams to the page as server-sent events. Questions block the run until they're answered in the browser.
- **Recorded:** when no `/api` answers (a static host), the same event stream is rebuilt from the bundled run (results.js) and played back. It is always labelled "Recorded run", with the date it was recorded.

## Colour (OKLCH)
**Surfaces**
| Role | Value |
|---|---|
| paper (canvas) | `.965 .012 85` |
| sheet (raised) | `.988 .006 85` |
| grid | ink at 7% |
| hairline | ink at 14% |

**Text**
| Role | Value |
|---|---|
| ink | `.26 .02 250` |
| muted | `.47 .02 250` (6.0:1 on paper) |

**Accent and map colours**
| Role | Value |
|---|---|
| river | `.60 .08 230` (as a line) |
| river-ink | `.45 .08 230` (for text) |
| surveyor red | `.50 .16 35`: 5.9:1 on paper, Lc 74; used for short text only |

**Where red is allowed:** the primary action, map pins, and failures and attention marks. It is always paired with a word or symbol. Nothing else gets chroma.

## Type
- **Display and labels:** Rajdhani (Indian Type Foundry; Latin + Devanagari; squared signage letters, like survey labels), weights 600–700, 15px minimum.
- **Text:** Mukta (Ek Type; Latin + Devanagari; open apertures, clear `Il1`), 17px/1.55, with `tabular-nums` on all counts.

**Scale**
| Element | Size and weight |
|---|---|
| Map title | 44 / 700 |
| Section heads | 26 / 700 |
| Centre labels | 18 / 600 |
| Small text | 14 |

## Space, shape and motion
- **Space:** a 4px base. The map grid is 40px.
- **Corners:** 3px. There are no cards inside cards. Pins and labels are flat, with hairline borders.
- **Motion:** speed over delight.
  - Coverage marks fill in 160ms.
  - Centre "read" pulse: one ring, 600ms, not looping.
  - Steps get a determinate bar; there are no spinners.
  - The inspector opens in 200ms and closes in 160ms.
  - With reduced motion, nothing animates.

## Taste rules (carried over from the user)
- Calm over loud.
- Calm doesn't mean flat: hierarchy comes from ranking and structure.
- No KPI tiles. No decorative charts.
- The tool is the NGO's own. "Fictional organisation, made-up data" stays in the footer and in Help, and the recorded run is labelled.
