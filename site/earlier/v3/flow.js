/* Programme Pulse start page: landing, upload, and a replay of the recorded pipeline run.
   This static site has no Gemini key, so the processing view replays the run saved in results.js.
   Everything it shows (files, questions, counts, queries, checks) comes from that run. */
(() => {
  const D = window.PULSE;
  const $ = (s, el = document) => el.querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const nf = new Intl.NumberFormat("en-IN");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!D) { $("#use-sample").disabled = true; $(".tray__sample p").textContent = "No results.js found. Run the pipeline first."; return; }
  const H = D.data_health;

  const KIND = { attendance_headcount: "attendance headcounts", attendance_per_learner: "attendance register", enrolment: "enrolment list", report: "funder report", skill_check: "skill checks", chat: "WhatsApp chat" };

  /* ---------- the sample files ---------- */
  $("#sample-list").innerHTML = H.files.map((f) => `
    <li class="paper">
      <span class="paper__name">${esc(f.file)}</span>
      <span class="paper__meta">${nf.format(f.rows)} ${f.file.endsWith(".csv") ? "rows" : "lines"}</span>
      <a href="sample/${encodeURIComponent(f.file)}" download>Download</a>
    </li>`).join("");

  /* ---------- your own files: read in the browser only ---------- */
  const drop = $("#drop");
  const splitRow = (line) => {
    const out = []; let cur = "", q = false;
    for (const ch of line) {
      if (ch === '"') q = !q;
      else if (ch === "," && !q) { out.push(cur.trim()); cur = ""; }
      else cur += ch;
    }
    out.push(cur.trim());
    return out;
  };
  const profile = async (file) => {
    const ok = /\.(csv|tsv|txt|md)$/i.test(file.name);
    if (!ok) return { name: file.name, meta: file.size < 1024 ? "under 1 KB" : `${nf.format(Math.round(file.size / 1024))} KB`, cols: "Not read: this demo reads CSV, TXT and MD files." };
    const text = await file.text();
    const lines = text.split(/\r?\n/).filter((l) => l.trim() !== "");
    if (/\.(csv|tsv)$/i.test(file.name)) {
      const head = /\.tsv$/i.test(file.name) ? lines[0].split("\t") : splitRow(lines[0] || "");
      return { name: file.name, meta: `${nf.format(Math.max(lines.length - 1, 0))} rows · ${head.length} columns`, cols: head.slice(0, 8).join(" · ") + (head.length > 8 ? " · …" : "") };
    }
    return { name: file.name, meta: `${nf.format(lines.length)} lines`, cols: (lines[0] || "").slice(0, 90) };
  };
  const takeFiles = async (list) => {
    const files = [...list];
    if (!files.length) return;
    const rows = await Promise.all(files.map(profile));
    $("#own-list").innerHTML = rows.map((r) => `
      <li class="paper"><span class="paper__name">${esc(r.name)}</span><span class="paper__meta">${esc(r.meta)}</span><span class="paper__cols">${esc(r.cols)}</span></li>`).join("");
    const own = $("#own");
    own.hidden = false;
    own.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
    $("#own-h").focus?.();
  };
  $("#pick").addEventListener("change", (e) => takeFiles(e.target.files));
  ["dragenter", "dragover"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", (e) => takeFiles(e.dataTransfer.files));
  // dropping a file anywhere else on the page should not open it in the browser
  ["dragover", "drop"].forEach((t) => window.addEventListener(t, (e) => { if (!drop.contains(e.target)) e.preventDefault(); }));

  /* ---------- views ---------- */
  const show = () => {
    const run = location.hash === "#run";
    $("#view-start").hidden = run;
    $("#view-run").hidden = !run;
    if (run) startRun(); else stopRun();
  };
  const goRun = () => { if (location.hash === "#run") show(); else location.hash = "run"; };
  $("#use-sample").addEventListener("click", goRun);
  $("#own-sample").addEventListener("click", goRun);
  window.addEventListener("hashchange", show);

  /* ---------- replay engine ---------- */
  const STEPS = [
    { id: "read", name: "Reading the files", who: "Gemini" },
    { id: "ask", name: "Checking with you", who: "You" },
    { id: "clean", name: "Cleaning", who: "Code, with Gemini for WhatsApp" },
    { id: "analyse", name: "Analysing", who: "Gemini plans, code counts" },
    { id: "write", name: "Writing", who: "Gemini, with blanks" },
    { id: "check", name: "Checking", who: "Code" },
  ];
  let token = 0, fast = false, release = null;
  const log = $("#log");
  const wait = (ms, t) => new Promise((res, rej) => {
    if (t !== token) return rej("stopped");
    if (fast || reduce) return res();
    const id = setTimeout(() => (t === token ? res() : rej("stopped")), ms);
    skipHooks.push(() => { clearTimeout(id); res(); });
  });
  let skipHooks = [];
  const setStep = (i, waiting = false) => {
    document.querySelectorAll(".step").forEach((el, k) => {
      el.classList.toggle("done", k < i);
      el.classList.toggle("now", k === i);
      el.classList.toggle("wait", k === i && waiting);
      if (k === i) el.setAttribute("aria-current", "step"); else el.removeAttribute("aria-current");
    });
  };
  // keep the newest line in view while the replay runs; stop following if the reader scrolls up
  let following = true, lastY = 0;
  window.addEventListener("scroll", () => { const y = scrollY; if (y < lastY - 40) following = false; if (innerHeight + y >= document.body.scrollHeight - 80) following = true; lastY = y; }, { passive: true });
  const follow = (el) => { if (following && !fast) el.scrollIntoView({ block: "nearest", behavior: reduce ? "auto" : "smooth" }); };
  const block = (step, lead, whoClass) => {
    const b = document.createElement("section");
    b.className = "blk in";
    b.innerHTML = `<div class="blk__head"><h2>${esc(step.name)}</h2><span class="who who--${whoClass}">${esc(step.who)}</span></div>${lead ? `<p class="blk__lead">${lead}</p>` : ""}`;
    log.append(b);
    follow(b);
    return b;
  };
  const add = (parent, html, tag = "div", cls = "") => {
    const el = document.createElement(tag);
    el.className = `${cls} in`.trim();
    el.innerHTML = html;
    parent.append(el);
    follow(el);
    return el;
  };
  const line = (parent, html, ok = true) => add(parent, `<span class="${ok ? "tick" : "cross"}" aria-hidden="true">${ok ? "✓" : "✗"}</span><span>${html}</span>`, "div", "line");
  const count = (el, to, t) => {
    if (fast || reduce) { el.textContent = nf.format(to); return; }
    const t0 = performance.now(), dur = 650;
    const tick = (now) => {
      if (t !== token) return;
      const p = Math.min(1, (now - t0) / dur);
      el.textContent = nf.format(Math.round(to * (1 - Math.pow(1 - p, 3))));
      if (p < 1 && !fast) requestAnimationFrame(tick); else el.textContent = nf.format(to);
    };
    requestAnimationFrame(tick);
  };

  const calls = D.llm_calls || [];
  const geminiSecs = calls.reduce((a, c) => a + (c.seconds || 0), 0);
  const cached = calls.filter((c) => c.cached).length;
  const when = new Date(D.generated);
  const whenText = isNaN(when) ? D.generated : when.toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });

  function stopRun() { following = true; token++; fast = false; skipHooks = []; release = null; }

  async function startRun() {
    stopRun();
    const t = token;
    log.innerHTML = "";
    $("#steps").innerHTML = STEPS.map((s) => `<li class="step"><span class="step__name">${esc(s.name)}</span><span class="step__who">${esc(s.who)}</span></li>`).join("");
    $("#skip").hidden = false;
    $("#replay-note").textContent = `A replay of the real run from ${whenText}, sped up. That run’s Gemini calls took about ${Math.max(1, Math.round(geminiSecs / 60))} minutes, with ${cached} of ${calls.length} answers reused from an earlier run. This online demo can’t call Gemini itself.`;
    $("#run-title").focus({ preventScroll: true });
    window.scrollTo(0, 0);
    try { await play(t); } catch (e) { if (e !== "stopped") throw e; }
  }

  $("#skip").addEventListener("click", () => {
    fast = true;
    skipHooks.splice(0).forEach((f) => f());
    if (release) release(true);
  });

  async function play(t) {
    /* 1. reading */
    setStep(0);
    let b = block(STEPS[0], "Gemini looks at the first rows of each file and says what kind of record it is and what each column means.", "gemini");
    await wait(500, t);
    for (const f of H.files) {
      line(b, `${esc(f.file)} <span class="kind">${esc(KIND[f.kind] || f.kind)}</span><small>${esc(f.description)}</small>`);
      await wait(380, t);
    }
    const centres = H.centres || [];
    if (centres.length) {
      line(b, `${centres.length} centres, each written more than one way<small>${centres.map((c) => `${esc(c.name)}: ${c.aliases.map(esc).join(", ")}`).join(" · ")}</small>`);
      await wait(500, t);
    }

    /* 2. questions */
    setStep(1, true);
    const qs = H.questions || [];
    b = block(STEPS[1], `Gemini wasn’t sure about ${qs.length} things. It never guesses quietly: each question comes with its best guess for you to confirm.`, "you");
    const wrap = add(b, "", "div", "qs");
    qs.forEach((q, i) => {
      const el = add(wrap, `
        <p class="q__text">${esc(q.question)}</p>
        <p class="q__guess">${esc(q.best_guess)}</p>
        <div class="q__btns" role="group" aria-label="Answer to question ${i + 1}">
          <button type="button" data-a="yes" aria-pressed="false">Yes, that’s right</button>
          <button type="button" data-a="no" aria-pressed="false">Not quite</button>
        </div>`, "div", "q");
      el.addEventListener("click", (e) => {
        const btn = e.target.closest("button[data-a]");
        if (!btn) return;
        el.querySelectorAll("button[data-a]").forEach((x) => x.setAttribute("aria-pressed", String(x === btn)));
        el.classList.add("answered");
        el.querySelector(".q__note")?.remove();
        if (btn.dataset.a === "no") add(el, `In the full tool you’d type the right answer and Gemini would re-read the file with it. This replay can’t re-run Gemini, so it keeps the answer from the recorded run: “${esc(q.answer)}”.`, "p", "q__note");
      });
    });
    const go = add(b, `<button type="button" class="go">Confirm and continue <span aria-hidden="true">→</span></button>`, "div");
    await new Promise((res) => {
      release = res;
      go.querySelector("button").addEventListener("click", () => res(), { once: true });
      if (fast) res();
    });
    release = null;
    if (t !== token) throw "stopped";
    wrap.querySelectorAll(".q").forEach((el, i) => {
      if (!el.classList.contains("answered")) el.querySelector('[data-a="yes"]').setAttribute("aria-pressed", "true");
      el.classList.add("answered");
      el.querySelectorAll("button").forEach((x) => (x.disabled = true));
    });
    go.remove();
    line(b, `${qs.length} answers saved with this month’s data map, so next month starts from them.`);

    /* 3. cleaning */
    setStep(2);
    b = block(STEPS[2], "Code joins the files into one list of learners. It links people who re-enrolled under a short name, and matches paper results to learners by name.", "code");
    await wait(400, t);
    const learners = (D.queries.C1?.rows || []).reduce((a, r) => a + (r.enrolled || 0), 0);
    const tallies = [
      [learners, "learners"],
      [H.merges.length, "re-enrolments linked"],
      [H.name_matches, "paper results matched by name"],
      [D.events.length, "events read from WhatsApp"],
    ];
    const tl = add(b, tallies.map(([v, l]) => `<div><b data-to="${v}">0</b><span>${esc(l)}</span></div>`).join(""), "div", "tally");
    tl.querySelectorAll("b").forEach((el) => count(el, Number(el.dataset.to), t));
    await wait(800, t);
    const m = H.merges.find((x) => !/^[A-Z]\.\s/.test(x.name)) || H.merges[0];
    if (m) { line(b, `“${esc(m.name)}” is the same person as “${esc(m.same_as_name)}”<small>${esc(m.centre)}: ${esc(m.why)}</small>`); await wait(450, t); }
    const cancel = D.events.find((e) => e.kind === "session_cancelled");
    if (cancel) { line(b, `From the WhatsApp group: ${esc(cancel.summary)}<small>Line ${cancel.line}${cancel.date ? `, ${esc(cancel.date)}` : ""}</small>`); await wait(450, t); }
    for (const iss of H.issues || []) { line(b, `${esc(iss.detail)}<small>Left for a person to sort out. The tool doesn’t pick one.</small>`, false); await wait(450, t); }

    /* 4. analysing */
    setStep(3);
    const Q = Object.values(D.queries);
    const fixed = Q.filter((q) => /^code/i.test(q.by)).length;
    b = block(STEPS[3], `${fixed} questions are asked every month. Gemini then suggests ${Q.length - fixed} more for this data. Each is a database query that code runs; Gemini never sees a total it didn’t get from one.`, "gemini");
    const ql = add(b, "", "ol", "qlist");
    for (const q of Q) {
      const g = !/^code/i.test(q.by);
      add(ql, `<span class="qid">${esc(q.id)}</span><span>${esc(q.title)}</span><span class="by${g ? " by--g" : ""}">${g ? "Gemini’s idea" : "every month"}</span>`, "li");
      await wait(160, t);
    }

    /* 5. writing */
    setStep(4);
    b = block(STEPS[4], "Gemini writes the findings in plain words, leaving a blank wherever a number goes. Code fills each blank from the query results.", "gemini");
    await wait(300, t);
    const wf = calls.filter((c) => c.name === "write_findings");
    if (wf.length > 1) {
      const first = wf[0], last = wf[wf.length - 1];
      line(b, `${esc(first.model)} was busy, so ${esc(last.model)} wrote this part<small>It retried for about ${Math.round(first.seconds / 60) || 1} minutes first, waiting 5 seconds after each error.</small>`, true);
      await wait(500, t);
    }
    const segs = D.summary || [];
    const fill = add(b, segs.map((s) => ("t" in s) ? esc(s.t) : `<span class="blank"><code>{{${esc(s.ref || "?")}}}</code><b>${nf.format(s.v)}</b></span>`).join(""), "p", "fill");
    add(b, "The summary, as Gemini wrote it and as code filled it in.", "p", "fill__key");
    await wait(900, t);
    for (const bl of fill.querySelectorAll(".blank")) { bl.classList.add("filled"); await wait(420, t); }
    fill.querySelectorAll(".blank").forEach((bl) => bl.classList.add("filled"));
    const sec = (s) => D.cards.filter((c) => c.section === s).length;
    line(b, `${D.cards.length} findings written: ${sec("changed") + sec("look")} to discuss, ${sec("cant_tell")} on the watch list`);
    await wait(400, t);

    /* 6. checking */
    setStep(5);
    b = block(STEPS[5], "Before anything is shown, code checks that nothing was lost and every number matches the data. A failed check is shown, not hidden.", "code");
    for (const s of H.sanity || []) { line(b, `${esc(s.name)}<small>${esc(s.detail)}</small>`, s.ok); await wait(420, t); }
    const N = D.numbers;
    line(b, `<b>${nf.format(N.verified)}</b> of <b>${nf.format(N.total)}</b> numbers in the findings traced back to a query result`, N.verified === N.total);
    await wait(500, t);

    setStep(6);
    $("#skip").hidden = true;
    const failed = (H.sanity || []).filter((s) => !s.ok).length;
    const fin = add(log, `
      <span class="stamp stamp--checked land" aria-hidden="true">Checked<small>${N.verified} of ${N.total} numbers traced</small></span>
      <div class="finish__text">
        <p>The agenda for the review is ready.${failed ? ` ${failed} check${failed > 1 ? "s" : ""} flagged a problem; it’s listed at the back of the file.` : ""}</p>
        <a class="go" href="report.html">Open the review agenda <span aria-hidden="true">→</span></a>
      </div>`, "div", "finish");
    if (!fast && !reduce) fin.scrollIntoView({ behavior: "smooth", block: "center" });
    else fin.scrollIntoView({ block: "center" });
    fin.querySelector("a").focus({ preventScroll: true });
  }

  show();
})();
