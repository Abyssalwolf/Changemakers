/* Programme Pulse · Kadam Digital Trust. One page, four views, one field map.
   Live mode: pipeline/serve.py answers /api and runs the pipeline on this computer.
   Recorded mode (static host): the bundled run in results.js is shown, and "preparing" it is a labelled playback. */
(() => {
  const ORG = window.ORG, BUNDLED = window.PULSE;
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const nf = new Intl.NumberFormat("en-IN");
  const fmt = (v) => (typeof v === "number" ? nf.format(v) : esc(v));
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const sleep = (ms) => new Promise((r) => setTimeout(r, reduce ? 0 : ms));
  const dateText = (iso) => { const d = new Date(iso); return isNaN(d) ? esc(iso || "") : d.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }); };

  const S = { live: false, reviews: [], cache: {}, files: [], run: null, view: null };

  /* ---------- text with checked numbers ---------- */
  const glue = (segs) => {
    const out = [];
    (segs || []).forEach((s, i) => {
      if (!("t" in s)) { out.push({ ...s }); return; }
      let t = s.t;
      const prev = out[out.length - 1];
      if (prev && !("t" in prev)) { const m = t.match(/^[%)\].,;:!?’”]+/); if (m) { prev.after = m[0]; t = t.slice(m[0].length); } }
      const nxt = segs[i + 1];
      if (nxt && !("t" in nxt)) { const m = t.match(/[(\[“‘]+$/); if (m) { nxt._before = m[0]; t = t.slice(0, -m[0].length); } }
      out.push({ t });
    });
    return out.map((s, i) => (!("t" in s) && segs[i] && segs[i]._before ? { ...s, before: segs[i]._before } : s));
  };
  const numBtn = (n, label = "") => {
    if (!n) return "";
    if (!n.ok) return `<mark class="num num--missing" title="This number couldn’t be matched to the records">${fmt(n.v)}</mark>`;
    if (!n.ref) return `<span class="tnum">${fmt(n.v)}</span>`;
    return `<button type="button" class="num" data-ref="${esc(n.ref)}" aria-label="${fmt(n.v)}${label}: show where this number comes from">${fmt(n.v)}</button>`;
  };
  const seg = (segs) => glue(segs).map((s) => {
    if ("t" in s) return esc(s.t);
    const h = numBtn(s);
    return (s.before || s.after) ? `<span class="nw">${esc(s.before || "")}${h}${esc(s.after || "")}</span>` : h;
  }).join("");
  const plain = (segs) => (segs || []).map((s) => ("t" in s ? s.t : s.v)).join("");

  /* ---------- technical details: off for the programme lead, on for whoever runs or assesses the tool ---------- */
  const TECH_KEY = "pulse-tech";
  const tech = () => document.body.classList.contains("tech");
  const tx = (html) => `<span class="tech-only">${html}</span>`;
  function setTech(on) {
    document.body.classList.toggle("tech", on);
    try { localStorage.setItem(TECH_KEY, on ? "1" : ""); } catch {}
    $$("[data-tech-toggle]").forEach((b) => { b.textContent = on ? "Hide technical details" : "Show technical details"; b.setAttribute("aria-pressed", String(on)); });
  }
  const CHECK_NAMES = {
    "Every enrolment row is in the clean data": "Everyone on the enrolment lists is included",
    "Every skill check form is kept": "Every skill-check result is included",
    "Passed + not passed + not checked = enrolled": "Passed, not passed and not yet checked add up to everyone enrolled",
    "Headcounts posted on WhatsApp match the registers": "Attendance posted on WhatsApp matches the registers",
    "Every query ran": "Every question put to the records got an answer",
  };
  const plainCheck = (c) => {
    const name = CHECK_NAMES[c.name] || c.name;
    let detail = String(c.detail || "");
    const lines = detail.match(/;\s*differences at lines\s*\[([^\]]*)\]/);
    detail = detail.replace(/;\s*differences at lines\s*\[[^\]]*\]/, "").replace(/; (\d+) linked to a learner, (\d+) could not be linked/, "; $2 couldn’t be matched to a learner");
    if (/^All queries ran$/.test(detail)) detail = "";
    return { name, detail: c.ok ? tx(esc(detail)) : esc(detail) + (lines ? ` (WhatsApp line ${esc(lines[1])}) ` : ""), raw: c };
  };
  const colName = (c) => String(c).replace(/_pct$/, " %").replace(/^pct_/, "% ").replace(/_/g, " ");
  const cellText = (v) => (typeof v === "string" ? esc(v.replace(/_/g, " ")) : v == null ? "–" : v === true ? "yes" : v === false ? "no" : fmt(v));
  const byText = (by) => /demo run/i.test(by || "") ? "best guess accepted automatically in the recording" : esc(by || "");

  /* ---------- centres ---------- */
  const lower = (s) => String(s || "").toLowerCase();
  const centreFor = (value) => ORG.centres.find((c) => c.aliases.some((a) => lower(value).includes(a)));
  const centresIn = (text) => ORG.centres.filter((c) => c.aliases.some((a) => new RegExp(`\\b${a}`, "i").test(text || "")));

  function drawCentres(fn) {
    const box = $("#ctrs"), list = $("#ctr-list");
    box.innerHTML = ""; list.innerHTML = "";
    ORG.centres.forEach((c) => {
      const v = fn(c) || {};
      const left = c.x > 800;
      const el = document.createElement("div");
      el.className = `ctr${left ? " ctr--left" : ""} ${v.cls || ""}`;
      el.dataset.centre = c.name;
      el.style.cssText = `left:${c.x / 10}%;top:${c.y / 6.2}%;--y:${c.y / 620}`;
      el.innerHTML = `<button type="button" class="dot" data-centre-dot="${esc(c.name)}" aria-label="${esc(c.name)}${v.label ? ": " + esc(v.label) : ""}"></button>
        <div class="tag"><b>${esc(c.name)}</b><span class="where">${esc(c.where)}</span>${v.html || ""}</div>`;
      box.append(el);
      const li = document.createElement("li");
      li.innerHTML = `<b>${esc(c.name)}</b><span class="stat">${v.listText || esc(c.where)}</span><span class="side">${v.side || ""}</span>`;
      list.append(li);
    });
  }
  const ctrEl = (name) => $(`.ctr[data-centre="${CSS.escape(name)}"]`);

  /* ---------- reviews ---------- */
  const summaryOf = (d, id) => ({
    id, generated: d.generated, period: d.programme?.period,
    discuss: d.cards.filter((c) => c.section !== "cant_tell").length,
    watch: d.cards.filter((c) => c.section === "cant_tell").length, numbers: d.numbers,
  });
  async function loadReview(id) {
    if (S.cache[id]) return S.cache[id];
    let d = null;
    if (S.live) { const r = await fetch(`/api/reviews/${encodeURIComponent(id)}`); if (r.ok) d = await r.json(); }
    else if (id === "recorded") d = BUNDLED;
    if (d) S.cache[id] = d;
    return d;
  }
  const agendaOf = (d) => {
    const disc = d.cards.map((c, i) => ({ c, i })).filter((x) => x.c.section !== "cant_tell").sort((a, b) => (a.c.rank ?? 99) - (b.c.rank ?? 99));
    const watch = d.cards.map((c, i) => ({ c, i })).filter((x) => x.c.section === "cant_tell");
    const where = (c) => centresIn(plain(c.title) + " " + plain(c.body)).map((x) => x.name);
    return { disc: disc.map((x, k) => ({ ...x, n: k + 1, where: where(x.c) })), watch: watch.map((x) => ({ ...x, where: where(x.c) })) };
  };
  const MIN = () => (S.current?.programme?.min_sample || BUNDLED?.programme?.min_sample || 10);
  const passText = (x, withBatch = true) => {
    const b = withBatch ? `batch ${x.r.batch}: ` : "";
    if (x.r.pass_pct == null || !x.r.checked) return `${b}<span class="warn">no skill checks</span>`;
    if (x.r.checked < MIN()) return `${b}${withBatch ? "too few to tell" : "too few"} (${numBtn({ v: x.r.checked, ok: true, ref: `C2.${x.i}.checked` }, " checked")})`;
    return `${b}<b>${numBtn({ v: x.r.pass_pct, ok: true, ref: `C2.${x.i}.pass_pct` }, " percent")}%</b>${withBatch ? " passed" : ""}`;
  };
  const watchPin = (list, href, jump) => !list.length ? "" :
    `<a class="pin pin--watch" href="${href}"${jump ? ` data-jump="${jump}"` : ""} aria-label="${list.length} on the watch list">?${list.length > 1 ? list.length : ""}</a>`;
  const c2 = (d, centre) => (d.queries?.C2?.rows || []).map((r, i) => ({ r, i })).filter((x) => lower(x.r.centre) === lower(centre));

  /* ---------- views ---------- */
  function setView(name, title, sub) {
    S.view = name;
    $$(".bar__nav a").forEach((a) => (a.dataset.nav === name ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
    $("#view-title").textContent = title;
    $("#view-sub").innerHTML = sub || "";
    $("#below").innerHTML = "";
    document.title = `${title} · Programme Pulse · ${ORG.name}`;
  }
  const margin = (html) => { $("#margin").innerHTML = html; };

  /* HOME */
  async function home() {
    const latest = S.reviews[0];
    const d = latest ? await loadReview(latest.id) : null;
    S.current = d;
    setView("home", `${ORG.programme} in ${ORG.place}`,
      d ? `${ORG.centres.length} centres. Latest review: ${esc(d.programme.period)}, prepared ${dateText(d.generated)}.` : `${ORG.centres.length} centres. No reviews yet.`);
    if (d) {
      const A = agendaOf(d);
      drawCentres((c) => {
        const rows = c2(d, c.name);
        const total = rows.reduce((a, x) => a + (x.r.enrolled || 0), 0);
        const last = rows[rows.length - 1];
        const pins = A.disc.filter((x) => x.where.includes(c.name)).map((x) => `<a class="pin" href="#/review/${esc(latest.id)}?i=${x.i}" aria-label="To discuss: item ${x.n}">${x.n}</a>`)
          .join("") + watchPin(A.watch.filter((x) => x.where.includes(c.name)), `#/review/${esc(latest.id)}?s=watch`);
        const lastTxt = last ? passText(last) : "";
        const stat = rows.length ? `<b>${nf.format(total)}</b> learners · ${lastTxt}` : "No records yet";
        return { cls: rows.length ? "" : "dim", label: `${total} learners`, html: `<span class="stat">${stat}</span>${pins ? `<span class="pins">${pins}</span>` : ""}`,
          listText: stat, side: pins };
      });
    } else drawCentres(() => ({ cls: "dim" }));

    const overstated = d ? (d.funder || []).filter((f) => f.verdict === "overstated").length : 0;
    margin(`
      <div class="m-sec">
        <h2 class="m-h">Reviews</h2>
        <p class="m-p">Put in the records the centres sent. The tool reads them, asks you what it can’t settle, and prepares the agenda for the review meeting.</p>
        <a class="btn" href="#/new">Start a new review</a>
      </div>
      <div class="m-sec">
        ${S.reviews.length ? `<div>${S.reviews.map((r) => `
          <a class="rev" href="#/review/${esc(r.id)}"><b>${esc(r.period || "Review")}${r.id === "recorded" ? `<span class="badge">Recorded run</span>` : ""}</b>
          <span>Prepared ${dateText(r.generated)} · ${r.discuss} to discuss · ${r.watch} on the watch list · ${r.numbers ? (r.numbers.verified === r.numbers.total ? "every number checked" : `${r.numbers.total - r.numbers.verified} numbers couldn’t be checked`) : ""}</span></a>`).join("")}</div>`
          : `<p class="note">No reviews yet. When you start one, it will be kept here.</p>`}
      </div>
      ${d && overstated ? `<p class="note note--red"><b>Funder report:</b> ${overstated} of ${d.funder.length} claims say more than the records support. Reword before the next report. <a href="#/review/${esc(latest.id)}?s=funder">See the wording</a></p>` : ""}
    `);
  }

  /* NEW REVIEW: files land on the centres they cover */
  const KIND = { enrol: "enrolment list", attend: "attendance", checks: "skill checks", chat: "WhatsApp chat", report: "report (whole programme)", unknown: "not sure yet" };
  function splitRow(line, sep = ",") {
    const out = []; let cur = "", q = false;
    for (const ch of line) { if (ch === '"') q = !q; else if (ch === sep && !q) { out.push(cur.trim()); cur = ""; } else cur += ch; }
    out.push(cur.trim()); return out;
  }
  async function readFile(file) {
    const name = file.name;
    const f = { file, name, kind: "unknown", centres: [], rows: null, note: "" };
    if (!/\.(csv|tsv|txt|md)$/i.test(name)) { f.bad = true; f.note = "Not a CSV, TXT or MD file. Save Excel sheets as CSV."; return f; }
    const text = await file.text();
    const lines = text.split(/\r?\n/).filter((l) => l.trim());
    const n = lower(name);
    if (/\.(csv|tsv)$/i.test(name)) {
      const sep = /\.tsv$/i.test(name) ? "\t" : ",";
      const head = splitRow(lines[0] || "", sep), H = head.map(lower).join("|");
      f.rows = Math.max(lines.length - 1, 0);
      if (/skill|check|assess/.test(n) || /video call|upi|scam|task|t1/.test(H)) f.kind = "checks";
      else if (/enrol/.test(n) || /enrolled on|gender|age/.test(H)) f.kind = "enrol";
      else if (/attend|register|headcount/.test(n) || /\|s1\||present/.test(`|${H}|`)) f.kind = "attend";
      const ci = head.findIndex((h) => /centre|center|location/i.test(h));
      if (ci >= 0) {
        const seen = new Set();
        lines.slice(1).forEach((l) => { const c = centreFor(splitRow(l, sep)[ci]); if (c) seen.add(c.name); });
        f.centres = [...seen];
      }
    } else if (/\d{1,2}\/\d{1,2}\/\d{2,4},? \d{1,2}:\d{2}/.test(lines.slice(0, 5).join("\n")) || /whatsapp|chat/.test(n)) {
      f.kind = "chat"; f.rows = lines.length; f.centres = centresIn(text).map((c) => c.name);
    } else if (/\.md$/i.test(name) || /report/.test(n)) { f.kind = "report"; f.rows = lines.length; }
    else f.rows = lines.length;
    if (f.kind !== "report" && f.kind !== "unknown" && !f.centres.length) f.note = "No centre names found in it.";
    return f;
  }
  async function addFiles(list) {
    const incoming = [...list];
    const read = await Promise.all(incoming.map(readFile));
    read.forEach((f) => { S.files = S.files.filter((x) => x.name !== f.name); S.files.push(f); });
    if (S.view === "new") renderNew();
  }
  async function loadSample() {
    const files = (BUNDLED?.data_health?.files || []).map((f) => f.file);
    const got = await Promise.all(files.map(async (name) => {
      const r = await fetch(`sample/${encodeURIComponent(name)}`); if (!r.ok) return null;
      return new File([await r.blob()], name);
    }));
    await addFiles(got.filter(Boolean));
  }
  const coverage = () => {
    const cov = {};
    ORG.centres.forEach((c) => (cov[c.name] = {}));
    S.files.forEach((f) => f.centres.forEach((n) => { if (cov[n] && f.kind in { enrol: 1, attend: 1, checks: 1, chat: 1 }) cov[n][f.kind] = true; }));
    return cov;
  };
  function newReview() {
    setView("new", "New review", "Drop the files the centres sent. Each one lands on the centres it covers, so you can see what’s missing before you start.");
    renderNew();
  }
  function renderNew() {
    const cov = coverage();
    drawCentres((c) => {
      const got = cov[c.name], k = Object.keys(got).length;
      const marks = ORG.expected.map((e) => `<span class="${got[e.key] ? "on" : ""}" title="${esc(e.label)}${got[e.key] ? "" : ": not in yet"}">${e.short}</span>`).join("");
      const miss = ORG.expected.filter((e) => !got[e.key]).map((e) => e.label);
      const stat = !S.files.length ? "" : miss.length ? `<span class="${k ? "warn" : ""}">Missing: ${esc(miss.join(", "))}</span>` : "All four records in";
      return { cls: k ? "" : "dim", label: stat.replace(/<[^>]+>/g, "") || "no files yet",
        html: `<span class="cov" aria-hidden="true">${marks}</span>${stat ? `<span class="stat">${stat}</span>` : ""}`,
        listText: stat || "No files yet", side: `<span class="cov" aria-hidden="true">${marks}</span>` };
    });
    const missing = ORG.centres.map((c) => ({ c, miss: ORG.expected.filter((e) => !cov[c.name][e.key]) })).filter((x) => x.miss.length);
    const report = S.files.some((f) => f.kind === "report");
    const ready = S.files.some((f) => !f.bad);
    margin(`
      <div class="m-sec">
        <h2 class="m-h">This review’s files</h2>
        <div class="tray" id="tray">
          <b>Drop files here</b>
          <span>or <label>choose files<input type="file" id="pick" multiple accept=".csv,.tsv,.txt,.md"></label></span>
          <small>Registers, skill-check sheets, the WhatsApp export, the last funder report. CSV, TXT or MD.</small>
        </div>
        ${S.files.length ? `<div class="files">${S.files.map((f) => `
          <div class="file${f.bad ? " bad" : ""}"><b>${esc(f.name)}</b>
            <span>${f.bad ? esc(f.note) : `Looks like ${esc(KIND[f.kind])}${f.rows != null ? ` · ${nf.format(f.rows)} ${f.kind === "chat" || f.kind === "report" ? "lines" : "rows"}` : ""}${f.centres.length ? ` · ${esc(f.centres.join(", "))}` : ""}${f.note ? ` · ${esc(f.note)}` : ""}`}</span>
            <button type="button" class="x" data-remove="${esc(f.name)}" aria-label="Remove ${esc(f.name)}">Remove</button></div>`).join("")}</div>`
          : `<button type="button" class="linkish" id="sample">Use last quarter’s records (August–October)</button>`}
      </div>
      ${S.files.length ? `<div class="m-sec">
        ${missing.length ? `<p class="missing"><b>Not in yet:</b> ${missing.map((x) => `${esc(x.c.name)} (${esc(x.miss.map((m) => m.label.toLowerCase()).join(", "))})`).join("; ")}. You can start anyway; the review will show these as gaps, never as zeros.</p>` : `<p class="missing">Every centre has all four records.</p>`}
        <p class="missing">${report ? "Funder report: in. Its claims will be checked." : "No funder report yet. Add it to have its claims checked."}</p>
      </div>` : ""}
      <div class="m-sec">
        ${S.live ? `
          <button type="button" class="btn" id="start" ${ready ? "" : "disabled"}>Start the review</button>
          <p class="m-k">It usually takes a few minutes. The files stay on this computer, but parts of them are sent to Google’s Gemini service to be read. Unless Kadam has a paid Gemini plan, remove learners’ names first.</p>
          <p class="note note--red" id="start-err" hidden></p>`
        : `
          <p class="note">The check above happens in your browser; nothing has been sent anywhere. <b>This copy can’t prepare a review.</b> Ask whoever looks after Programme Pulse to start it on the office computer.${tx(` It needs <code>python pipeline/serve.py</code> running there, with a Gemini key in <code>.env</code>.`)}</p>
          <a class="btn btn--quiet" href="#/run/recorded">Watch the last review being prepared</a>`}
      </div>`);
    const tray = $("#tray"), pick = $("#pick");
    pick.addEventListener("change", (e) => addFiles(e.target.files));
    ["dragenter", "dragover"].forEach((t) => tray.addEventListener(t, (e) => { e.preventDefault(); tray.classList.add("over"); }));
    ["dragleave", "drop"].forEach((t) => tray.addEventListener(t, (e) => { e.preventDefault(); tray.classList.remove("over"); }));
    tray.addEventListener("drop", (e) => addFiles(e.dataTransfer.files));
    $("#sample")?.addEventListener("click", loadSample);
    $$("[data-remove]").forEach((b) => b.addEventListener("click", () => { S.files = S.files.filter((f) => f.name !== b.dataset.remove); renderNew(); }));
    $("#start")?.addEventListener("click", startLive);
  }
  // a file dropped anywhere else on the page shouldn't open in the browser
  ["dragover", "drop"].forEach((t) => window.addEventListener(t, (e) => { if (!e.target.closest?.("#tray")) e.preventDefault(); }));

  async function startLive() {
    const btn = $("#start"), err = $("#start-err");
    btn.disabled = true; btn.textContent = "Sending files…"; err.hidden = true;
    try {
      let r = await fetch("/api/runs", { method: "POST" });
      let j = await r.json();
      if (!r.ok) throw new Error(j.error || "Could not start.");
      const id = j.id;
      for (const f of S.files.filter((x) => !x.bad)) {
        r = await fetch(`/api/runs/${id}/files`, { method: "POST", headers: { "X-File-Name": encodeURIComponent(f.name) }, body: f.file });
        if (!r.ok) throw new Error((await r.json()).error || `Could not send ${f.name}.`);
      }
      r = await fetch(`/api/runs/${id}/start`, { method: "POST" });
      if (!r.ok) throw new Error((await r.json()).error || "Could not start.");
      location.hash = `#/run/${id}`;
    } catch (e) {
      err.textContent = `${e.message} Your files are still here.`; err.hidden = false;
      btn.disabled = false; btn.textContent = "Start the review";
    }
  }

  /* RUN: live stream or recorded playback, drawn by the same handler */
  const STEPS = [
    { id: "read", name: "Reading the files", who: "Working out what each file holds" },
    { id: "ask", name: "Checking with you", who: "A few things only you can answer" },
    { id: "clean", name: "Cleaning", who: "Joining the records, spotting people enrolled twice" },
    { id: "analyse", name: "Analysing", who: "Comparing centres, batches and attendance" },
    { id: "write", name: "Writing", who: "Putting the findings into words" },
    { id: "check", name: "Checking", who: "Making sure every number matches the records" },
  ];
  const GEM = { read_map: "reading the files", chat_events: "reading the WhatsApp group", explore_round1: "suggesting questions to ask the data", explore_round2: "suggesting follow-up questions", funder_claims: "checking the funder report", write_findings: "writing the findings" };
  function stopRun() { if (S.run) { S.run.stopped = true; S.run.es?.close(); clearInterval(S.run.timer); } S.run = null; }

  function runView(id) {
    stopRun();
    const recorded = id === "recorded" || !S.live;
    const R = S.run = { id, recorded, t0: null, step: null, stepT: {}, retry: null, stopped: false, fast: false, release: null };
    setView("run", "Preparing the review",
      recorded ? `A recording of the review prepared on ${dateText(BUNDLED.generated)}, shown faster. This copy can’t prepare new reviews.`
               : "You can leave this page open. It usually takes a few minutes.");
    drawCentres(() => ({ cls: "dim", html: `<span class="stat">waiting</span>`, listText: "waiting" }));
    margin(`
      ${recorded ? `<p class="recorded"><b>Recorded run.</b> Everything shown is from the real run; only the waiting is shortened.</p>` : ""}
      <ol class="steps" id="steps">${STEPS.map((s) => `<li class="step" data-step="${s.id}"><i></i><b>${esc(s.name)}</b><time></time><small>${esc(s.who)}</small></li>`).join("")}</ol>
      <div class="log" id="log"></div>
      <div class="m-sec" id="run-actions">${recorded ? `<button type="button" class="linkish" id="skip">Skip to the end</button>` : `<button type="button" class="btn btn--quiet" id="cancel">Stop this review</button>`}</div>`);
    $("#skip")?.addEventListener("click", () => { R.fast = true; R.release?.(); });
    $("#cancel")?.addEventListener("click", async () => { $("#cancel").disabled = true; await fetch(`/api/runs/${id}/cancel`, { method: "POST" }); });
    R.timer = setInterval(() => tickTimes(R), 1000);
    if (recorded) playRecorded(R);
    else {
      R.es = new EventSource(`/api/runs/${encodeURIComponent(id)}/events`);
      R.es.onmessage = (m) => onEvent(R, JSON.parse(m.data));
      R.es.onerror = () => { if (!R.done) log(R, "warn", "Lost touch with Programme Pulse on this computer. Check it’s still running, then reload this page.", tx("The event stream from <code>serve.py</code> closed.")); R.es.close(); };
    }
  }
  function tickTimes(R) {
    if (R.recorded || !R.step || !R.stepT[R.step]) return;
    const s = Math.round(Date.now() / 1000 - R.stepT[R.step]);
    const el = $(`.step[data-step="${R.step}"] time`);
    if (el) el.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  }
  function log(R, cls, html, small) {
    const box = $("#log"); if (!box || R.stopped) return null;
    const p = document.createElement("p");
    p.className = `${cls || ""} in`;
    p.innerHTML = `<span>${html}${small ? `<small>${small}</small>` : ""}</span>`;
    box.append(p);
    const m = $("#margin");
    if (!R.fast && getComputedStyle(m).contain.includes("size")) m.scrollTo({ top: m.scrollHeight, behavior: reduce ? "auto" : "smooth" });
    return p;
  }
  function setStep(R, id, state, t) {
    const el = $(`.step[data-step="${id}"]`); if (!el) return;
    el.querySelector(".prog")?.remove();
    if (state === "start") {
      R.step = id; R.stepT[id] = t || Date.now() / 1000;
      $$(".step").forEach((x) => x.classList.remove("now"));
      el.classList.add("now");
      if (id !== "ask") el.insertAdjacentHTML("beforeend", `<span class="prog" aria-hidden="true"><span></span></span>`);
      const h = document.createElement("h3");
      h.className = "log__h"; h.textContent = STEPS.find((x) => x.id === id)?.name || id;
      $("#log").append(h);
    } else {
      el.classList.remove("now", "wait"); el.classList.add("done");
      if (!R.recorded && R.stepT[id]) { const s = Math.round((t || Date.now() / 1000) - R.stepT[id]); el.querySelector("time").textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; }
    }
  }
  function onEvent(R, ev) {
    if (R.stopped) return;
    switch (ev.type) {
      case "step": setStep(R, ev.step, ev.state, ev.t); break;
      case "file": {
        const cs = centresIn(ev.description || "");
        log(R, "ok", esc(ev.file), `${esc(ev.description || ev.kind)}${ev.rows != null ? ` · ${nf.format(ev.rows)} rows` : ""}`);
        cs.forEach((c) => { const el = ctrEl(c.name); if (!el) return; el.classList.remove("dim", "reading"); void el.offsetWidth; el.classList.add("reading");
          const st = el.querySelector(".stat"); if (st) st.textContent = "records found"; });
        break;
      }
      case "centres_named": {
        const n = (ev.centres || []).filter((c) => (c.aliases || []).length > 1).length;
        if (n) log(R, "ok", `${ev.centres.length} centres, ${n} of them spelled more than one way`, ev.centres.map((c) => `${esc(c.name)}: ${(c.aliases || []).map(esc).join(", ")}`).join(" · "));
        break;
      }
      case "questions": askQuestions(R, ev.questions || []); break;
      case "answered": $$(".q").forEach((q) => { q.querySelectorAll("button,input").forEach((x) => (x.disabled = true)); }); $(".step[data-step=ask]")?.classList.remove("wait"); break;
      case "log": log(R, "", esc(ev.text)); break;
      case "cleaned":
        log(R, "ok", `${ev.merges} people who enrolled twice linked`, ev.example_merge ? `e.g. “${esc(ev.example_merge.name)}” is “${esc(ev.example_merge.same_as_name)}”: ${esc(ev.example_merge.why)}` : "");
        log(R, "ok", `${ev.name_matches} paper results matched to learners by name`);
        log(R, "ok", `${ev.events} things noted from the WhatsApp group`);
        (ev.issues || []).forEach((i) => log(R, "warn", esc(i.detail), "Left for you to sort out; the tool doesn’t guess."));
        break;
      case "centres":
        (ev.rows || []).forEach((r) => {
          const c = centreFor(r.centre); const el = c && ctrEl(c.name); if (!el) return;
          el.classList.remove("dim");
          const st = el.querySelector(".stat");
          if (st) st.innerHTML = `<b>${nf.format(r.learners || 0)}</b> learners · <b>${nf.format(r.checks || 0)}</b> skill checks`;
          const li = $$("#ctr-list li").find((x) => x.querySelector("b")?.textContent === c.name);
          if (li) li.querySelector(".stat").innerHTML = `${nf.format(r.learners || 0)} learners · ${nf.format(r.checks || 0)} skill checks`;
        });
        break;
      case "queries": {
        const qs = ev.queries || []; if (!qs.length) break;
        const fixed = qs.filter((q) => /^code/i.test(q.by)).length;
        log(R, "ok", fixed === qs.length ? `Asked the records the ${qs.length} standard questions` : `Asked ${qs.length - fixed} more questions about this review’s records`,
          `<details><summary>Show them</summary>${qs.map((q) => `${tx(`${esc(q.id)} · `)}${esc(q.title)}`).join("<br>")}</details>`);
        break;
      }
      case "gemini_start": R.gem = log(R, "tech-only", `Gemini is ${esc(GEM[ev.name] || ev.name)}…`); break;
      case "gemini":
        R.retry = null;
        if (R.gem && !ev.cached) { R.gem.className = "ok tech-only"; R.gem.querySelector("span").innerHTML = `Gemini finished ${esc(GEM[ev.name] || ev.name)}<small>${esc(ev.model)} · ${ev.seconds}s</small>`; }
        R.gem = null; break;
      case "retry":
        if (R.retry) { R.retry.n++; R.retry.el.querySelector(".tech-only").innerHTML = `${esc(ev.model)} ${esc(ev.reason)}; ${R.retry.n} tries, ${ev.wait} s apart.`; }
        else R.retry = { n: 1, el: log(R, "warn", "This is taking longer than usual. The reading service is busy, so the tool is waiting and trying again.", tx(`${esc(ev.model)} ${esc(ev.reason)}; 1 try, ${ev.wait} s apart.`)) };
        break;
      case "model_switch": log(R, "warn tech-only", `${esc(ev.model)} kept failing, so the next model is taking over.`); break;
      case "check": { const c = plainCheck(ev); log(R, ev.ok ? "ok" : "bad", esc(c.name), c.detail); break; }
      case "numbers": log(R, ev.verified === ev.total ? "ok" : "bad", ev.verified === ev.total ? "Every number in the findings matches the records" : `${ev.total - ev.verified} numbers couldn’t be matched to the records; they are marked`, tx(`${ev.verified} of ${ev.total} placeholders resolved and verified`)); break;
      case "cancelled": R.done = true; log(R, "warn", "Stopped. Your files are kept on this computer."); finishActions(R, null); break;
      case "error": R.done = true; log(R, "bad", "The review couldn’t be finished.", esc(ev.message)); finishActions(R, null); break;
      case "done": R.done = true; S.reviews = []; finish(R, ev.review); break;
    }
  }
  function finishActions(R, review) {
    $("#run-actions").innerHTML = review
      ? `<a class="btn" href="#/review/${esc(review)}">Open the review</a>`
      : `<a class="btn btn--quiet" href="#/new">Back to the files</a>`;
  }
  async function finish(R, review) {
    clearInterval(R.timer);
    $$(".step").forEach((x) => x.classList.remove("now"));
    if (S.live) await refreshReviews();
    finishActions(R, review);
    $("#run-actions .btn")?.focus({ preventScroll: true });
  }
  function askQuestions(R, qs) {
    const el = $(`.step[data-step="ask"]`); el?.classList.add("wait");
    if (!qs.length) { log(R, "ok", "Nothing to ask this time."); return; }
    const box = document.createElement("div");
    box.className = "m-sec"; box.id = "qs";
    box.innerHTML = `<p class="m-p">${R.recorded ? "The tool wasn’t sure about these. In the recording, each best guess was accepted; answer them to see how it works." : "The tool isn’t sure about these. Each comes with its best guess. Say “Not quite” to type what’s right."}</p>` +
      qs.map((q, i) => `<div class="q" data-qid="${esc(q.id)}">
        <p>${esc(q.question)}</p><p class="guess">${esc(q.best_guess)}</p>
        <div class="ans" role="group" aria-label="Answer ${i + 1}"><button type="button" data-a="yes" aria-pressed="false">Yes, right</button><button type="button" data-a="no" aria-pressed="false">Not quite</button></div>
        <label hidden>What’s right?<input type="text" autocomplete="off"></label></div>`).join("") +
      `<button type="button" class="btn" id="send-answers">Continue</button>`;
    $("#log").after(box);
    box.addEventListener("click", (e) => {
      const b = e.target.closest("[data-a]"); if (!b) return;
      const q = b.closest(".q");
      q.querySelectorAll("[data-a]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      const lab = q.querySelector("label"); lab.hidden = b.dataset.a !== "no";
      if (!lab.hidden) lab.querySelector("input").focus();
    });
    $("#send-answers").addEventListener("click", async () => {
      const answers = $$(".q", box).map((q) => {
        const no = q.querySelector('[data-a="no"]').getAttribute("aria-pressed") === "true";
        return { id: q.dataset.qid, answer: no ? "no" : "yes", correction: no ? q.querySelector("input").value.trim() : "" };
      });
      $("#send-answers").disabled = true;
      if (R.recorded) {
        box.remove();
        const nos = answers.filter((a) => a.answer === "no").length;
        if (nos) log(R, "warn", `You said “Not quite” ${nos > 1 ? `${nos} times` : "once"}.`, "When a review is prepared for real, the tool re-reads the files with your correction. This recording keeps the answers given when it was made.");
        R.release?.(); return;
      }
      await fetch(`/api/runs/${R.id}/answers`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(answers) });
      const fixes = answers.filter((a) => a.answer === "no" && a.correction).length;
      box.remove();
      log(R, "ok", `Answers saved${fixes ? `; the files will be re-read with your ${fixes} correction${fixes > 1 ? "s" : ""}` : ""}.`);
    });
  }
  function recordedEvents(D) {
    const H = D.data_health, ev = [];
    const step = (s, state) => ev.push({ type: "step", step: s, state });
    step("read", "start");
    ev.push({ type: "gemini_start", name: "read_map" });
    H.files.forEach((f) => ev.push({ type: "file", ...f, wait: 380 }));
    ev.push({ type: "centres_named", centres: H.centres });
    step("read", "done"); step("ask", "start");
    ev.push({ type: "questions", questions: H.questions, pause: true });
    ev.push({ type: "log", text: /demo run/i.test(H.questions[0]?.by || "") ? "In the recording, every best guess was accepted." : "Answers recorded." });
    step("ask", "done"); step("clean", "start");
    ev.push({ type: "cleaned", merges: H.merges.length, name_matches: H.name_matches, issues: H.issues, events: (D.events || []).length, example_merge: H.merges.find((m) => !/^[A-Z]\.\s/.test(m.name)) || H.merges[0], wait: 700 });
    const rows = {};
    (D.queries.C2?.rows || []).forEach((r) => { const x = rows[r.centre] ||= { centre: r.centre, learners: 0, checks: 0 }; x.learners += r.enrolled || 0; x.checks += r.checked || 0; });
    ev.push({ type: "centres", rows: Object.values(rows), wait: 700 });
    step("clean", "done"); step("analyse", "start");
    const Q = Object.values(D.queries).map((q) => ({ id: q.id, title: q.title, by: q.by }));
    ev.push({ type: "queries", queries: Q.filter((q) => /^code/i.test(q.by)), wait: 600 });
    ev.push({ type: "queries", queries: Q.filter((q) => !/^code/i.test(q.by)), wait: 900 });
    step("analyse", "done"); step("write", "start");
    const wf = (D.llm_calls || []).filter((c) => c.name === "write_findings");
    if (wf.length > 1) {
      ev.push({ type: "retry", model: wf[0].model, reason: "was busy or over the free-tier limit", wait: 5 });
      ev.push({ type: "model_switch", model: wf[0].model, wait: 600 });
    }
    ev.push({ type: "log", text: `${D.cards.length} findings written.`, wait: 600 });
    step("write", "done"); step("check", "start");
    H.sanity.forEach((s) => ev.push({ type: "check", ...s, wait: 420 }));
    ev.push({ type: "numbers", ...D.numbers });
    step("check", "done");
    ev.push({ type: "done", review: "recorded" });
    return ev;
  }
  async function playRecorded(R) {
    for (const ev of recordedEvents(BUNDLED)) {
      if (R.stopped) return;
      onEvent(R, ev);
      if (ev.pause && !R.fast) await new Promise((res) => (R.release = res));
      else if (!R.fast) await sleep(ev.wait ?? (ev.type === "step" ? 450 : 250));
    }
  }

  /* REVIEW */
  async function reviewView(id, params) {
    const d = await loadReview(id);
    if (!d) { setView("home", "Review not found", "It may have been made on another computer."); margin(`<a class="btn" href="#/">Back to reviews</a>`); drawCentres(() => ({ cls: "dim" })); return; }
    S.current = d;
    const A = agendaOf(d);
    setView("review", `Review · ${d.programme.period}`, seg(d.summary));
    drawCentres((c) => {
      const rows = c2(d, c.name);
      const few = rows.filter((x) => x.r.checked && x.r.checked < MIN());
      const batches = rows.length && few.length === rows.length
        ? `every batch too small to tell (${rows.map((x) => numBtn({ v: x.r.checked, ok: true, ref: `C2.${x.i}.checked` }, " checked")).join(", ")} checked)`
        : rows.map((x) => passText(x, false)).join(" · ");
      const mine = A.disc.filter((x) => x.where.includes(c.name)), watch = A.watch.filter((x) => x.where.includes(c.name));
      const pins = mine.map((x) => `<a class="pin" href="#item-${x.i}" data-jump="item-${x.i}" aria-label="Item ${x.n} to discuss">${x.n}</a>`).join("")
        + watchPin(watch, "#watch", watch.length === 1 ? `watch-${watch[0].i}` : "watch");
      const stat = rows.length ? `Passed, batches 1 · 2 · 3<br>${batches}` : "No records";
      return { cls: mine.length ? "flag" : "", label: `${mine.length} to discuss`, html: `<span class="stat">${stat}</span>${pins ? `<span class="pins">${pins}</span>` : ""}`, listText: stat, side: pins };
    });
    const failed = d.data_health.sanity.filter((s) => !s.ok);
    margin(`
      <div class="m-sec">
        <h2 class="m-h">To discuss, in order</h2>
        <p class="m-k">Ranked by how much each deserves the meeting’s time. Numbered pins on the map show where a finding is about one centre.</p>
        <div>${A.disc.map((x) => `<a class="find" href="#item-${x.i}" data-jump="item-${x.i}"><span class="n">${x.n}</span><b>${esc(plain(x.c.title))}</b><span>${x.where.length ? esc(x.where.join(", ")) : "Whole programme"}</span></a>`).join("")}</div>
      </div>
      <div class="m-sec">
        <a class="linkish" href="#watch" data-jump="watch">${A.watch.length} on the watch list: too few people, or records missing</a>
        <a class="linkish" href="#funder" data-jump="funder">The funder report, checked</a>
        <a class="linkish" href="#annex" data-jump="annex">How the records were read and checked</a>
      </div>
      <p class="note ${failed.length ? "note--red" : ""}">${d.numbers.verified === d.numbers.total ? "<b>Every number here was checked against the records.</b>" : `<b>${d.numbers.total - d.numbers.verified} numbers couldn’t be matched</b> to the records and are marked.`}${failed.length ? ` ${failed.length} check${failed.length > 1 ? "s" : ""} found a problem: see “How the records were read”.` : ""}${tx(` ${d.numbers.verified} of ${d.numbers.total} placeholders verified.`)}</p>`);
    $("#below").innerHTML = reviewBelow(d, A, id);
    $("#foot-run").innerHTML = `${id === "recorded" ? "Recorded review" : "Review"} prepared ${dateText(d.generated)}.${tx(` Model: ${esc(d.model)}. ${d.numbers.verified} of ${d.numbers.total} placeholders verified. Run id: ${esc(id)}.`)}`;
    const target = params.get("i") ? `item-${params.get("i")}` : params.get("w") ? `watch-${params.get("w")}` : params.get("s");
    if (target) requestAnimationFrame(() => document.getElementById(target)?.scrollIntoView({ block: "start" }));
  }
  const figure = (c) => {
    const f = c.figure; if (!f || !(f.bars || []).length) return "";
    return `<figure class="fig"><figcaption>${esc(f.caption)}</figcaption>${f.bars.map((b) => {
      const pct = b.pct && typeof b.pct.v === "number" ? Math.max(0, Math.min(100, b.pct.v)) : 0;
      return `<div class="barrow${b.focus ? " focus" : ""}"><span>${esc(b.label)}</span><span class="track" aria-hidden="true"><span class="fill" style="--w:${pct}%"></span></span>
        <span class="pct">${numBtn(b.pct, " percent")}<small>%</small></span><span class="n">${b.part ? `${numBtn(b.part)} of ${numBtn(b.whole)}` : ""}</span></div>`;
    }).join("")}</figure>`;
  };
  const links = (c, i) => `<div class="links">
    ${(c.evidence_queries || []).length ? `<button type="button" class="linkish" data-evidence="${i}">See the numbers</button>` : ""}
    ${(c.evidence_lines || []).length ? `<button type="button" class="linkish" data-lines="${i}">What facilitators said (${c.evidence_lines.length})</button>` : ""}
    ${tx(`<span class="by">${c.by === "code" ? "Found by code" : "Worded by Gemini · numbers filled in by code"}</span>`)}</div>`;
  function reviewBelow(d, A, id) {
    const H = d.data_health;
    const verdict = { supported: "Supported", overstated: "Overstated", cannot_check: "Can’t check" };
    return `
    <section class="sec" id="agenda" aria-labelledby="h-agenda"><div class="wrap">
      <div class="sec__head"><h2 id="h-agenda">To discuss</h2><p>Each one is a pattern, not a proven cause. It comes with possible reasons and one thing to try.</p></div>
      <ol>${A.disc.map((x) => `<li class="item" id="item-${x.i}"><span class="item__n" aria-hidden="true">${x.n}</span><div>
        <h3><span class="sr-only">Item ${x.n}: </span>${seg(x.c.title)}</h3>
        <div class="item__where">${x.where.length ? x.where.map((w) => `<span class="chip chip--red">${esc(w)}</span>`).join("") : `<span class="chip">Whole programme</span>`}</div>
        <p class="item__body">${seg(x.c.body)}</p>${figure(x.c)}
        <div class="cols">${(x.c.explanations || []).length ? `<div><h4>Could be because</h4><ul>${x.c.explanations.map((e) => `<li>${seg(e)}</li>`).join("")}</ul></div>` : ""}
          ${plain(x.c.next_step) ? `<div><h4>One thing to try</h4><p>${seg(x.c.next_step)}</p></div>` : ""}</div>
        ${links(x.c, x.i)}</div></li>`).join("")}</ol>
    </div></section>
    <section class="sec" id="watch" aria-labelledby="h-watch"><div class="wrap">
      <div class="sec__head"><h2 id="h-watch">Watch list</h2><p>Things we can’t tell yet. Don’t report these as results.</p></div>
      <div class="watch">${A.watch.map((x) => {
        const kinds = (x.c.stamps || []).map((s) => s.kind);
        const why = kinds.includes("too_few") ? "Too few people to tell" : kinds.includes("missing") ? "Records missing" : "Can’t tell yet";
        return `<div class="wrow" id="watch-${x.i}"><div><span class="why">${why}</span><h3>${seg(x.c.title)}</h3></div>
        <div><p>${seg(x.c.body)}</p>${plain(x.c.next_step) ? `<p style="margin-top:8px"><b>Next:</b> ${seg(x.c.next_step)}</p>` : ""}${links(x.c, x.i)}</div></div>`; }).join("")}</div>
    </div></section>
    <section class="sec" id="funder" aria-labelledby="h-funder"><div class="wrap">
      <div class="sec__head"><h2 id="h-funder">The funder report, checked</h2><p>${esc(d.programme.funder_report_period || "")} Each claim beside what the records support, with wording you can stand behind.</p></div>
      <div class="ftab" role="table" aria-label="Funder report claims checked against the records">
        <div class="frow frow--head" role="row"><div role="columnheader">The report said</div><div role="columnheader">What the records show</div><div role="columnheader">Use instead</div></div>
        ${(d.funder || []).map((f) => `<div class="frow" role="row">
          <div role="cell"><span class="cell-label">The report said</span><p>${f.verdict === "overstated" ? `<s>“${esc(f.claim)}”</s>` : `“${esc(f.claim)}”`}</p><span class="verdict verdict--${esc(f.verdict)}">${esc(verdict[f.verdict] || f.verdict)}</span></div>
          <div role="cell"><span class="cell-label">What the records show</span><p>${seg(f.finding)}</p></div>
          <div role="cell" class="use"><span class="cell-label">Use instead</span><p>${seg(f.suggested_wording)}</p><button type="button" class="btn btn--quiet" data-copy="${esc(plain(f.suggested_wording))}">Copy wording</button></div>
        </div>`).join("") || `<p>No funder report in this review.</p>`}
      </div>
    </div></section>
    <section class="sec" id="annex" aria-labelledby="h-annex"><div class="wrap">
      <div class="sec__head"><h2 id="h-annex">How the records were read and checked</h2><p>What came in, what was fixed, and the checks run before anything was shown to you.</p></div>
      <div class="annex">
        <div class="wide"><h3>Files</h3><div class="table-wrap"><table><thead><tr><th>File</th><th>What it was understood to be</th><th class="n">Rows</th></tr></thead><tbody>
          ${H.files.map((f) => `<tr><td>${esc(f.file)}</td><td>${esc(f.description || f.kind)}</td><td class="n">${f.rows != null ? nf.format(f.rows) : ""}</td></tr>`).join("")}</tbody></table></div></div>
        <div><h3>Checks</h3><ul class="checks">${H.sanity.map((s) => { const c = plainCheck(s); return `<li><span class="t ${s.ok ? "" : "bad"}" aria-label="${s.ok ? "Passed" : "Failed"}">${s.ok ? "✓" : "✗"}</span><span>${esc(c.name)}<small>${c.detail}</small></span></li>`; }).join("")}</ul></div>
        <div><h3>Questions asked</h3><ul class="checks">${H.questions.map((q) => `<li><span class="t">?</span><span>${esc(q.question)}<small>${q.answer === "yes" ? "Yes" : "No"}${q.correction ? `: ${esc(q.correction)}` : ""} · ${byText(q.by)}</small></span></li>`).join("")}</ul></div>
        <div><h3>People who enrolled twice</h3><p class="m-p">${H.merges.length} linked by centre, phone and a similar name, so they aren’t counted as new.</p>
          <details><summary>Show all ${H.merges.length}</summary><div class="table-wrap"><table><thead><tr><th>Second entry</th><th>Same person as</th><th>Centre</th></tr></thead><tbody>
          ${H.merges.map((m) => `<tr><td>${esc(m.name)}</td><td>${esc(m.same_as_name)}</td><td>${esc(m.centre)}</td></tr>`).join("")}</tbody></table></div></details></div>
        ${H.issues.length ? `<div><h3>Left for you to sort out</h3><ul class="checks">${H.issues.map((i) => `<li><span class="t bad">!</span><span>${esc(i.detail)}</span></li>`).join("")}</ul></div>` : ""}
        <div class="tech-only"><h3>Gemini</h3><p class="m-p">${(d.llm_calls || []).length} requests (${esc(d.model)}); ${(d.llm_calls || []).filter((c) => c.cached).length} reused from the cache.</p>
          <table><thead><tr><th>Step</th><th>Model</th><th class="n">Seconds</th><th>Cached</th></tr></thead><tbody>${(d.llm_calls || []).map((c) => `<tr><td>${esc(c.name)}</td><td>${esc(c.model)}</td><td class="n">${c.seconds}</td><td>${c.cached ? "yes" : "no"}</td></tr>`).join("")}</tbody></table></div>
      </div>
    </div></section>`;
  }

  /* HELP */
  function help() {
    setView("help", "How Programme Pulse works", `${esc(ORG.name)}’s monthly review tool for ${esc(ORG.programme)}.`);
    drawCentres((c) => ({ html: "", listText: esc(c.where) }));
    margin(`<div class="m-sec"><h2 class="m-h">In short</h2><p class="m-p">Put in the records. Answer a few questions. Read what to discuss and what not to claim.</p><a class="btn" href="#/new">Start a new review</a></div>`);
    $("#below").innerHTML = `<section class="sec"><div class="wrap help">
      <h3>What it does</h3><p>It works out what each file holds and asks you about anything it isn’t sure of. It joins the records, spots people who enrolled twice, and compares centres, batches and attendance. Then it writes up what’s worth discussing.</p>
      <h3>Where AI comes in</h3><p>An AI service, Google’s Gemini, reads the files and puts the findings into words. It never does the sums: every number is counted from your records and checked before you see it. Click any underlined number to see where it comes from.</p>
      <h3>What it won’t do</h3><p>It won’t report a group smaller than ${BUNDLED?.programme?.min_sample || 10} people as a result. It won’t fill in missing records: they show as gaps. It won’t claim a cause: each pattern comes with possible reasons.</p>
      <h3>Keeping records private</h3><p>Files stay on the office computer, but parts of them are sent to Gemini to be read. Unless Kadam has a paid Gemini plan, remove learners’ names first.</p>
      <h3>Technical details</h3><p>For whoever looks after Programme Pulse, or anyone checking how it works: models used, every question put to the records, and the queries behind each number. <button type="button" class="linkish" data-tech-toggle aria-pressed="false">Show technical details</button></p>
      <div class="tech-only"><h3>Running it on the office computer</h3><p>In the project folder run <code>python pipeline/serve.py</code> and open <code>http://127.0.0.1:8792</code>. Uploaded files are saved under <code>runs/</code>. The Gemini key goes in <code>.env</code> as <code>GEMINI_API_KEY</code>. Each finding is drafted by Gemini with placeholders like <code>{{C1.2.pass_pct}}</code>; code fills and verifies every one.</p></div>
      <h3>About this copy</h3><p>${S.live ? "This copy is running on this computer and can prepare new reviews." : "This copy is a static page. It shows a recorded run and can check files in your browser, but can’t prepare new reviews."} Kadam Digital Trust and every record here are fictional.</p>
    </div></section>`;
    setTech(tech());
  }

  /* ---------- inspector ---------- */
  const insp = $("#insp");
  const openInsp = (title, html) => { $("#insp-title").textContent = title; $("#insp-body").innerHTML = html; insp.showModal(); };
  const closeInsp = () => { if (!insp.open) return; if (reduce) return insp.close(); insp.classList.add("closing"); setTimeout(() => { insp.classList.remove("closing"); insp.close(); }, 160); };
  const queryBlock = (d, qid, hit) => {
    const q = d.queries[qid]; if (!q) return "";
    const cols = q.columns || Object.keys(q.rows?.[0] || {});
    const [row, col] = hit ? [Number(hit[2]), hit[3]] : [-1, null];
    return `<div class="ev"><h3>${esc(q.title)}</h3><p class="m-k">${/^code/i.test(q.by) ? "A standard question, asked every review" : "A question asked about this review’s records"}${tx(` · ${esc(q.id)} · ${esc(q.by)}`)}</p>
      <div class="table-wrap"><table><thead><tr>${cols.map((c) => `<th>${esc(colName(c))}</th>`).join("")}</tr></thead><tbody>
      ${(q.rows || []).map((r, i) => `<tr>${cols.map((c) => `<td class="${i === row && c === col ? "hit" : ""}">${cellText(r[c])}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
      ${tx(`<details><summary>The query</summary><pre>${esc(q.sql)}</pre></details>`)}</div>`;
  };
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-ref],[data-evidence],[data-lines],[data-copy],[data-close],[data-tech-toggle],[data-jump],[data-centre-dot]");
    if (!t) return;
    const d = S.current || BUNDLED;
    if (t.dataset.close != null) return closeInsp();
    if (t.dataset.techToggle != null) return setTech(!tech());
    if (t.dataset.jump) { const el = document.getElementById(t.dataset.jump); if (el) { e.preventDefault(); el.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" }); } return; }
    if (t.dataset.centreDot) { const el = ctrEl(t.dataset.centreDot); el?.querySelector(".pin, .num")?.focus(); return; }
    if (t.dataset.ref) {
      const d2 = S.view === "home" && S.reviews[0] ? S.cache[S.reviews[0].id] || d : d;
      const hit = t.dataset.ref.match(/^([A-Z]\d+)\.(\d+)\.(\w+)$/); if (!hit) return;
      openInsp(`Where ${t.textContent.trim()} comes from`, `<p>It’s the highlighted figure below, counted from the records.</p>` + queryBlock(d2, hit[1], hit));
    } else if (t.dataset.evidence) {
      const c = d.cards[t.dataset.evidence];
      openInsp("The numbers behind this", c.evidence_queries.map((q) => queryBlock(d, q)).join(""));
    } else if (t.dataset.lines) {
      const c = d.cards[t.dataset.lines];
      openInsp("What facilitators said", `<p>From the facilitators’ WhatsApp group. A message can suggest a reason; it doesn’t prove one.</p>` +
        c.evidence_lines.map((l) => `<div class="msg">${esc(d.chat?.[String(l)] || "")}<small>Line ${l}</small></div>`).join(""));
    } else if (t.dataset.copy) {
      navigator.clipboard?.writeText(t.dataset.copy).then(() => { t.textContent = "Copied"; setTimeout(() => (t.textContent = "Copy wording"), 1600); });
    }
  });
  insp.addEventListener("click", (e) => { if (e.target === insp) closeInsp(); });
  insp.addEventListener("cancel", (e) => { e.preventDefault(); closeInsp(); });

  /* ---------- router ---------- */
  async function refreshReviews() {
    if (S.live) { try { S.reviews = await (await fetch("/api/reviews", { cache: "no-store" })).json(); } catch { S.reviews = []; } }
    else S.reviews = BUNDLED ? [summaryOf(BUNDLED, "recorded")] : [];
  }
  async function route() {
    const [path, query] = location.hash.replace(/^#/, "").split("?");
    const parts = (path || "/").split("/").filter(Boolean);
    const params = new URLSearchParams(query || "");
    if (parts[0] !== "run") stopRun();
    $("#foot-run").textContent = "";
    if (parts[0] === "new") newReview();
    else if (parts[0] === "run" && parts[1]) runView(parts[1]);
    else if (parts[0] === "review" && parts[1]) await reviewView(parts[1], params);
    else if (parts[0] === "help") help();
    else await home();
    if (!params.toString()) window.scrollTo(0, 0);
    $("#view-title").focus({ preventScroll: true });
  }
  async function boot() {
    let on = false; try { on = localStorage.getItem(TECH_KEY) === "1"; } catch {}
    setTech(on);
    try { const r = await fetch("/api/status", { cache: "no-store" }); S.live = r.ok && !!(await r.json()).live; } catch { S.live = false; }
    const m = $("#mode");
    m.hidden = false;
    m.className = `bar__mode${S.live ? " live" : ""}`;
    m.textContent = S.live ? "On this computer" : "Recorded copy";
    await refreshReviews();
    window.addEventListener("hashchange", route);
    route();
  }
  boot();
})();
