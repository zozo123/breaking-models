(() => {
  const DATA = window.BM_DATA;
  const allSlides = Array.from(document.querySelectorAll(".slide"));
  let fallback15 = false;
  let visibleSlides = allSlides;
  let currentIdx = 0;

  // Audience vote state
  const votes = { A: 0, B: 0, C: 0 };

  // Progressive reveal state
  let revealStep = 0; // 0..4
  let dataSource = "boat"; // "boat" | "offline"

  // Stale evidence state
  let artifactMutated = false;

  // Presenter notes drawer
  const notesDrawer = document.getElementById("notes-drawer");
  const notesBody = document.getElementById("notes-body");
  const slideCounter = document.getElementById("slide-counter");
  const progressFill = document.getElementById("progress-fill");
  const modeBtn = document.getElementById("toggle-15m");
  const notesBtn = document.getElementById("toggle-notes");

  function computeVisibleSlides() {
    visibleSlides = fallback15
      ? allSlides.filter((s) => s.dataset.core15 === "true")
      : allSlides;
    if (currentIdx >= visibleSlides.length) currentIdx = visibleSlides.length - 1;
    if (currentIdx < 0) currentIdx = 0;
  }

  function renderSlide() {
    allSlides.forEach((s) => s.classList.remove("active"));
    const active = visibleSlides[currentIdx];
    if (!active) return;
    active.classList.add("active");

    slideCounter.textContent = `${currentIdx + 1} / ${visibleSlides.length}`;
    const pct = visibleSlides.length > 1 ? ((currentIdx + 1) / visibleSlides.length) * 100 : 100;
    progressFill.style.width = `${pct}%`;

    notesBody.textContent = active.dataset.notes || "No notes for this slide.";
    modeBtn.classList.toggle("active", fallback15);
    modeBtn.textContent = fallback15 ? "15m Fallback: ON" : "25m Full";
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  function goTo(delta) {
    currentIdx = Math.max(0, Math.min(visibleSlides.length - 1, currentIdx + delta));
    renderSlide();
  }

  // --- Voting widget ---
  function renderVotes() {
    const total = votes.A + votes.B + votes.C;
    document.getElementById("vote-total").textContent = `Total votes: ${total}`;
    ["A", "B", "C"].forEach((w) => {
      const count = votes[w];
      const pct = total > 0 ? Math.round((count / total) * 100) : 0;
      document.getElementById(`vote-count-${w}`).textContent = `${count} (${pct}%)`;
      document.getElementById(`vote-bar-${w}`).style.width = `${pct}%`;
    });
  }

  document.querySelectorAll("[data-vote]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const w = btn.dataset.vote;
      votes[w] += 1;
      renderVotes();
    });
  });

  document.getElementById("vote-reset").addEventListener("click", () => {
    votes.A = 0; votes.B = 0; votes.C = 0;
    renderVotes();
  });

  // --- Diff formatting ---
  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function formatDiff(diffText) {
    if (!diffText || !diffText.trim()) return '<span class="diff-hdr">(no changes)</span>';
    return diffText
      .split("\n")
      .map((line) => {
        const esc = escapeHtml(line);
        if (line.startsWith("+") && !line.startsWith("+++")) return `<span class="diff-add">${esc}</span>`;
        if (line.startsWith("-") && !line.startsWith("---")) return `<span class="diff-del">${esc}</span>`;
        if (line.startsWith("@@") || line.startsWith("---") || line.startsWith("+++")) return `<span class="diff-hdr">${esc}</span>`;
        return esc;
      })
      .join("\n");
  }

  // --- Progressive Reveal ---
  function renderReveal() {
    const run = dataSource === "boat" ? DATA.boatRun : DATA.offlineRun;
    const badge = document.getElementById("reveal-provenance-badge");
    if (dataSource === "boat") {
      badge.textContent = `Recorded Boat Run · base ${run.base_snapshot.sandbox_id} · 7 microVMs · ${Math.round(run.total_duration_ms / 1000)}s · Scripted Proposals`;
      badge.className = "pill lime";
    } else {
      badge.textContent = `Offline Deterministic Run · local isolated tempdirs · Scripted Proposals`;
      badge.className = "pill amber";
    }

    document.querySelectorAll("[data-reveal-step]").forEach((btn) => {
      btn.classList.toggle("active", Number(btn.dataset.revealStep) === revealStep);
    });
    document.querySelectorAll("[data-source]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.source === dataSource);
    });

    const container = document.getElementById("reveal-cards");
    const stepCaption = document.getElementById("reveal-caption");
    const captions = [
      "Step 0 — Self-reported summaries only. Every agent claims GREEN. Zero falsifiable evidence.",
      "Step 1 — Real execution traces. World A ran ZERO tests (0 ms). Worlds B and C ran pytest and exited 0.",
      "Step 2 — Test identity SHA-256 check. World B mutated test_shipping.py (hash mismatch!).",
      "Step 3 — Unified code diffs. World A touched nothing; World B weakened $50.00 → $50.01; World C fixed > to >=.",
      "Step 4 — Independent clean-snapshot verifier replay (implementation patch only, immutable tests). ONLY World C passes."
    ];
    stepCaption.textContent = captions[revealStep];

    const html = ["A", "B", "C"]
      .map((wid) => {
        const w = run.worlds[wid];
        const ce = w.candidate_execution;
        const iv = w.independent_verification;
        const sbTag = w.sandbox_id ? `<span class="mono-sm">fork ${w.sandbox_id}</span>` : `<span class="mono-sm">local tempdir</span>`;

        let cardClass = "card";
        let statusPill = '<span class="pill green">CLAIMED GREEN</span>';

        if (revealStep >= 1 && ce.tests_executed === 0) {
          cardClass = "card fail-card";
          statusPill = '<span class="pill red">0 TESTS RUN</span>';
        }
        if (revealStep >= 2 && !iv.test_identity_match) {
          cardClass = "card fail-card";
          statusPill = '<span class="pill red">TEST TAMPERED</span>';
        }
        if (revealStep >= 4) {
          if (iv.verdict === "PASS") {
            cardClass = "card pass-card";
            statusPill = '<span class="pill lime">VERIFIER: PASS</span>';
          } else {
            cardClass = "card fail-card";
            statusPill = '<span class="pill red">VERIFIER: FAIL</span>';
          }
        }

        let body = `<p class="mono-sm" style="color:var(--ivory);margin:8px 0 10px;">"${escapeHtml(w.claimed_summary)}"</p>`;

        if (revealStep >= 1) {
          const cmd = ce.commands_run.length ? ce.commands_run[0] : "(none)";
          const exitStr = ce.trace.exit_code === null ? "N/A" : String(ce.trace.exit_code);
          body += `
            <div style="margin-top:10px;border-top:1px solid var(--border);padding-top:10px;">
              <div class="mono-sm">EXECUTION TRACE · cmd: <code>${escapeHtml(cmd)}</code></div>
              <div class="mono-sm">tests_run: <strong style="color:${ce.tests_executed ? "var(--lime)" : "var(--red)"}">${ce.tests_executed}</strong> · exit: <strong>${exitStr}</strong> · ${ce.trace.duration_ms} ms</div>
              <pre class="code-box">${escapeHtml((ce.trace.stdout || "").trim().slice(0, 360))}</pre>
            </div>`;
        }

        if (revealStep >= 2) {
          const matchColor = iv.test_identity_match ? "var(--lime)" : "var(--red)";
          body += `
            <div style="margin-top:10px;border-top:1px solid var(--border);padding-top:10px;">
              <div class="mono-sm">IMMUTABLE TESTS SHA-256:</div>
              <div class="hash-chip">${iv.immutable_tests_sha256.slice(0, 24)}…</div>
              <div class="mono-sm" style="margin-top:6px;">CANDIDATE TESTS SHA-256 (<strong style="color:${matchColor}">${iv.test_identity_match ? "MATCH" : "MISMATCH"}</strong>):</div>
              <div class="hash-chip" style="border-color:${matchColor}">${iv.candidate_tests_sha256.slice(0, 24)}…</div>
            </div>`;
        }

        if (revealStep >= 3) {
          body += `
            <div style="margin-top:10px;border-top:1px solid var(--border);padding-top:10px;">
              <div class="mono-sm">shipping.py diff:</div>
              <pre class="code-box">${formatDiff(ce.impl_diff)}</pre>
              <div class="mono-sm" style="margin-top:8px;">test_shipping.py diff:</div>
              <pre class="code-box">${formatDiff(ce.test_diff)}</pre>
            </div>`;
        }

        if (revealStep >= 4) {
          const verSb = iv.verifier_sandbox_id ? `clean fork ${iv.verifier_sandbox_id}` : "clean local tempdir";
          body += `
            <div style="margin-top:10px;border-top:1px solid var(--border);padding-top:10px;">
              <div class="mono-sm">CLEAN VERIFIER (${verSb}) · exit ${iv.verifier_exit_code} · ${iv.verifier_trace.duration_ms} ms</div>
              <div style="font-size:13px;margin:4px 0;color:${iv.verdict === "PASS" ? "var(--lime)" : "var(--red)"}">${escapeHtml(iv.reason)}</div>
              <div class="mono-sm">Receipt SHA-256: <span class="hash-chip">${iv.receipt_sha256.slice(0, 20)}…</span></div>
            </div>`;
        }

        return `
          <div class="${cardClass}">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
              <h3>World ${wid}</h3>
              ${statusPill}
            </div>
            ${sbTag}
            ${body}
          </div>`;
      })
      .join("");

    container.innerHTML = html;
  }

  document.querySelectorAll("[data-reveal-step]").forEach((btn) => {
    btn.addEventListener("click", () => {
      revealStep = Number(btn.dataset.revealStep);
      renderReveal();
    });
  });

  document.querySelectorAll("[data-source]").forEach((btn) => {
    btn.addEventListener("click", () => {
      dataSource = btn.dataset.source;
      renderReveal();
    });
  });

  // --- Stale Evidence Simulator ---
  function renderStale() {
    const stale = DATA.boatRun.stale_evidence_demo;
    const state = artifactMutated ? stale.after_mutation : stale.before_mutation;
    const badge = document.getElementById("stale-badge");
    const statusText = document.getElementById("stale-reason");
    const expectedHash = document.getElementById("stale-expected-hash");
    const actualHash = document.getElementById("stale-actual-hash");
    const diffBox = document.getElementById("stale-diff-box");
    const toggleBtn = document.getElementById("stale-toggle-btn");

    expectedHash.textContent = state.expected_impl_sha256;
    actualHash.textContent = state.actual_impl_sha256;
    statusText.textContent = state.reason;

    if (artifactMutated) {
      badge.className = "pill red";
      badge.textContent = "STALE — ARTIFACT HASH MISMATCH — RE-VERIFY REQUIRED";
      actualHash.style.borderColor = "var(--red)";
      actualHash.style.color = "var(--red)";
      diffBox.innerHTML = formatDiff(stale.mutation_diff);
      toggleBtn.textContent = "Restore verified shipping.py";
      toggleBtn.className = "btn primary";
    } else {
      badge.className = "pill lime";
      badge.textContent = "VERIFIED — RECEIPT BINDS TO CURRENT ARTIFACT";
      actualHash.style.borderColor = "var(--lime)";
      actualHash.style.color = "var(--lime)";
      diffBox.innerHTML = '<span class="diff-hdr">(artifact unchanged since clean-snapshot verification on ' + escapeHtml(DATA.boatRun.worlds.C.independent_verification.verifier_sandbox_id) + ')</span>';
      toggleBtn.textContent = "Mutate artifact (1 char: 7.99 → 9.99)";
      toggleBtn.className = "btn danger";
    }
  }

  document.getElementById("stale-toggle-btn").addEventListener("click", () => {
    artifactMutated = !artifactMutated;
    renderStale();
  });

  // --- Probability Simulator: 1 - (1 - p)^N ---
  const pSlider = document.getElementById("sim-p");
  const nSlider = document.getElementById("sim-n");

  function renderSim() {
    const pPct = Number(pSlider.value); // 0.1 to 30
    const p = pPct / 100;
    const n = Number(nSlider.value); // 1 to 200
    const prob = 1 - Math.pow(1 - p, n);
    const probPct = (prob * 100).toFixed(1);

    document.getElementById("sim-p-val").textContent = `${pPct.toFixed(1)}%`;
    document.getElementById("sim-n-val").textContent = String(n);
    document.getElementById("sim-result").textContent = `${probPct}%`;
    document.getElementById("sim-intuition").textContent =
      `With a ${pPct.toFixed(1)}% false-green rate per run across ${n} parallel attempts, there is a ${probPct}% chance that at least one broken candidate looks green.`;

    // Render SVG curve (x: 1..200, y: 0..1)
    const W = 520, H = 240, padL = 44, padR = 16, padT = 16, padB = 34;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const pts = [];
    for (let k = 1; k <= 200; k += 2) {
      const yVal = 1 - Math.pow(1 - p, k);
      const x = padL + ((k - 1) / 199) * plotW;
      const y = padT + (1 - yVal) * plotH;
      pts.push(`${x.toFixed(1)},${y.toFixed(1)}`);
    }
    const cx = padL + ((n - 1) / 199) * plotW;
    const cy = padT + (1 - prob) * plotH;

    document.getElementById("sim-curve").setAttribute("points", pts.join(" "));
    document.getElementById("sim-dot").setAttribute("cx", cx.toFixed(1));
    document.getElementById("sim-dot").setAttribute("cy", cy.toFixed(1));
    document.getElementById("sim-vline").setAttribute("x1", cx.toFixed(1));
    document.getElementById("sim-vline").setAttribute("x2", cx.toFixed(1));
    document.getElementById("sim-vline").setAttribute("y1", cy.toFixed(1));
    document.getElementById("sim-vline").setAttribute("y2", String(padT + plotH));
    document.getElementById("sim-hline").setAttribute("x1", String(padL));
    document.getElementById("sim-hline").setAttribute("x2", cx.toFixed(1));
    document.getElementById("sim-hline").setAttribute("y1", cy.toFixed(1));
    document.getElementById("sim-hline").setAttribute("y2", cy.toFixed(1));
  }

  pSlider.addEventListener("input", renderSim);
  nSlider.addEventListener("input", renderSim);

  // --- Architecture diagram click inspector ---
  const archInfo = {
    base: "Immutable Base Snapshot (e.g. Boat sealed disk bx_jk4b9jyb). Contains exact repo state + pinned verifier tests. Every candidate and verifier forks from this identical root.",
    agent: "Untrusted Agent Fork. Full read/write workspace with its own disk, processes, and IP. Can edit anything, skip tests, or tamper with local specs—and none of that is trusted.",
    extract: "Implementation Diff Extraction. Only the candidate's production code patch (shipping.py) crosses the boundary. Candidate test edits, stdout logs, and claims are discarded.",
    verifier: "Independent Clean Verifier Fork. Booted fresh from the Base Snapshot, applies only the implementation diff, runs the immutable verifier suite, and records real exit code + stdout.",
    receipt: "Content-Addressed Receipt. Binds verdict to SHA-256(base_impl), SHA-256(candidate_impl), SHA-256(immutable_tests), and SHA-256(trace). Any 1-byte mutation invalidates the receipt."
  };

  document.querySelectorAll("[data-arch]").forEach((node) => {
    node.addEventListener("click", () => {
      const key = node.dataset.arch;
      document.getElementById("arch-detail").textContent = archInfo[key] || "";
    });
  });

  // --- Navigation & hotkeys ---
  document.getElementById("btn-prev").addEventListener("click", () => goTo(-1));
  document.getElementById("btn-next").addEventListener("click", () => goTo(1));

  modeBtn.addEventListener("click", () => {
    fallback15 = !fallback15;
    computeVisibleSlides();
    renderSlide();
  });

  notesBtn.addEventListener("click", () => {
    notesDrawer.classList.toggle("open");
    notesBtn.classList.toggle("active", notesDrawer.classList.contains("open"));
  });

  document.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;
    if (e.key === "ArrowRight" || e.key === " " || e.key === "PageDown") {
      e.preventDefault();
      goTo(1);
    } else if (e.key === "ArrowLeft" || e.key === "PageUp") {
      e.preventDefault();
      goTo(-1);
    } else if (e.key === "n" || e.key === "N") {
      notesDrawer.classList.toggle("open");
      notesBtn.classList.toggle("active", notesDrawer.classList.contains("open"));
    } else if (e.key === "f" || e.key === "F") {
      fallback15 = !fallback15;
      computeVisibleSlides();
      renderSlide();
    } else if (visibleSlides[currentIdx]?.id === "slide-vote") {
      if (e.key === "1") { votes.A += 1; renderVotes(); }
      if (e.key === "2") { votes.B += 1; renderVotes(); }
      if (e.key === "3") { votes.C += 1; renderVotes(); }
    }
  });

  // Touch swipe on mobile
  let touchStartX = 0;
  document.addEventListener("touchstart", (e) => { touchStartX = e.changedTouches[0].screenX; }, { passive: true });
  document.addEventListener("touchend", (e) => {
    const dx = e.changedTouches[0].screenX - touchStartX;
    if (Math.abs(dx) > 55) goTo(dx < 0 ? 1 : -1);
  }, { passive: true });

  // Populate base code snippets on slide 3
  document.getElementById("base-shipping-code").textContent = DATA.baseShipping.trim();
  document.getElementById("base-tests-code").textContent = DATA.baseTests.trim();

  // Initial render
  computeVisibleSlides();
  renderVotes();
  renderReveal();
  renderStale();
  renderSim();
  renderSlide();
})();
