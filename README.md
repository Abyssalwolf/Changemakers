# Programme Pulse

**Live prototype:** https://abyssalwolf.github.io/Changemakers/

Programme Pulse is a monthly review tool for an NGO programme lead. She puts in the records her centres already keep (registers, skill-check sheets, the WhatsApp group export, last quarter's funder report). The tool works out what each file holds and asks her about anything it isn't sure of. It ends with three things:
- a ranked agenda for the review meeting;
- a watch list of things too thin to claim;
- a checked version of the funder report, with wording she can stand behind.

It was built for Round 2 of the 10x Impact Labs AI Changemaker Cohort 2 (Option 1, Impact intelligence).

> **Everything here is fictional.** Kadam Digital Trust, its Digital Saathi programme, its five centres in Nashik, and every learner and message were made up for this prototype. Any resemblance to a real organisation is unintended.

## The rule that shapes everything: the AI never types a number
- **Gemini** reads the messy files and puts findings into words. It also suggests extra questions to ask the data.
- **Code** does every count. Gemini writes sentences with blanks such as `{{C1.2.pass_pct}}`, and code fills each blank from a query result and checks it. Any number Gemini types itself is caught and sent back.
- **Small groups aren't results.** A group under 10 people is shown as "too few to tell", however striking it looks.
- **Missing stays missing.** A centre with no skill checks shows as a gap, never a zero.
- **Patterns, not causes.** Causal wording ("as class sizes grew", "lowers pass rates") is caught by code and sent back to be rewritten. Every pattern comes with at least two possible reasons.
- **Checked before shown.** Totals must add up, every form must be kept, and WhatsApp headcounts must match the registers. A failed check is shown, not hidden.

## Two ways to use it
| | What it does |
|---|---|
| **Hosted copy** (the link above) | Shows the review from a real recorded run. "Preparing a review" is a labelled playback of that run. You can drop your own files to see which centres they cover; this check happens in your browser and nothing is uploaded. |
| **Live, on your own computer** | Runs the full pipeline on uploaded files, streams progress to the page, and pauses for the programme lead's answers. |

To run it live:

```
pip install duckdb pandas rapidfuzz google-genai
python pipeline/serve.py          # then open http://127.0.0.1:8792
```

Put a Gemini key in `.env` as `GEMINI_API_KEY=...`. The Gemini answers from the recorded run are saved in `cache/`, so the sample files ("Use last quarter's records") run end to end without a key. The server only listens on this computer (127.0.0.1).

## What's in the repo
| Path | What |
|---|---|
| `site/` | The tool: `index.html`, `pulse.js`, `pulse.css`, `org.js` (the NGO's settings and centre map). `results.js` is the recorded run. `earlier/` holds three earlier designs. |
| `pipeline/` | `read.py` (Gemini maps the files), `clean.py` (joins records, links re-enrolled learners), `analyse.py` (fixed questions plus Gemini-suggested SQL, run by code), `write.py` (Gemini writes with placeholders; code fills and checks them), `run.py`, `serve.py` (live mode), `score.py` |
| `data/` | The made-up source files, as messy as real ones |
| `scripts/generate_data.py` | Generates the data, with planted stories and traps |
| `answer_key/` | What the planted stories are. The pipeline never reads it; `score.py` compares its output against it afterwards. |
| `design/` | Design brief, directions and system for the final design (`design/fresh/`) and the earlier rounds |
| `out/` | The recorded run: `results.json`, `data_map.json`, `score.json`, `run.log` |

Built with Claude Code (Claude Opus) as a pair programmer and design partner, and with Google Gemini as the engine inside the tool.
