/* Main controller for Invisible World — Kyrgyzstan Edition */
(function () {
  const state = {
    lang: localStorage.getItem("iw_lang") || "ky",
    meta: null,
    reports: [],
    solutions: [],
    dashboard: null,
    moderatorPassword: "",
    activeFlagReportId: null,
    activeModTab: "reports",
  };

  function t(key) {
    const dict = window.IW_I18N[state.lang] || window.IW_I18N.ky;
    return dict[key] !== undefined ? dict[key] : key;
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function pickLocalized(item, fieldPrefix = "") {
    if (!item) return "";
    if (fieldPrefix) {
      return item[`${fieldPrefix}_${state.lang}`] || item[`${fieldPrefix}_ky`] || "";
    }
    return item[state.lang] || item.ky || "";
  }

  function regionLabel(id) {
    const r = state.meta?.regions?.find((x) => x.id === id);
    return r ? pickLocalized(r) : id;
  }

  function categoryLabel(id) {
    const c = state.meta?.categories?.find((x) => x.id === id);
    return c ? pickLocalized(c) : id;
  }

  function barrierLabel(id) {
    const b = state.meta?.barrier_types?.find((x) => x.id === id);
    return b ? pickLocalized(b) : id;
  }

  function venueLabel(id) {
    const v = state.meta?.venue_types?.find((x) => x.id === id);
    return v ? pickLocalized(v) : id;
  }

  function flagReasonLabel(id) {
    const f = state.meta?.flag_reasons?.find((x) => x.id === id);
    return f ? pickLocalized(f) : id;
  }

  function statusLabel(status) {
    if (status === "resolved") return t("statusResolved");
    if (status === "in_progress") return t("statusInProgress");
    return t("statusOpen");
  }

  function modStatusLabel(status) {
    if (status === "published") return t("modPublished");
    if (status === "rejected") return t("modRejected");
    if (status === "hidden") return t("modHidden");
    return t("modPending");
  }

  function effortLabel(level) {
    if (level === "low") return t("effortLow");
    if (level === "high") return t("effortHigh");
    return t("effortMedium");
  }

  function applyStaticTranslations() {
    document.documentElement.lang = state.lang;

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      const val = t(key);
      if (typeof val === "string") el.textContent = val;
    });

    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      const key = el.getAttribute("data-i18n-placeholder");
      const val = t(key);
      if (typeof val === "string") el.setAttribute("placeholder", val);
    });

    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.lang === state.lang);
      btn.setAttribute("aria-pressed", btn.dataset.lang === state.lang ? "true" : "false");
    });

    // Keep simple Kyrgyz checkbox checked automatically when language is Kyrgyz
    const simpleKyEl = document.getElementById("ai-simple-ky");
    if (simpleKyEl) simpleKyEl.checked = state.lang === "ky";

    renderPrivacyCharter();
    renderAiSampleChips();
    populateSelectors();
    renderReportsFeed();
    renderSolutions();
    renderDashboard();
    updateAiStatusBadge();
  }

  function populateSelectors() {
    if (!state.meta) return;

    const fillSelect = (id, items, defaultLabel) => {
      const el = document.getElementById(id);
      if (!el) return;
      const current = el.value;
      const opts = [];
      if (defaultLabel !== null) {
        opts.push(`<option value="">${escapeHtml(defaultLabel)}</option>`);
      }
      items.forEach((item) => {
        opts.push(`<option value="${escapeHtml(item.id)}">${escapeHtml(pickLocalized(item))}</option>`);
      });
      el.innerHTML = opts.join("");
      if (current) el.value = current;
    };

    fillSelect("filter-region", state.meta.regions, t("filterAllRegions"));
    fillSelect("filter-category", state.meta.categories, t("filterAllCategories"));

    fillSelect("report-region", state.meta.regions, null);
    fillSelect("report-category", state.meta.categories, null);
    fillSelect("report-barrier", state.meta.barrier_types, null);

    fillSelect("sol-category", state.meta.categories, t("filterAllCategories"));
    fillSelect("sol-venue", state.meta.venue_types, t("solAllVenues"));

    fillSelect("ai-category", state.meta.categories, t("filterAllCategories"));
    fillSelect("ai-venue", state.meta.venue_types, t("solAllVenues"));
    fillSelect("ai-region", state.meta.regions, t("filterAllRegions"));

    fillSelect("flag-reason", state.meta.flag_reasons, null);

    // Verification and Status filter options
    const verEl = document.getElementById("filter-verification");
    if (verEl) {
      const cur = verEl.value;
      verEl.innerHTML = `
        <option value="">${escapeHtml(t("filterAllVerification"))}</option>
        <option value="verified">${escapeHtml(t("verVerified"))}</option>
        <option value="unverified">${escapeHtml(t("verUnverified"))}</option>
      `;
      verEl.value = cur;
    }

    const stEl = document.getElementById("filter-status");
    if (stEl) {
      const cur = stEl.value;
      stEl.innerHTML = `
        <option value="">${escapeHtml(t("filterAllStatuses"))}</option>
        <option value="open">${escapeHtml(t("statusOpen"))}</option>
        <option value="in_progress">${escapeHtml(t("statusInProgress"))}</option>
        <option value="resolved">${escapeHtml(t("statusResolved"))}</option>
      `;
      stEl.value = cur;
    }

    const effEl = document.getElementById("sol-effort");
    if (effEl) {
      const cur = effEl.value;
      effEl.innerHTML = `
        <option value="">${escapeHtml(t("solAllEffort"))}</option>
        <option value="low">${escapeHtml(t("effortLow"))}</option>
        <option value="medium">${escapeHtml(t("effortMedium"))}</option>
        <option value="high">${escapeHtml(t("effortHigh"))}</option>
      `;
      effEl.value = cur;
    }

    // Initialize default coordinates to selected region if empty
    const latInput = document.getElementById("report-lat");
    const lngInput = document.getElementById("report-lng");
    if (latInput && lngInput && !latInput.value && state.meta.regions.length) {
      const first = state.meta.regions[0];
      latInput.value = first.lat;
      lngInput.value = first.lng;
    }
  }

  async function fetchMeta() {
    const res = await fetch("/api/meta");
    state.meta = await res.json();
    populateSelectors();
    updateAiStatusBadge();
  }

  function updateAiStatusBadge() {
    const badge = document.getElementById("ai-mode-badge");
    if (!badge || !state.meta) return;
    if (state.meta.gemini_configured) {
      badge.className = "badge badge-verified";
      badge.textContent = t("aiStatusGemini");
    } else {
      badge.className = "badge badge-unverified";
      badge.textContent = t("aiStatusLocal");
    }
  }

  async function fetchReports() {
    const params = new URLSearchParams();
    const region = document.getElementById("filter-region")?.value;
    const category = document.getElementById("filter-category")?.value;
    const verification = document.getElementById("filter-verification")?.value;
    const status = document.getElementById("filter-status")?.value;

    if (region) params.set("region_id", region);
    if (category) params.set("category", category);
    if (verification) params.set("verification_status", verification);
    if (status) params.set("report_status", status);

    const res = await fetch(`/api/reports?${params.toString()}`);
    state.reports = await res.json();
    renderReportsFeed();
  }

  function renderReportsFeed() {
    const feed = document.getElementById("reports-feed");
    const countEl = document.getElementById("reports-count");
    if (!feed) return;

    if (countEl) countEl.textContent = String(state.reports.length);

    window.IWMap?.renderMarkers(state.reports, {
      t,
      statusLabel,
      regionLabel,
      categoryLabel,
      barrierLabel,
    });

    if (!state.reports.length) {
      feed.innerHTML = `
        <div class="empty-state">
          <h4>${escapeHtml(t("reportsEmptyTitle"))}</h4>
          <p>${escapeHtml(t("reportsEmptyBody"))}</p>
          <a href="#report" class="btn btn-primary btn-sm">${escapeHtml(t("reportsEmptyBtn"))}</a>
        </div>
      `;
      return;
    }

    feed.innerHTML = state.reports
      .map((r) => {
        const verClass = r.verification_status === "verified" ? "badge-verified" : "badge-unverified";
        const verText = r.verification_status === "verified" ? t("verVerified") : t("verUnverified");
        const stClass =
          r.report_status === "resolved"
            ? "badge-resolved"
            : r.report_status === "in_progress"
            ? "badge-progress"
            : "badge-open";

        return `
          <article class="report-card">
            <div class="report-card-top">
              <h4 onclick="window.IWApp.focusReportOnMap(${r.id})">${escapeHtml(r.place_name)}</h4>
              <span class="badge ${verClass}">${escapeHtml(verText)}</span>
            </div>
            <div class="report-meta">
              ${escapeHtml(r.reference_code)} • ${escapeHtml(regionLabel(r.region_id))}
              ${r.address_hint ? ` • ${escapeHtml(r.address_hint)}` : ""}
            </div>
            <div class="badge-row">
              <span class="badge badge-cat">${escapeHtml(categoryLabel(r.category))}</span>
              <span class="badge badge-open">${escapeHtml(barrierLabel(r.barrier_type))}</span>
              <span class="badge ${stClass}">${escapeHtml(statusLabel(r.report_status))}</span>
            </div>
            <p class="report-desc">${escapeHtml(r.description)}</p>
            ${
              r.image_url
                ? `<img class="report-thumb" src="${escapeHtml(r.image_url)}" alt="${escapeHtml(r.place_name)}" loading="lazy" />`
                : ""
            }
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button type="button" class="btn btn-sm btn-ghost" onclick="window.IWApp.askAiForReport(${r.id})">
                ${escapeHtml(t("btnAskAiAbout"))}
              </button>
              <button type="button" class="btn btn-sm btn-danger" onclick="window.IWApp.openFlagModal(${r.id})">
                ${escapeHtml(t("btnFlagIncorrect"))}
              </button>
            </div>
          </article>
        `;
      })
      .join("");
  }

  async function fetchSolutions() {
    const params = new URLSearchParams();
    const q = document.getElementById("sol-search")?.value?.trim();
    const cat = document.getElementById("sol-category")?.value;
    const venue = document.getElementById("sol-venue")?.value;
    const effort = document.getElementById("sol-effort")?.value;

    if (q) params.set("q", q);
    if (cat) params.set("category", cat);
    if (venue) params.set("venue_type", venue);
    if (effort) params.set("effort_level", effort);

    const res = await fetch(`/api/solutions?${params.toString()}`);
    state.solutions = await res.json();
    renderSolutions();
  }

  function renderSolutions() {
    const grid = document.getElementById("solutions-grid");
    if (!grid) return;

    if (!state.solutions.length) {
      grid.innerHTML = `<div class="empty-state" style="grid-column:1/-1;">${escapeHtml(t("solEmpty"))}</div>`;
      return;
    }

    grid.innerHTML = state.solutions
      .map((s) => {
        const title = pickLocalized(s, "title");
        const summary = pickLocalized(s, "summary");
        const steps = s[`steps_${state.lang}`] || s.steps_ky || [];
        const ctx = pickLocalized(s, "local_context");
        return `
          <article class="solution-card">
            <div class="badge-row">
              <span class="badge badge-cat">${escapeHtml(categoryLabel(s.category))}</span>
              <span class="badge badge-open">${escapeHtml(venueLabel(s.venue_type))}</span>
              <span class="badge badge-progress">${escapeHtml(effortLabel(s.effort_level))}</span>
            </div>
            <h3>${escapeHtml(title)}</h3>
            <p class="report-desc">${escapeHtml(summary)}</p>
            <div>
              <strong style="font-size:12.5px;color:#38bdf8;">${escapeHtml(t("solStepsHeading"))}:</strong>
              <ul class="solution-steps">
                ${steps.map((st) => `<li>${escapeHtml(st)}</li>`).join("")}
              </ul>
            </div>
            ${
              ctx
                ? `<div class="local-tip"><strong>${escapeHtml(t("solLocalContext"))}:</strong> ${escapeHtml(ctx)}</div>`
                : ""
            }
            <div style="margin-top:auto;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;padding-top:6px;">
              <span style="font-size:11.5px;color:#7c8fb8;">${escapeHtml(s.standards_ref)}</span>
              <button type="button" class="btn btn-sm btn-ghost" onclick="window.IWApp.askAiForSolution('${escapeHtml(s.slug)}')">
                ${escapeHtml(t("btnAskAiAbout"))}
              </button>
            </div>
          </article>
        `;
      })
      .join("");
  }

  async function fetchDashboard() {
    const res = await fetch("/api/dashboard");
    state.dashboard = await res.json();
    renderDashboard();
  }

  function renderBarList(containerId, items, showVerified = false) {
    const el = document.getElementById(containerId);
    if (!el) return;
    const maxVal = Math.max(1, ...items.map((x) => x.total));
    el.innerHTML = items
      .map((item) => {
        const pct = item.total > 0 ? Math.max(6, Math.round((item.total / maxVal) * 100)) : 0;
        const label = pickLocalized(item);
        const rightText = showVerified
          ? `${item.total} (${t("verVerified")}: ${item.verified})`
          : String(item.total);
        return `
          <div class="bar-row">
            <div class="bar-head">
              <span>${escapeHtml(label)}</span>
              <strong>${escapeHtml(rightText)}</strong>
            </div>
            <div class="bar-track" role="progressbar" aria-valuenow="${item.total}" aria-valuemin="0" aria-valuemax="${maxVal}">
              <div class="bar-fill" style="width:${pct}%"></div>
            </div>
          </div>
        `;
      })
      .join("");
  }

  function renderDashboard() {
    if (!state.dashboard) return;
    const s = state.dashboard.summary;

    const setText = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = String(val);
    };

    // Hero live stats
    setText("hero-stat-published", s.total_published);
    setText("hero-stat-verified", s.verified);
    setText("hero-stat-regions", state.dashboard.by_region.length);
    setText("hero-stat-solutions", s.solutions_count);

    // Dashboard KPIs
    setText("kpi-published", s.total_published);
    setText("kpi-pending", s.pending_review);
    setText("kpi-verified-ratio", `${s.verified} / ${s.unverified}`);
    setText("kpi-resolved", s.resolved);
    setText("kpi-flags", s.open_flags);

    renderBarList("chart-regions", state.dashboard.by_region, true);
    renderBarList("chart-categories", state.dashboard.by_category, false);
    renderBarList("chart-barriers", state.dashboard.by_barrier, false);
  }

  function renderPrivacyCharter() {
    const grid = document.getElementById("privacy-grid");
    if (!grid) return;
    const items = t("privacyItems") || [];
    grid.innerHTML = items
      .map(
        (item) => `
        <article class="privacy-card">
          <h3>${escapeHtml(item.title)}</h3>
          <p>${escapeHtml(item.body)}</p>
        </article>
      `
      )
      .join("");
  }

  function renderAiSampleChips() {
    const wrap = document.getElementById("ai-sample-chips");
    if (!wrap) return;
    const samples = t("aiSamples") || [];
    wrap.innerHTML = samples
      .map(
        (q) =>
          `<button type="button" class="prompt-chip" data-sample="${escapeHtml(q)}">${escapeHtml(q)}</button>`
      )
      .join("");
    wrap.querySelectorAll(".prompt-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        const input = document.getElementById("ai-question");
        if (input) {
          input.value = btn.getAttribute("data-sample") || "";
          input.focus();
        }
      });
    });
  }

  async function handleReportSubmit(e) {
    e.preventDefault();
    const form = e.target;
    const statusBox = document.getElementById("report-feedback");
    const btn = document.getElementById("btn-submit-report");

    const fileInput = document.getElementById("report-image");
    const photoPerm = document.getElementById("report-photo-permission");
    if (fileInput?.files?.length && !photoPerm?.checked) {
      statusBox.className = "alert-box alert-error";
      statusBox.textContent = t("checkPhotoPermission");
      statusBox.classList.remove("hidden");
      return;
    }

    const fd = new FormData(form);
    fd.set("language", state.lang);
    fd.set("no_personal_info_confirmed", document.getElementById("report-no-pii").checked ? "true" : "false");
    fd.set("photo_permission", photoPerm.checked ? "true" : "false");

    btn.disabled = true;
    btn.textContent = t("submittingReport");
    statusBox.classList.add("hidden");

    try {
      const res = await fetch("/api/reports", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Failed to submit report.");
      }

      const msg = data[`message_${state.lang}`] || data.message_ky;
      statusBox.className = "alert-box alert-success";
      statusBox.innerHTML = `<strong>${escapeHtml(data.reference_code)}</strong> — ${escapeHtml(msg)}`;
      statusBox.classList.remove("hidden");

      // Preserve selected region coords after reset
      const selectedRegion = document.getElementById("report-region").value;
      form.reset();
      document.getElementById("report-region").value = selectedRegion;
      const reg = state.meta?.regions?.find((x) => x.id === selectedRegion);
      if (reg) {
        document.getElementById("report-lat").value = reg.lat;
        document.getElementById("report-lng").value = reg.lng;
      }
      document.getElementById("track-code-input").value = data.reference_code;
      await fetchDashboard();
    } catch (err) {
      statusBox.className = "alert-box alert-error";
      statusBox.textContent = err.message;
      statusBox.classList.remove("hidden");
    } finally {
      btn.disabled = false;
      btn.textContent = t("btnSubmitReport");
    }
  }

  async function handleTrackCode(e) {
    e.preventDefault();
    const code = document.getElementById("track-code-input").value.trim();
    const out = document.getElementById("track-result");
    if (!code) return;

    const res = await fetch(`/api/reports/track/${encodeURIComponent(code)}`);
    if (!res.ok) {
      out.className = "alert-box alert-error";
      out.textContent = t("trackNotFound");
      out.classList.remove("hidden");
      return;
    }
    const data = await res.json();
    out.className = "alert-box alert-info";
    out.innerHTML = `
      <strong>${escapeHtml(data.reference_code)}</strong> • ${escapeHtml(regionLabel(data.region_id))}<br/>
      <span class="badge badge-open">${escapeHtml(modStatusLabel(data.moderation_status))}</span>
      <span class="badge ${data.verification_status === "verified" ? "badge-verified" : "badge-unverified"}">
        ${escapeHtml(data.verification_status === "verified" ? t("verVerified") : t("verUnverified"))}
      </span>
      <span class="badge badge-progress">${escapeHtml(statusLabel(data.report_status))}</span>
    `;
    out.classList.remove("hidden");
  }

  async function handleAssistantSubmit(e) {
    e.preventDefault();
    const qEl = document.getElementById("ai-question");
    const question = qEl.value.trim();
    if (question.length < 3) return;

    const btn = document.getElementById("btn-ask-ai");
    const answerEl = document.getElementById("ai-answer-text");
    const metaEl = document.getElementById("ai-response-meta");
    const matchedEl = document.getElementById("ai-matched-solutions");
    const disclaimerEl = document.getElementById("ai-disclaimer");

    btn.disabled = true;
    btn.textContent = t("aiThinking");
    answerEl.textContent = t("aiThinking");

    try {
      const res = await fetch("/api/assistant/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question,
          language: state.lang,
          category: document.getElementById("ai-category").value || null,
          venue_type: document.getElementById("ai-venue").value || null,
          region_id: document.getElementById("ai-region").value || null,
          simple_kyrgyz: document.getElementById("ai-simple-ky").checked,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Assistant request failed.");

      metaEl.innerHTML = `<span class="badge ${
        data.mode === "gemini_langchain" ? "badge-verified" : "badge-unverified"
      }">${escapeHtml(data.mode === "gemini_langchain" ? t("aiStatusGemini") : t("aiStatusLocal"))} • ${escapeHtml(data.model)}</span>`;
      answerEl.textContent = data.answer;
      disclaimerEl.textContent = data.disclaimer;

      if (data.matched_solutions?.length) {
        matchedEl.innerHTML = `
          <div style="font-size:12.5px;font-weight:700;color:#38bdf8;margin-bottom:8px;">${escapeHtml(t("aiMatchedSolutions"))}</div>
          <div style="display:flex;flex-wrap:wrap;gap:8px;">
            ${data.matched_solutions
              .map(
                (s) =>
                  `<a href="#solutions" class="badge badge-cat" style="text-decoration:none;padding:6px 11px;">${escapeHtml(pickLocalized(s, "title"))}</a>`
              )
              .join("")}
          </div>
        `;
      } else {
        matchedEl.innerHTML = "";
      }
    } catch (err) {
      answerEl.textContent = err.message;
    } finally {
      btn.disabled = false;
      btn.textContent = t("aiBtnAsk");
    }
  }

  // Flag incorrect information modal
  function openFlagModal(reportId) {
    state.activeFlagReportId = reportId;
    const modal = document.getElementById("flag-modal");
    const feedback = document.getElementById("flag-feedback");
    feedback.classList.add("hidden");
    document.getElementById("flag-details").value = "";
    modal.classList.remove("hidden");
  }

  function closeFlagModal() {
    document.getElementById("flag-modal").classList.add("hidden");
    state.activeFlagReportId = null;
  }

  async function handleFlagSubmit(e) {
    e.preventDefault();
    if (!state.activeFlagReportId) return;
    const feedback = document.getElementById("flag-feedback");
    const reason = document.getElementById("flag-reason").value;
    const details = document.getElementById("flag-details").value.trim();

    const res = await fetch(`/api/reports/${state.activeFlagReportId}/flags`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reason, details }),
    });
    if (res.ok) {
      feedback.className = "alert-box alert-success";
      feedback.textContent = t("flagSuccess");
      feedback.classList.remove("hidden");
      await fetchDashboard();
      setTimeout(closeFlagModal, 1200);
    } else {
      const err = await res.json();
      feedback.className = "alert-box alert-error";
      feedback.textContent = err.detail || "Error";
      feedback.classList.remove("hidden");
    }
  }

  // Moderation Modal
  function openModModal() {
    document.getElementById("mod-modal").classList.remove("hidden");
    if (state.moderatorPassword) {
      loadModerationData();
    }
  }

  function closeModModal() {
    document.getElementById("mod-modal").classList.add("hidden");
  }

  async function handleModLogin(e) {
    e.preventDefault();
    const pwd = document.getElementById("mod-password-input").value;
    const errBox = document.getElementById("mod-auth-error");
    errBox.classList.add("hidden");

    const res = await fetch("/api/moderation/verify", {
      method: "POST",
      headers: { "X-Moderator-Password": pwd },
    });
    if (!res.ok) {
      errBox.textContent = t("modAuthError");
      errBox.classList.remove("hidden");
      return;
    }
    state.moderatorPassword = pwd;
    document.getElementById("mod-login-view").classList.add("hidden");
    document.getElementById("mod-queue-view").classList.remove("hidden");
    await loadModerationData();
  }

  function logoutModerator() {
    state.moderatorPassword = "";
    document.getElementById("mod-password-input").value = "";
    document.getElementById("mod-queue-view").classList.add("hidden");
    document.getElementById("mod-login-view").classList.remove("hidden");
  }

  async function loadProtectedPreview(imgEl, url) {
    try {
      const res = await fetch(url, {
        headers: { "X-Moderator-Password": state.moderatorPassword },
      });
      if (!res.ok) return;
      const blob = await res.blob();
      imgEl.src = URL.createObjectURL(blob);
      imgEl.classList.remove("hidden");
    } catch (_err) {
      // ignore preview error
    }
  }

  async function loadModerationData() {
    const headers = { "X-Moderator-Password": state.moderatorPassword };
    const [repRes, flagRes] = await Promise.all([
      fetch("/api/moderation/reports", { headers }),
      fetch("/api/moderation/flags?status=open", { headers }),
    ]);

    const reports = repRes.ok ? await repRes.json() : [];
    const flags = flagRes.ok ? await flagRes.json() : [];

    const repList = document.getElementById("mod-reports-list");
    if (!reports.length) {
      repList.innerHTML = `<div class="empty-state">${escapeHtml(t("modNoReports"))}</div>`;
    } else {
      repList.innerHTML = reports
        .map(
          (r) => `
          <div class="mod-item">
            <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;">
              <strong>${escapeHtml(r.reference_code)} • ${escapeHtml(r.place_name)}</strong>
              <div>
                <span class="badge badge-open">${escapeHtml(modStatusLabel(r.moderation_status))}</span>
                <span class="badge ${r.verification_status === "verified" ? "badge-verified" : "badge-unverified"}">
                  ${escapeHtml(r.verification_status === "verified" ? t("verVerified") : t("verUnverified"))}
                </span>
                <span class="badge badge-progress">${escapeHtml(statusLabel(r.report_status))}</span>
              </div>
            </div>
            <div class="report-meta" style="margin-top:4px;">
              ${escapeHtml(regionLabel(r.region_id))} • ${escapeHtml(categoryLabel(r.category))} • ${escapeHtml(barrierLabel(r.barrier_type))}
            </div>
            <p class="report-desc">${escapeHtml(r.description)}</p>
            ${
              r.image_url
                ? `<img class="report-thumb hidden mod-protected-img" data-url="${escapeHtml(r.image_url)}" alt="Submitted barrier preview" />`
                : ""
            }
            <div class="mod-actions">
              <button type="button" class="btn btn-sm btn-success" onclick="window.IWApp.moderateReport(${r.id}, 'published', 'verified', 'open', true, false)">
                ${escapeHtml(t("modPublishVerified"))}
              </button>
              <button type="button" class="btn btn-sm btn-secondary" onclick="window.IWApp.moderateReport(${r.id}, 'published', 'unverified', 'open', true, false)">
                ${escapeHtml(t("modPublishUnverified"))}
              </button>
              <button type="button" class="btn btn-sm btn-ghost" onclick="window.IWApp.moderateReport(${r.id}, 'published', '${r.verification_status}', 'resolved', true, false)">
                ${escapeHtml(t("modMarkResolved"))}
              </button>
              <button type="button" class="btn btn-sm btn-danger" onclick="window.IWApp.moderateReport(${r.id}, 'hidden', '${r.verification_status}', '${r.report_status}', false, false)">
                ${escapeHtml(t("modHide"))}
              </button>
              <button type="button" class="btn btn-sm btn-danger" onclick="window.IWApp.moderateReport(${r.id}, 'rejected', 'unverified', 'open', false, false)">
                ${escapeHtml(t("modReject"))}
              </button>
              ${
                r.image_url
                  ? `<button type="button" class="btn btn-sm btn-danger" onclick="window.IWApp.moderateReport(${r.id}, '${r.moderation_status}', '${r.verification_status}', '${r.report_status}', false, true)">${escapeHtml(t("modStripPhoto"))}</button>`
                  : ""
              }
            </div>
          </div>
        `
        )
        .join("");

      repList.querySelectorAll(".mod-protected-img").forEach((img) => {
        loadProtectedPreview(img, img.getAttribute("data-url"));
      });
    }

    const flagList = document.getElementById("mod-flags-list");
    if (!flags.length) {
      flagList.innerHTML = `<div class="empty-state">${escapeHtml(t("modNoFlags"))}</div>`;
    } else {
      flagList.innerHTML = flags
        .map(
          (f) => `
          <div class="mod-item">
            <strong>${escapeHtml(f.report_reference_code)} • ${escapeHtml(f.report_place_name)}</strong>
            <div class="report-meta">${escapeHtml(flagReasonLabel(f.reason))}</div>
            <p class="report-desc">${escapeHtml(f.details || "—")}</p>
            <div class="mod-actions">
              <button type="button" class="btn btn-sm btn-success" onclick="window.IWApp.resolveFlag(${f.id}, 'resolved')">${escapeHtml(t("modResolveFlag"))}</button>
              <button type="button" class="btn btn-sm btn-secondary" onclick="window.IWApp.resolveFlag(${f.id}, 'dismissed')">${escapeHtml(t("modDismissFlag"))}</button>
            </div>
          </div>
        `
        )
        .join("");
    }
  }

  async function moderateReport(id, modStatus, verStatus, repStatus, photoApproved, stripPhoto) {
    const res = await fetch(`/api/moderation/reports/${id}`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        "X-Moderator-Password": state.moderatorPassword,
      },
      body: JSON.stringify({
        moderation_status: modStatus,
        verification_status: verStatus,
        report_status: repStatus,
        photo_approved: photoApproved,
        strip_photo: stripPhoto,
      }),
    });
    if (res.ok) {
      await Promise.all([loadModerationData(), fetchReports(), fetchDashboard()]);
    }
  }

  async function resolveFlag(flagId, status) {
    const res = await fetch(`/api/moderation/flags/${flagId}`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        "X-Moderator-Password": state.moderatorPassword,
      },
      body: JSON.stringify({ status }),
    });
    if (res.ok) {
      await Promise.all([loadModerationData(), fetchDashboard()]);
    }
  }

  function askAiForReport(reportId) {
    const report = state.reports.find((r) => r.id === reportId);
    if (!report) return;
    const qInput = document.getElementById("ai-question");
    const catEl = document.getElementById("ai-category");
    const regEl = document.getElementById("ai-region");
    if (catEl) catEl.value = report.category;
    if (regEl) regEl.value = report.region_id;
    if (qInput) {
      qInput.value = `${report.place_name} (${regionLabel(report.region_id)}) — ${barrierLabel(report.barrier_type)}: ${report.description}`;
    }
    document.getElementById("assistant")?.scrollIntoView({ behavior: "smooth" });
    qInput?.focus();
  }

  function askAiForSolution(slug) {
    const sol = state.solutions.find((s) => s.slug === slug);
    if (!sol) return;
    const qInput = document.getElementById("ai-question");
    document.getElementById("ai-category").value = sol.category;
    document.getElementById("ai-venue").value = sol.venue_type;
    qInput.value = pickLocalized(sol, "title");
    document.getElementById("assistant")?.scrollIntoView({ behavior: "smooth" });
    qInput.focus();
  }

  function focusReportOnMap(reportId) {
    const report = state.reports.find((r) => r.id === reportId);
    if (report) {
      window.IWMap?.focusReport(report);
    }
  }

  function bindEvents() {
    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.lang = btn.dataset.lang;
        localStorage.setItem("iw_lang", state.lang);
        applyStaticTranslations();
      });
    });

    document.getElementById("toggle-motion")?.addEventListener("click", (e) => {
      document.body.classList.toggle("reduce-motion");
      e.currentTarget.classList.toggle("active");
    });

    document.getElementById("toggle-contrast")?.addEventListener("click", (e) => {
      document.body.classList.toggle("high-contrast");
      e.currentTarget.classList.toggle("active");
    });

    ["filter-region", "filter-category", "filter-verification", "filter-status"].forEach((id) => {
      document.getElementById(id)?.addEventListener("change", () => {
        if (id === "filter-region") {
          const rId = document.getElementById("filter-region").value;
          const reg = state.meta?.regions?.find((x) => x.id === rId);
          window.IWMap?.focusRegion(reg || null);
        }
        fetchReports();
      });
    });

    document.getElementById("btn-filter-reset")?.addEventListener("click", () => {
      ["filter-region", "filter-category", "filter-verification", "filter-status"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.value = "";
      });
      window.IWMap?.focusRegion(null);
      fetchReports();
    });

    document.getElementById("btn-map-theme")?.addEventListener("click", () => {
      window.IWMap?.toggleDarkTiles();
    });

    document.getElementById("report-region")?.addEventListener("change", (e) => {
      const reg = state.meta?.regions?.find((x) => x.id === e.target.value);
      if (reg) {
        document.getElementById("report-lat").value = reg.lat;
        document.getElementById("report-lng").value = reg.lng;
        window.IWMap?.setPickPin(reg.lat, reg.lng);
      }
    });

    document.getElementById("btn-pick-coords")?.addEventListener("click", () => {
      window.IWMap?.setPickMode(true);
      document.getElementById("map")?.scrollIntoView({ behavior: "smooth" });
    });

    document.getElementById("btn-cancel-pick")?.addEventListener("click", () => {
      window.IWMap?.setPickMode(false);
    });

    document.getElementById("report-form")?.addEventListener("submit", handleReportSubmit);
    document.getElementById("track-form")?.addEventListener("submit", handleTrackCode);
    document.getElementById("ai-form")?.addEventListener("submit", handleAssistantSubmit);

    ["sol-category", "sol-venue", "sol-effort"].forEach((id) => {
      document.getElementById(id)?.addEventListener("change", fetchSolutions);
    });
    let searchTimer = null;
    document.getElementById("sol-search")?.addEventListener("input", () => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(fetchSolutions, 220);
    });

    document.getElementById("btn-refresh-dash")?.addEventListener("click", fetchDashboard);
    document.getElementById("flag-form")?.addEventListener("submit", handleFlagSubmit);
    document.getElementById("btn-close-flag")?.addEventListener("click", closeFlagModal);

    document.getElementById("btn-open-mod")?.addEventListener("click", openModModal);
    document.getElementById("btn-open-mod-footer")?.addEventListener("click", openModModal);
    document.getElementById("btn-close-mod")?.addEventListener("click", closeModModal);
    document.getElementById("mod-login-form")?.addEventListener("submit", handleModLogin);
    document.getElementById("btn-mod-logout")?.addEventListener("click", logoutModerator);

    document.getElementById("tab-mod-reports")?.addEventListener("click", () => {
      document.getElementById("mod-reports-list").classList.remove("hidden");
      document.getElementById("mod-flags-list").classList.add("hidden");
    });
    document.getElementById("tab-mod-flags")?.addEventListener("click", () => {
      document.getElementById("mod-reports-list").classList.add("hidden");
      document.getElementById("mod-flags-list").classList.remove("hidden");
    });
  }

  window.IWApp = {
    openFlagModal,
    askAiForReport,
    askAiForSolution,
    focusReportOnMap,
    moderateReport,
    resolveFlag,
  };

  async function init() {
    bindEvents();
    window.initInvisibleWorldGlobe?.();
    window.IWMap?.initMap((lat, lng) => {
      document.getElementById("report-lat").value = lat;
      document.getElementById("report-lng").value = lng;
      document.getElementById("report")?.scrollIntoView({ behavior: "smooth" });
    });

    await fetchMeta();
    applyStaticTranslations();
    await Promise.all([fetchReports(), fetchSolutions(), fetchDashboard()]);
  }

  document.addEventListener("DOMContentLoaded", init);
})();
