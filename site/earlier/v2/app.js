/* Programme Pulse: renders window.PULSE (from results.js). No framework, no build step. */
(() => {
  const D = window.PULSE;
  if (!D) { document.getElementById("summary").textContent = "No results.js found. Run the pipeline first."; return; }
  const $ = (s, el = document) => el.querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const fmt = (v) => (typeof v === "number" ? v.toLocaleString("en-IN") : esc(v));
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const nf = new Intl.NumberFormat("en-IN");

  /* ---------- segments: text + verified numbers ---------- */
  // keep a number together with the brackets/punctuation touching it, so lines never break inside "(62)"
  const glue = (segs) => {
    const out = [];
    (segs || []).forEach((s, i) => {
      if (!("t" in s)) { out.push({ ...s }); return; }
      let t = s.t;
      const prev = out[out.length - 1];
      if (prev && !("t" in prev)) {
        const m = t.match(/^[%)\].,;:!?’”]+/);
        if (m) { prev.after = m[0]; t = t.slice(m[0].length); }
      }
      const nxt = segs[i + 1];
      if (nxt && !("t" in nxt)) {
        const m = t.match(/[(\[“‘]+$/);
        if (m) { nxt._before = m[0]; t = t.slice(0, -m[0].length); }
      }
      out.push({ t });
    });
    return out.map((s, i) => (!("t" in s) && segs[i] && segs[i]._before ? { ...s, before: segs[i]._before } : s));
  };
  const seg = (segs) => glue(segs).map((s) => {
    if ("t" in s) return esc(s.t);
    const wrap = (h) => (s.before || s.after) ? `<span class="nw">${esc(s.before || "")}${h}${esc(s.after || "")}</span>` : h;
    if (!s.ok) return wrap(`<mark class="num num--missing" title="This number could not be traced">${fmt(s.v)}</mark>`);
    if (!s.ref) return wrap(`<span class="num num--demo">${fmt(s.v)}</span>`);
    return wrap(`<button type="button" class="num" data-ref="${esc(s.ref)}" aria-label="${fmt(s.v)}, show where this number came from">${fmt(s.v)}</button>`);
  }).join("");
  const plain = (segs) => (segs || []).map((s) => ("t" in s ? s.t : s.v)).join("");

  /* ---------- header ---------- */
  const P = D.programme;
  $("#org").textContent = P.organisation;
  $("#prog").textContent = `${P.programme}, ${P.place}`;
  $("#period").textContent = P.period;
  $("#summary").innerHTML = seg(D.summary);
  $("#generated").textContent = window.PULSE_FIXTURE
    ? `Development fixture built ${D.generated.replace("T", " at ")}: findings hand-written in place of Gemini; numbers calculated by code. ${D.numbers.verified} of ${D.numbers.total} traced to the data.`
    : `Generated ${D.generated.replace("T", " at ")} with ${D.model}. ${D.numbers.verified} of ${D.numbers.total} numbers on the findings traced to the data.`;
  if (window.PULSE_FIXTURE) {
    const b = $("#fixture-band");
    b.hidden = false;
    b.innerHTML = "<strong>Development fixture.</strong> The findings below were hand-written to build and test this page. The real Gemini run replaces them; every number is still calculated by code from the data.";
  }

  /* ---------- stamps ---------- */
  const allNums = D.numbers;
  $("#cover-stamp").innerHTML = `<button type="button" class="stamp stamp--checked" data-cover aria-label="Stamp: ${allNums.verified} of ${allNums.total} numbers checked. Show the checks">Checked<small>${allNums.verified} of ${allNums.total} numbers traced to the data</small></button>`;

  /* ---------- findings: quiet rows, one stamp each, details on demand ---------- */
  const priority = { unverified: 0, too_few: 1, missing: 2, checked: 3 };
  const chevron = `<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M4 2l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
  const counts = { changed: 0, look: 0, cant_tell: 0 };
  D.cards.forEach((c, i) => {
    counts[c.section] = (counts[c.section] || 0) + 1;
    const host = document.querySelector(`.findings[data-section="${c.section}"]`);
    if (!host) return;
    const stamps = (c.stamps || []).map((s, k) => ({ s, k })).sort((a, b) => (priority[a.s.kind] ?? 9) - (priority[b.s.kind] ?? 9));
    const top = stamps[0];
    const reasons = (c.explanations || []).length
      ? `<div><h3>Could be because</h3><ul>${c.explanations.map((x) => `<li>${seg(x)}</li>`).join("")}</ul></div>` : "";
    const next = plain(c.next_step) ? `<div><h3>Next step</h3><p>${seg(c.next_step)}</p></div>` : "";
    const evQ = (c.evidence_queries || []).length;
    const evL = (c.evidence_lines || []).length;
    const moved = c.moved_from ? `<p class="finding__moved">Moved here by the checker: the group is too small to read much into it.</p>` : "";
    const draft = c.draft ? `<div class="draft">
        <p class="label">Gemini’s draft, before code filled in the numbers</p>
        <p><strong>${placeholders(c.draft.title)}</strong></p><p>${placeholders(c.draft.body)}</p>
        ${(c.draft.explanations || []).map((x) => `<p>• ${placeholders(x)}</p>`).join("")}
        ${c.draft.next_step ? `<p>Next step: ${placeholders(c.draft.next_step)}</p>` : ""}</div>` : "";
    const el = document.createElement("li");
    el.className = "finding";
    el.id = `slip-${i}`;
    el.innerHTML = `
      <div class="finding__top">
        <h3 class="finding__title">${seg(c.title)}</h3>
        ${top ? `<button type="button" class="stamp stamp--${esc(top.s.kind)}" data-stamp="${i}:${top.k}" aria-label="Stamp: ${esc(top.s.text)}. Show what was checked">${esc(top.s.text)}</button>` : ""}
      </div>
      <div class="finding__checked"><p class="finding__body">${seg(c.body)}</p>${moved}</div>
      ${draft}
      <div class="finding__more">
        <button type="button" class="toggle" aria-expanded="false" aria-controls="d-${i}">${chevron}Details</button>
        <div class="details" id="d-${i}"><div><div class="details__inner">
          ${reasons}${next}
          <div class="links">
            ${evQ ? `<button type="button" class="link-btn" data-evidence="${i}">See the numbers</button>` : ""}
            ${evL ? `<button type="button" class="link-btn" data-lines="${i}">WhatsApp messages (${evL})</button>` : ""}
            ${c.draft ? `<button type="button" class="link-btn" data-draft="${i}" aria-pressed="false">Show Gemini’s draft</button>` : ""}
          </div>
          <p class="by">${c.by === "code" ? "Found by code" : "Written by Gemini · numbers by code"}</p>
        </div></div></div>
      </div>`;
    host.appendChild(el);
  });
  Object.entries(counts).forEach(([k, n]) => { const b = $(`#n-${k}`); if (b) b.textContent = n; });

  function placeholders(text) {
    return esc(text || "").replace(/\{\{\s*([A-Z]\d+\.\d+\.[A-Za-z_]\w*)\s*\}\}/g, "<code>{{$1}}</code>");
  }

  /* ---------- funder report ---------- */
  const verdictText = { supported: "Supported", overstated: "Overstated", cannot_check: "Can’t check" };
  $("#funder-list").innerHTML = (D.funder || []).map((f, i) => `
    <div class="claim">
      <div class="claim__top">
        <p class="claim__said"><span class="q">The report said</span>${f.verdict === "overstated" ? `<s>“${esc(f.claim)}”</s>` : `“${esc(f.claim)}”`}</p>
        <button type="button" class="stamp stamp--${f.verdict === "supported" ? "checked" : f.verdict === "overstated" ? "unverified" : "missing"}" data-funder="${i}" aria-label="Stamp: ${esc(verdictText[f.verdict] || f.verdict)}. Show the check">${esc(verdictText[f.verdict] || f.verdict)}</button>
      </div>
      <p>${seg(f.finding)}</p>
      <div class="claim__better"><span>Honest wording</span><p>${seg(f.suggested_wording)}</p>
        <button type="button" class="copy" data-copy="${esc(plain(f.suggested_wording))}">Copy</button></div>
    </div>`).join("") || "<p>No funder report this month.</p>";

  /* ---------- annexure ---------- */
  const H = D.data_health;
  const tick = (ok) => ok
    ? `<svg width="20" height="20" viewBox="0 0 20 20" aria-label="Passed"><path d="M4 10.5l4 4 8-9" fill="none" stroke="oklch(.44 .19 298)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`
    : `<svg width="20" height="20" viewBox="0 0 20 20" aria-label="Failed"><path d="M5 5l10 10M15 5L5 15" fill="none" stroke="oklch(.55 .2 25)" stroke-width="2.6" stroke-linecap="round"/></svg>`;
  $("#annex").innerHTML = `
    <div class="ledger">
      <h3>Files that came in</h3>
      <div class="table-wrap"><table><thead><tr><th>File</th><th>What the tool understood it to be</th><th class="n">Rows</th></tr></thead><tbody>
      ${H.files.map((f) => `<tr><td>${esc(f.file)}</td><td>${esc(f.description || f.kind)}</td><td class="n">${f.rows != null ? nf.format(f.rows) : ""}</td></tr>`).join("")}
      </tbody></table></div>
    </div>
    <div class="ledger ledger--half">
      <h3>Totals add up</h3>
      <ul class="checklist">${H.sanity.map((s) => `<li>${tick(s.ok)}<span>${esc(s.name)}<span class="detail">${esc(s.detail)}</span></span></li>`).join("")}</ul>
    </div>
    <div class="ledger ledger--half">
      <h3>Questions the tool asked</h3>
      <p class="note">Before using the files, the tool checked how it read them. ${H.questions.some((q) => q.by !== "Meera") ? "In this demo run its best guesses were accepted automatically, and are recorded that way." : ""}</p>
      <ul class="checklist">${H.questions.map((q) => `<li>${tick(true)}<span>${esc(q.question)}<span class="detail">${esc(q.answer)} · ${esc(q.by)}. ${esc(q.best_guess)}</span></span></li>`).join("")}</ul>
    </div>
    <div class="ledger ledger--half">
      <h3>Repeat learners linked</h3>
      <p class="note">${H.merges.length} people enrolled twice, usually after dropping out. They were matched by centre, phone and a similar name, so they aren’t counted as new people.</p>
      <details><summary>Show the ${H.merges.length} matches</summary><div class="table-wrap"><table><thead><tr><th>Second entry</th><th>Same person as</th><th>Centre</th></tr></thead><tbody>
      ${H.merges.map((m) => `<tr><td>${esc(m.name)} <small>(${esc(m.learner_id)})</small></td><td>${esc(m.same_as_name)} <small>(${esc(m.same_as)})</small></td><td>${esc(m.centre)}</td></tr>`).join("")}
      </tbody></table></div></details>
    </div>
    <div class="ledger ledger--half">
      <h3>Things to know about the data</h3>
      <p class="note">${nf.format(H.name_matches)} paper results had names but no learner ID, and were matched to learners by name.</p>
      <ul>${H.issues.map((x) => `<li>${esc(x.detail)}</li>`).join("") || "<li>Nothing unusual.</li>"}</ul>
    </div>`;

  /* ---------- how this was made ---------- */
  const qs = Object.values(D.queries);
  const coreN = qs.filter((q) => q.id.startsWith("C")).length;
  const aiN = qs.filter((q) => q.id.startsWith("Q")).length;
  const fN = qs.filter((q) => q.id.startsWith("F")).length;
  const calls = D.llm_calls.filter((c) => !c.stub).length;
  const sample = D.cards.find((c) => c.draft && /\{\{/.test(c.draft.body));
  $("#route").innerHTML = `
    <ol class="route">
      <li class="route__step"><div><span class="who who--ai">Gemini</span></div><div><h3>1. Read</h3><p>Looks at samples of each file and works out what it holds, what the codes mean and which spellings are the same centre. Asks when unsure.</p><p class="count">${H.files.length} files · ${H.questions.length} questions</p></div></li>
      <li class="route__step"><div><span class="who who--code">Code</span></div><div><h3>2. Clean</h3><p>Builds clean tables, links repeat learners and paper forms. Gemini pulls events out of the WhatsApp chat.</p><p class="count">${H.merges.length} repeats · ${D.events.length} events</p></div></li>
      <li class="route__step"><div><span class="who who--ai">Gemini plans,</span> <span class="who who--code">code runs</span></div><div><h3>3. Analyse</h3><p>A fixed set of core numbers, then questions Gemini chose to explore, written as read-only queries that code runs.</p><p class="count">${coreN} core · ${aiN} explored · ${fN} funder checks</p></div></li>
      <li class="route__step"><div><span class="who who--ai">Gemini</span></div><div><h3>4. Write</h3><p>Writes the findings, but can’t type a number from the data. It leaves a placeholder that code fills in.</p><p class="count">${D.cards.filter((c) => c.by !== "code").length} findings drafted</p></div></li>
      <li class="route__step"><div><span class="who who--code">Code</span></div><div><h3>5. Check</h3><p>Traces every number, moves small groups to “Can’t tell yet”, adds gaps it finds itself and checks totals add up.</p><p class="count">${D.numbers.verified}/${D.numbers.total} numbers traced</p></div></li>
    </ol>
    <div class="howto">
      <div><h3>Why Gemini can’t type numbers</h3>
        <p>AI models are good at reading messy notes and bad at counting. So Gemini writes ${sample ? `<code>${esc((sample.draft.body.match(/\{\{[^}]+\}\}/) || ["{{Q1.0.passed}}"])[0])}</code>` : "a placeholder"} and code puts in the real value from that query. Any number typed directly is flagged.</p>
        <p>Open any finding’s Details and choose “Show Gemini’s draft” to see this for yourself.</p></div>
      <div><h3>Rules code enforces</h3>
        <p>Groups smaller than ${P.min_sample} people are stamped “Too few to tell”. Every pattern needs at least two possible explanations. Missing data is shown, never filled in.</p></div>
      <div><h3>Tested against a hidden answer key</h3>
        ${window.PULSE_SCORE && !window.PULSE_FIXTURE
          ? `<p>The made-up data has 4 planted stories and 3 traps, recorded in a file the pipeline never reads. This run found <strong>${esc(window.PULSE_SCORE.stories)}</strong> stories and avoided <strong>${esc(window.PULSE_SCORE.traps)}</strong> traps.</p>
             <ul class="checked-list">${window.PULSE_SCORE.checks.map((c) => `<li>${c.ok ? "✓" : "✗"} ${esc(c.name)}: ${esc(c.how)}</li>`).join("")}</ul>`
          : `<p>The made-up data has 4 planted stories and 3 traps, recorded in a file the pipeline never reads. The score appears here after a real Gemini run.</p>`}</div>
      <div><h3>This run</h3>
        <p>${window.PULSE_FIXTURE ? "" : `Model: ${esc(D.model)}. `}${calls ? `${calls} Gemini calls (${D.llm_calls.filter((c) => c.cached && !c.stub).length} from cache).` : "Gemini calls were replaced by a stand-in for this fixture."} All data is fictional. On a free tier, Google may use what’s sent to improve its products, which is why real beneficiary data would need a paid tier or anonymising first.</p></div>
    </div>`;

  /* ---------- evidence sheet ---------- */
  const sheet = $("#sheet");
  const body = $("#sheet-body");
  const open = (title, html) => {
    $("#sheet-title").textContent = title;
    body.innerHTML = html;
    sheet.classList.remove("closing");
    if (!sheet.open) sheet.showModal();
    body.scrollTop = 0;
  };
  const close = () => {
    if (reduce) return sheet.close();
    sheet.classList.add("closing");
    setTimeout(() => { sheet.close(); sheet.classList.remove("closing"); }, 170);
  };
  $(".sheet__close").addEventListener("click", close);
  sheet.addEventListener("click", (e) => { if (e.target === sheet) close(); });
  sheet.addEventListener("cancel", (e) => { e.preventDefault(); close(); });

  const queryBlock = (qid, hit) => {
    const q = D.queries[qid];
    if (!q) return `<p>Query ${esc(qid)} not found.</p>`;
    const [row, col] = hit ? [Number(hit[2]), hit[3]] : [-1, null];
    const cols = q.columns || [];
    return `<div class="ev">
      <h3>${esc(q.title)}</h3>
      <p class="meta">${esc(qid)} · question chosen by ${esc(q.by)}${q.why ? ` · ${esc(q.why)}` : ""}</p>
      <div class="table-wrap"><table><thead><tr>${cols.map((c) => `<th>${esc(c.replace(/_/g, " "))}</th>`).join("")}</tr></thead><tbody>
      ${(q.rows || []).map((r, i) => `<tr>${cols.map((c) => `<td class="${i === row && c === col ? "hit" : ""}">${r[c] == null ? "–" : fmt(r[c])}</td>`).join("")}</tr>`).join("")}
      </tbody></table></div>
      <details><summary>Show the query code calculated this with</summary><pre>${esc(q.sql)}</pre></details>
    </div>`;
  };
  const evByLine = Object.fromEntries((D.events || []).map((e) => [e.line, e]));
  const msgBlock = (line) => {
    const raw = D.chat[String(line)] || evByLine[line]?.message || "";
    const m = raw.match(/^(.*?) - (.*?): (.*)$/);
    const ev = evByLine[line];
    return `<div class="ev"><div class="msg"><div class="from">${esc(m ? m[2] : "")} · ${esc(m ? m[1] : "")} · line ${line}</div><div class="text">${esc(m ? m[3] : raw)}</div></div>
      ${ev ? `<p class="msg-en">In English: ${esc(ev.summary)}</p>` : ""}</div>`;
  };

  document.addEventListener("click", (e) => {
    const t = e.target.closest("button");
    if (!t) return;
    if (t.dataset.ref) {
      const hit = t.dataset.ref.match(/^([A-Z]\d+)\.(\d+)\.(\w+)$/);
      open(`Where ${t.textContent.trim()} comes from`, `<p>This number is in row ${Number(hit[2]) + 1}, column “${esc(hit[3].replace(/_/g, " "))}” of the result below, calculated by code from your files.</p>` + queryBlock(hit[1], hit));
    } else if (t.dataset.evidence) {
      const c = D.cards[t.dataset.evidence];
      open("The numbers behind this slip", c.evidence_queries.map((q) => queryBlock(q)).join(""));
    } else if (t.dataset.lines) {
      const c = D.cards[t.dataset.lines];
      open("What facilitators said", `<p>Messages from the facilitators’ group. A message can suggest a reason; it doesn’t prove one.</p>` + c.evidence_lines.map(msgBlock).join(""));
    } else if (t.classList.contains("toggle")) {
      const f = t.closest(".finding");
      const on = f.classList.toggle("open");
      t.setAttribute("aria-expanded", on);
    } else if (t.dataset.draft) {
      const s = document.getElementById(`slip-${t.dataset.draft}`);
      const on = s.classList.toggle("is-draft");
      t.setAttribute("aria-pressed", on);
      t.textContent = on ? "Show the checked version" : "Show Gemini’s draft";
      if (on) s.querySelector(".draft").scrollIntoView({ block: "nearest", behavior: reduce ? "auto" : "smooth" });
    } else if (t.dataset.stamp) {
      const [ci, si] = t.dataset.stamp.split(":").map(Number);
      const c = D.cards[ci], s = c.stamps[si];
      const nums = [...c.title, ...c.body, ...(c.explanations || []).flat(), ...(c.next_step || [])].filter((x) => "v" in x && x.ref);
      open(`Stamp: ${s.text}`, `<p>${esc(s.detail)}</p>` + (nums.length ? `<ul class="checked-list">${nums.map((n) => `<li><b>${fmt(n.v)}</b> from ${esc(D.queries[n.q]?.title || n.q)} (row ${Number(n.ref.split(".")[1]) + 1}, ${esc(n.ref.split(".")[2].replace(/_/g, " "))})</li>`).join("")}</ul>` : ""));
    } else if (t.dataset.funder) {
      const f = D.funder[t.dataset.funder];
      open(`Checking: “${f.claim}”`, queryBlock(f.query));
    } else if ("cover" in t.dataset) {
      open("What code checked", `<ul class="checklist">${H.sanity.map((s) => `<li>${tick(s.ok)}<span>${esc(s.name)}<span class="detail">${esc(s.detail)}</span></span></li>`).join("")}</ul>
        <p>${D.numbers.verified} of ${D.numbers.total} numbers on the findings were traced to a query result.${D.numbers.verified < D.numbers.total ? " The rest are marked “Number not checked”." : ""}</p>`);
    } else if (t.dataset.copy != null) {
      navigator.clipboard?.writeText(t.dataset.copy).then(() => {
        t.textContent = "Copied ✓"; t.classList.add("done");
        setTimeout(() => { t.textContent = "Copy"; t.classList.remove("done"); }, 1600);
      });
    }
  });

  /* ---------- stamps land as slips come into view ---------- */
  if (!reduce && "IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => entries.forEach((en) => {
      if (!en.isIntersecting) return;
      io.unobserve(en.target);
      en.target.querySelectorAll(".stamp").forEach((s, k) => {
        setTimeout(() => {
          s.classList.add("land");
        }, 140 + k * 160);
      });
    }), { threshold: 0.4 });
    document.querySelectorAll(".cover__body").forEach((el) => io.observe(el));
  }

})();
