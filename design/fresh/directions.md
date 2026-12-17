# Directions: Programme Pulse, fresh start (2026-12-17)

All four directions keep the user's taste rules: calm, but with structure and hierarchy, and no KPI tiles. Every number opens its own evidence.

**Typefaces.** Each direction pairs faces from Indian foundries with Latin and Devanagari in the same family, so the Marathi touches aren't a bolted-on second font.

---

## A. Hajeri Ledger: the expected one (closest to v3; marked slop zone for this project)
The tool is the office's ruled attendance register.

**Colour:**
| Role | Colour |
|---|---|
| Paper | `oklch(.975 .008 95)` |
| Ruled lines | `oklch(.62 .09 245 / .35)` |
| Ballpoint blue (accent) | `oklch(.38 .12 262)` |
| Red pen (totals, failures) | `oklch(.55 .17 28)` |
| Text | `oklch(.25 .02 260)` |

**Type:** Hind, a workmanlike Indian sans that reads like printed government forms, with Courier Prime figures in the register columns.

**Layout:** every screen is a ruled sheet: a margin column (stamps, notes), a main column, and right-aligned totals.

**Signature:** checked totals get a hand-drawn red circle.

**Why it's the slop zone:** it re-uses the paper and stamp world the user has seen three times. It's safe and familiar.

---

## B. Kadam: the step track (brand-led)
"Kadam" means a step. The organisation's mark is a step, and the whole tool is one track of steps.

```
┌ Kadam Digital Trust · Digital Saathi ───────── Reviews  Data  Help ┐
│                                                                     │
│  November review              due Thu 26 Nov · meeting Sat 28       │
│  ●━━━●━━━◐───○───○───○───○                                         │
│  Files Read Ask Clean Analyse Write Check                           │
│  [ Put in November's files ]   3 of 7 expected files in             │
│                                                                     │
│  Past reviews                                                       │
│  October   ●━●━●━●━●━●━●  3 to discuss · 4 on watch   Open →        │
│  September ●━●━●━●━●━●━●  ...                                       │
└─────────────────────────────────────────────────────────────────────┘
```
**Colour:** limewash walls and jamun ink.
| Role | Colour |
|---|---|
| Canvas (limewash) | `oklch(.975 .012 105)` |
| Raised surface | `oklch(.99 .006 105)` |
| Brand ink (jamun fruit, deep purple-red) | `oklch(.40 .12 352)` |
| Text | `oklch(.24 .03 330)` |
| Success (neem green) | `oklch(.52 .11 150)` |
| Failure | `oklch(.55 .16 35)` |

Jamun sits 150° from the success green and about 40° from the failure colour. Neutrals are tinted towards jamun at C ≤ 0.012.

**Type:** Anek Latin/Devanagari (Ek Type), using its width axis: condensed and bold for step names and headings. Mukta (Ek Type) for body text: open apertures, a clear `Il1`, and the same family covers मराठी. Tabular numerals on every count.

**Layout:**
- The step track is the spine of every screen.
- Home: this month's track plus past months as completed tracks.
- Run: the same track comes alive.
- Results: the track's last node opens the agenda (ranked items with comparison bars, evidence in an inspector).

**Medium:** the track, made of SVG nodes and lines.

**Signature:** the step track. One object carries the organisation's name, the month's status, live progress and history.

**Motion:** the line between steps fills as code finishes each step, using its real timings. Nothing else moves.

---

## C. Saathi: the conversation (strange)
The tool works like the group chat Meera already lives in. She drops files into the thread; Pulse replies with what it read. Questions arrive as reply buttons, and the agenda arrives as messages she can forward. Ticks become the proof: ✓ means read, ✓✓ means checked by code.

```
┌ Pulse · Digital Saathi review ──────────────────────┐
│                     [📎 7 files: November]  Meera ✓✓│
│ Pulse: I read 7 files. 2 questions before I start:  │
│  "P / H / F mean independent / help / not done?"    │
│  [Yes] [Not quite]                                  │
│ Pulse: ▍typing… (analysing 21 questions)            │
│ Pulse: 3 things to discuss on Saturday ▸            │
└─────────────────────────────────────────────────────┘
```
**Colour:**
| Role | Colour |
|---|---|
| Canvas | `oklch(.96 .01 230)` |
| Her bubbles | `oklch(.93 .04 160)` |
| Pulse bubbles | `oklch(.995 .003 230)` |
| Accent | `oklch(.45 .12 250)` |

It must not copy WhatsApp's branding.

**Type:** Baloo 2 (Ek Type, rounded and friendly) for names; Mukta for text.

**Signature:** the double tick that means "checked by code".

**Risk:** an agenda and a funder table read badly as chat bubbles, and it gets close to imitating WhatsApp.

---

## D. Field sheet: the centre map
The medium is a schematic map of the 5 centres around Nashik: the Godavari as a line, and Ozar 20 km out.
- **Home:** the map, with each centre's month status (files in, missing).
- **Run:** centres fill in as their records are read.
- **Results:** findings are pinned to their centre (Satpur, Ozar); programme-wide findings sit in the margin.

```
┌ Kadam · Digital Saathi ─────────────────────────────┐
│   ╭─ Godavari ─────────╮        • Ozar (20 km) ◔    │
│  ● Panchavati ✓   ● Cidco ✓                         │
│        ● Satpur ◔ (paper sheets missing)            │
│              ● Deolali ✓                            │
│ [Put in November's files]   Margin: whole programme │
└─────────────────────────────────────────────────────┘
```
**Colour:** survey sheet.
| Role | Colour |
|---|---|
| Paper | `oklch(.965 .012 85)` |
| River | `oklch(.60 .08 230)` |
| Ink | `oklch(.26 .02 250)` |
| Surveyor's red (accent) | `oklch(.56 .17 35)` |

**Type:** Rajdhani (Indian Type Foundry; squarish signage letters) for map labels; Mukta for text.

**Signature:** the centre map.

**Risk:** programme-wide findings (such as missed sessions) have no place on the map, and the map is weak on a phone.

---

## Ranking (by fit to the world and the brief)
1. **B, Kadam:** it nods to the organisation by name, and one object unifies home, upload, run and results. It carries live progress honestly, works on a phone (the track wraps into a vertical list), and is new for this user.
2. **D, Field sheet:** a strong data-to-form fit for centre stories, but weak for programme-wide findings and on mobile.
3. **C, Saathi:** memorable, but it bends the agenda into chat and risks imitating WhatsApp.
4. **A, Ledger:** safe, but a repeat of earlier rounds.

**User's pick (2026-12-17): D, Field sheet / centre map**, chosen after seeing rough home-screen mockups of all four (design/fresh/mock/). The known risks to solve in the build: programme-wide findings live in a margin of their own, and on phones the map becomes a compact strip above a list.
