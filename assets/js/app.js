/**
 * GTA V: Critics vs. Players Timeline Web App
 * Interactive Chart.js Controller with Dynamic Year/Month Zoom & Scrubber
 */

document.addEventListener("DOMContentLoaded", () => {
  if (!window.GTA_DATA) {
    console.error("GTA_DATA not loaded");
    return;
  }

  const data = window.GTA_DATA;
  const fullTimeline = data.timeline;
  let activeTimeline = [...fullTimeline];
  let chart = null;
  let scatterChart = null;

  // View state
  let showRolling = true;
  let showRaw = true;
  let showCriticScore = true;
  let showCriticBench = true;
  let showVolume = true;

  // DOM Elements
  const ctx = document.getElementById("timelineChart").getContext("2d");
  const zoomYearSelect = document.getElementById("zoom-year");
  const zoomMonthSelect = document.getElementById("zoom-month");
  const btnResetZoom = document.getElementById("btn-reset-zoom");

  const inspectorMonth = document.getElementById("inspector-month");
  const inspectorTitle = document.getElementById("inspector-title");
  const inspectorDesc = document.getElementById("inspector-desc");
  const inspectorTag = document.getElementById("inspector-tag");
  const valPlayerScore = document.getElementById("val-player-score");
  const valPlayerVolume = document.getElementById("val-player-volume");
  const valCriticScore = document.getElementById("val-critic-score");
  const valCriticCount = document.getElementById("val-critic-count");

  // Docked Interactive Hover Card Elements
  const dockActiveDate = document.getElementById("dock-active-date");
  const valPlayerBadge = document.getElementById("val-player-badge");
  const valPlayerRolling = document.getElementById("val-player-rolling");
  const valPlayerBar = document.getElementById("val-player-bar");
  const valCriticBar = document.getElementById("val-critic-bar");
  const valCriticGap = document.getElementById("val-critic-gap");
  const dockQuoteText = document.getElementById("dock-quote-text");
  const dockQuoteAuthor = document.getElementById("dock-quote-author");

  // Floating Attached Plot Hover Card Elements
  const chartCanvasContainer = document.getElementById("chart-canvas-container");
  const plotHoverCard = document.getElementById("plot-hover-card");
  const phMonth = document.getElementById("ph-month");
  const phTag = document.getElementById("ph-tag");
  const phTitle = document.getElementById("ph-title");
  const phDesc = document.getElementById("ph-desc");
  const phPlayerScore = document.getElementById("ph-player-score");
  const phPlayerBadge = document.getElementById("ph-player-badge");
  const phPlayerBar = document.getElementById("ph-player-bar");
  const phPlayerVol = document.getElementById("ph-player-vol");
  const phPlayerRoll = document.getElementById("ph-player-roll");
  const phCriticScore = document.getElementById("ph-critic-score");
  const phCriticCount = document.getElementById("ph-critic-count");
  const phCriticBar = document.getElementById("ph-critic-bar");
  const phCriticGap = document.getElementById("ph-critic-gap");
  const phQuote = document.getElementById("ph-quote");
  const phAuthor = document.getElementById("ph-author");

  // Consensus Card Elements
  const csTimeframe = document.getElementById("cs-timeframe");
  const csTitle = document.getElementById("cs-title");
  const csHeadline = document.getElementById("cs-headline");
  const csVerdict = document.getElementById("cs-verdict");
  const csVerdictDot = document.getElementById("cs-verdict-dot");
  const csCritic = document.getElementById("cs-critic");
  const csSummary = document.getElementById("cs-summary");
  const csPraises = document.getElementById("cs-praises");
  const csComplaints = document.getElementById("cs-complaints");
  const csQuote = document.getElementById("cs-quote");
  const csQuoteAuthor = document.getElementById("cs-quote-author");
  const csReviewsGrid = document.getElementById("cs-reviews-grid");
  const csReviewCountBadge = document.getElementById("cs-review-count-badge");
  const csReviewSourceTag = document.getElementById("cs-review-source-tag");

  function escapeHtml(str) {
    if (!str) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  const monthNames = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
  ];

  // Dynamically populate the Month / Range dropdown based on selected year
  function populateMonthDropdown(selectedYear) {
    zoomMonthSelect.innerHTML = "";

    if (selectedYear === "all") {
      zoomMonthSelect.innerHTML = `
        <option value="all">Full 13-Year Timeline (All Months)</option>
        <option value="launch">Launch Era ('13–'16)</option>
        <option value="golden">Golden Era ('17–'20)</option>
        <option value="modern">Modern Era ('21–'26)</option>
        <optgroup label="Key Milestone Months">
          <option value="2013-09">Sep 2013: Original Console Launch</option>
          <option value="2014-11">Nov 2014: PS4/XB1 Next-Gen</option>
          <option value="2015-04">Apr 2015: Steam PC Launch</option>
          <option value="2017-06">Jun 2017: OpenIV Cease & Desist (19%)</option>
          <option value="2017-12">Dec 2017: The Doomsday Heist</option>
          <option value="2019-07">Jul 2019: The Diamond Casino</option>
          <option value="2020-05">May 2020: Epic Games Free Surge (84k)</option>
          <option value="2020-12">Dec 2020: The Cayo Perico Heist</option>
          <option value="2022-03">Mar 2022: PS5/XSX Expanded Edition</option>
          <option value="2023-12">Dec 2023: GTA VI Official Trailer</option>
        </optgroup>
      `;
    } else {
      const yrNum = parseInt(selectedYear, 10);
      const yearRecords = fullTimeline.filter(d => d.yr === yrNum);

      let html = `
        <option value="all">Entire Year ${selectedYear} (All Months)</option>
        <optgroup label="Quarterly Views">
          <option value="q1">Q1 (Jan – Mar ${selectedYear})</option>
          <option value="q2">Q2 (Apr – Jun ${selectedYear})</option>
          <option value="q3">Q3 (Jul – Sep ${selectedYear})</option>
          <option value="q4">Q4 (Oct – Dec ${selectedYear})</option>
        </optgroup>
        <optgroup label="Specific Months (${selectedYear})">
      `;

      yearRecords.forEach(d => {
        const mNum = parseInt(d.m.split("-")[1], 10);
        const mName = monthNames[mNum - 1];
        const eventSuffix = d.event ? ` — ★ ${d.event}` : "";
        html += `<option value="${d.m}">${mName} (${d.m})${eventSuffix}</option>`;
      });

      html += `</optgroup>`;
      zoomMonthSelect.innerHTML = html;
    }
  }

  // Apply Year and Month / Range filtering to the timeline
  function applyZoomFilter(preferFocusDate = null) {
    const selectedYear = zoomYearSelect.value;
    const selectedMonth = zoomMonthSelect.value;
    let focusDate = preferFocusDate;

    if (selectedYear === "all") {
      if (selectedMonth === "all") {
        activeTimeline = [...fullTimeline];
      } else if (selectedMonth === "launch") {
        activeTimeline = fullTimeline.filter(d => d.yr >= 2013 && d.yr <= 2016);
      } else if (selectedMonth === "golden") {
        activeTimeline = fullTimeline.filter(d => d.yr >= 2017 && d.yr <= 2020);
      } else if (selectedMonth === "modern") {
        activeTimeline = fullTimeline.filter(d => d.yr >= 2021);
      } else if (selectedMonth.includes("-")) {
        // A specific milestone month chosen from optgroup (e.g. 2017-06)
        // Provide contextual 5-month window around the event
        focusDate = selectedMonth;
        const targetIdx = fullTimeline.findIndex(d => d.m === selectedMonth);
        if (targetIdx !== -1) {
          const start = Math.max(0, targetIdx - 3);
          const end = Math.min(fullTimeline.length, targetIdx + 4);
          activeTimeline = fullTimeline.slice(start, end);
        }
      }
    } else {
      const yrNum = parseInt(selectedYear, 10);
      const yearRecords = fullTimeline.filter(d => d.yr === yrNum);

      if (selectedMonth === "all") {
        activeTimeline = yearRecords;
      } else if (selectedMonth === "q1") {
        activeTimeline = yearRecords.filter(d => ["01", "02", "03"].includes(d.m.split("-")[1]));
      } else if (selectedMonth === "q2") {
        activeTimeline = yearRecords.filter(d => ["04", "05", "06"].includes(d.m.split("-")[1]));
      } else if (selectedMonth === "q3") {
        activeTimeline = yearRecords.filter(d => ["07", "08", "09"].includes(d.m.split("-")[1]));
      } else if (selectedMonth === "q4") {
        activeTimeline = yearRecords.filter(d => ["10", "11", "12"].includes(d.m.split("-")[1]));
      } else if (selectedMonth.includes("-")) {
        // Specific individual month selected (e.g. 2017-06)
        // Show 5-month window centered on this month for a clear line trajectory
        focusDate = selectedMonth;
        const targetIdx = fullTimeline.findIndex(d => d.m === selectedMonth);
        if (targetIdx !== -1) {
          const start = Math.max(0, targetIdx - 2);
          const end = Math.min(fullTimeline.length, targetIdx + 3);
          activeTimeline = fullTimeline.slice(start, end);
        }
      }
    }

    updateChart();

    // Focus inspector on target month or center month
    if (focusDate) {
      const idx = activeTimeline.findIndex(d => d.m === focusDate);
      if (idx !== -1) {
        updateInspectorWithIndex(idx);
      }
    } else if (activeTimeline.length > 0) {
      const midIdx = Math.floor(activeTimeline.length / 2);
      updateInspectorWithIndex(midIdx);
    }

    // Synchronize the Consensus & Enjoyment Observatory Card
    updateConsensusCard(selectedYear, selectedMonth);
  }

  // Update the Consensus & Enjoyment Observatory Card
  function updateConsensusCard(selectedYear, selectedMonth) {
    if (!data.consensus) return;

    let key = "all";
    if (selectedMonth && data.consensus[selectedMonth]) {
      key = selectedMonth;
    } else if (selectedYear !== "all" && data.consensus[selectedYear]) {
      key = selectedYear;
    } else if (selectedYear === "all" && selectedMonth && data.consensus[selectedMonth]) {
      key = selectedMonth;
    } else if (selectedYear === "all") {
      key = "all";
    }

    let info = data.consensus[key];

    // If custom quarter or unmapped month, compute dynamically from activeTimeline
    if (!info && activeTimeline.length > 0) {
      const totalReviews = activeTimeline.reduce((sum, d) => sum + d.p_cnt, 0);
      const posReviews = activeTimeline.reduce((sum, d) => sum + (d.p_cnt * (d.p_pct || 0) / 100), 0);
      const approval = totalReviews > 0 ? (posReviews / totalReviews) * 100 : 85;
      const scoredCritics = activeTimeline.filter(d => d.c_avg !== null);
      const avgCritic = scoredCritics.length > 0
        ? (scoredCritics.reduce((s, d) => s + d.c_avg, 0) / scoredCritics.length).toFixed(1)
        : (activeTimeline[0].c_cum ? activeTimeline[0].c_cum.toFixed(1) : "92.0");

      let vColor = "emerald";
      let vText = "Overwhelmingly Positive";
      if (approval < 50) { vColor = "red"; vText = "Severe Review Bomb Anomaly"; }
      else if (approval < 70) { vColor = "amber"; vText = "Mixed / Contentious Sentiment"; }
      else if (approval < 80) { vColor = "blue"; vText = "Mostly Positive"; }
      else if (approval < 90) { vColor = "green"; vText = "Very Positive"; }

      const parentInfo = data.consensus[selectedYear] || data.consensus["all"];
      info = {
        title: `${selectedYear !== "all" ? "Year " + selectedYear : ""} Custom View (${activeTimeline[0].m} → ${activeTimeline[activeTimeline.length - 1].m})`,
        headline: `Period analysis covering ${totalReviews.toLocaleString()} verified Steam reviews across ${activeTimeline.length} months.`,
        verdict: vText,
        verdict_badge: `${approval.toFixed(1)}% Positive (${totalReviews.toLocaleString()} reviews)`,
        verdict_color: vColor,
        critic_consensus: `${avgCritic} / 100`,
        summary: `During this timeframe, player sentiment averaged ${approval.toFixed(1)}% positive across ${totalReviews.toLocaleString()} verified Steam reviews. Overall community reception was ${vText.toLowerCase()}, reflecting the game balance and player sentiment in Los Santos.`,
        praises: parentInfo ? parentInfo.praises : [],
        complaints: parentInfo ? parentInfo.complaints : [],
        quote: parentInfo ? parentInfo.quote : "GTA V continues to set the standard for living open-world games.",
        quote_author: parentInfo ? parentInfo.quote_author : "Steam Player Review",
      };
    }

    if (!info) return;

    // Timeframe subtitle
    if (csTimeframe) {
      if (selectedMonth && selectedMonth.includes("-")) {
        const mParts = selectedMonth.split("-");
        const mIdx = parseInt(mParts[1], 10) - 1;
        const mLabel = monthNames[mIdx] + " " + mParts[0];
        csTimeframe.textContent = `${mLabel} (Selected Month Focus)`;
      } else if (selectedYear !== "all" && selectedMonth === "all") {
        csTimeframe.textContent = `Year ${selectedYear} (Full 12-Month Timeline)`;
      } else if (selectedMonth && ["launch", "golden", "modern"].includes(selectedMonth)) {
        const eraLabels = {
          launch: "Launch Era (2013–2016)",
          golden: "Golden Era (2017–2020)",
          modern: "Modern Era (2021–2026)"
        };
        csTimeframe.textContent = eraLabels[selectedMonth];
      } else if (activeTimeline.length > 0) {
        csTimeframe.textContent = `${activeTimeline[0].m} → ${activeTimeline[activeTimeline.length - 1].m} (${activeTimeline.length} Months)`;
      } else {
        csTimeframe.textContent = "Selected Timeframe";
      }
    }

    if (csTitle) csTitle.textContent = info.title;
    if (csHeadline) csHeadline.textContent = info.headline;
    if (csVerdict) csVerdict.textContent = info.verdict_badge || info.verdict;
    if (csCritic) csCritic.textContent = info.critic_consensus;
    if (csSummary) csSummary.textContent = info.summary;

    // Color styling on badge dot & text
    const colorMap = {
      emerald: { text: "text-emerald-700", dot: "bg-emerald-600" },
      green: { text: "text-emerald-700", dot: "bg-emerald-600" },
      cyan: { text: "text-emerald-700", dot: "bg-emerald-600" },
      blue: { text: "text-sky-700", dot: "bg-sky-600" },
      amber: { text: "text-amber-800", dot: "bg-amber-600" },
      red: { text: "text-red-700", dot: "bg-red-600 animate-ping" },
    };
    const cObj = colorMap[info.verdict_color] || colorMap.emerald;

    if (csVerdict) {
      csVerdict.className = `text-xs font-bold ${cObj.text}`;
    }
    if (csVerdictDot) {
      csVerdictDot.className = `w-2 h-2 rounded-full ${cObj.dot}`;
    }

    // Praises list
    if (csPraises && info.praises) {
      csPraises.innerHTML = info.praises.map(p => `
        <li class="flex items-start gap-2">
          <span class="text-emerald-700 shrink-0 font-bold text-sm leading-tight">✓</span>
          <span class="leading-relaxed">${p}</span>
        </li>
      `).join("");
    }

    // Complaints list
    if (csComplaints && info.complaints) {
      csComplaints.innerHTML = info.complaints.map(c => `
        <li class="flex items-start gap-2">
          <span class="text-red-700 shrink-0 font-bold text-sm leading-tight">✕</span>
          <span class="leading-relaxed">${c}</span>
        </li>
      `).join("");
    }

    // Dynamic Real Reviews Feed for Selected Timeframe
    if (csReviewsGrid && data.period_reviews) {
      let rKey = "all";
      if (selectedMonth && data.period_reviews[selectedMonth]) {
        rKey = selectedMonth;
      } else if (selectedMonth && selectedMonth.includes("-") && data.period_reviews[selectedMonth.split("-")[0]]) {
        rKey = selectedMonth.split("-")[0];
      } else if (selectedYear !== "all" && data.period_reviews[selectedYear]) {
        rKey = selectedYear;
      } else if (selectedMonth && ["launch", "golden", "modern"].includes(selectedMonth) && data.period_reviews[selectedMonth]) {
        rKey = selectedMonth;
      }

      const reviews = data.period_reviews[rKey] || data.period_reviews["all"] || [];

      if (csReviewCountBadge) {
        csReviewCountBadge.textContent = `${reviews.length} Verified Reviews`;
      }
      if (csReviewSourceTag) {
        if (rKey === "2013" || rKey === "2014" || rKey.startsWith("2013-") || rKey.startsWith("2014-")) {
          csReviewSourceTag.textContent = "OpenCritic Media Reviews";
        } else if (reviews.some(r => r.type === "critic")) {
          csReviewSourceTag.textContent = "Steam & OpenCritic Reviews";
        } else {
          csReviewSourceTag.textContent = "Verified Steam Reviews";
        }
      }

      if (reviews.length === 0) {
        csReviewsGrid.innerHTML = `
          <div class="col-span-full py-8 text-center text-xs text-stone-500 bg-stone-50 rounded-xl border border-stone-200">
            No sampled reviews found for this specific timeframe.
          </div>
        `;
      } else {
        csReviewsGrid.innerHTML = reviews.map(r => {
          if (r.type === "critic") {
            return `
              <div class="hud-card rounded-xl p-3.5 border border-amber-300 hover:border-amber-500 shadow-sm transition flex flex-col justify-between gap-2.5 bg-white">
                <div class="space-y-1.5">
                  <div class="flex items-center justify-between gap-2">
                    <span class="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-amber-100 text-amber-900 border border-amber-300 flex items-center gap-1">
                      <span>★</span> Critic Score: ${r.score}
                    </span>
                    <span class="text-[10px] font-mono text-stone-500">${r.date}</span>
                  </div>
                  <div class="text-xs font-bold text-stone-900 flex items-center gap-1.5">
                    <span>${escapeHtml(r.author)}</span>
                  </div>
                  <div class="text-[11px] text-stone-500 font-mono">${escapeHtml(r.outlet || "")} ${r.platform ? "• " + escapeHtml(r.platform) : ""}</div>
                </div>
                <p class="text-xs text-stone-700 leading-relaxed italic bg-stone-50 p-2.5 rounded-lg border border-stone-200 font-sans">
                  "${escapeHtml(r.text)}"
                </p>
                <div class="flex items-center justify-between text-[10px] font-mono pt-1 border-t border-stone-200">
                  <span class="text-amber-800 font-bold flex items-center gap-1">💼 OpenCritic Journalist</span>
                  <span class="text-stone-500">Official Media Review</span>
                </div>
              </div>
            `;
          } else {
            const isPos = r.voted_up;
            const badgeClass = isPos
              ? "bg-emerald-100 text-emerald-800 border border-emerald-300"
              : "bg-red-100 text-red-800 border border-red-300";
            const badgeIcon = isPos ? "👍" : "👎";
            const badgeText = isPos ? "Recommended" : "Not Recommended";
            const borderStyle = isPos ? "border-stone-200 hover:border-emerald-400" : "border-red-300 hover:border-red-400 shadow-sm";
            const personaLabel = isPos ? "🟢 Verified Steam Citizen" : "🔴 Wanted / Community Protest";

            return `
              <div class="hud-card rounded-xl p-3.5 border ${borderStyle} transition flex flex-col justify-between gap-2.5 bg-white">
                <div class="space-y-1.5">
                  <div class="flex items-center justify-between gap-2">
                    <span class="text-[10px] font-mono font-bold px-2 py-0.5 rounded ${badgeClass} flex items-center gap-1">
                      <span>${badgeIcon}</span> ${badgeText}
                    </span>
                    <span class="text-[10px] font-mono text-stone-500">${r.date}</span>
                  </div>
                  <div class="flex items-center justify-between gap-2 text-xs">
                    <span class="font-bold text-stone-900">${escapeHtml(r.author || "Verified Steam Player")}</span>
                    <span class="text-[11px] font-mono text-amber-800 font-bold">${r.playtime != null ? r.playtime + " hrs on record" : ""}</span>
                  </div>
                </div>
                <p class="text-xs text-stone-700 leading-relaxed italic bg-stone-50 p-2.5 rounded-lg border border-stone-200 font-sans">
                  "${escapeHtml(r.text)}"
                </p>
                <div class="flex items-center justify-between text-[10px] font-mono pt-1 border-t border-stone-200">
                  <span class="${isPos ? 'text-emerald-700' : 'text-red-700'} font-bold">${personaLabel}</span>
                  <span class="text-stone-500">${r.helpful ? r.helpful.toLocaleString() + " found helpful" : "Verified Telemetry"}</span>
                </div>
              </div>
            `;
          }
        }).join("");
      }
    }

    if (csQuote) csQuote.textContent = `“${info.quote}”`;
    if (csQuoteAuthor) csQuoteAuthor.textContent = `— ${info.quote_author}`;
  }

  // Create datasets with dynamic point radii based on zoom level
  function getDatasets() {
    const labels = activeTimeline.map(d => d.m);
    const isZoomedIn = activeTimeline.length <= 15;

    // 1. Player Rolling Avg
    const playerRollingData = activeTimeline.map(d => d.p_roll);

    // 2. Player Monthly Raw %
    const playerRawData = activeTimeline.map(d => d.p_pct);

    // 3. Critic Cumulative Benchmark
    const criticBenchData = activeTimeline.map(d => d.c_cum);

    // 4. Critic Monthly Individual Scores
    const criticScoreData = activeTimeline.map(d => (d.c_cnt > 0 ? d.c_avg : null));

    // 5. Monthly Volume (Bars)
    const volumeData = activeTimeline.map(d => d.p_cnt);

    const isDark = document.documentElement.classList.contains("dark");
    const datasets = [];

    // Volume Bars (bottom Y2 axis) - Warm California Sand/Amber Bars
    if (showVolume) {
      datasets.push({
        type: "bar",
        label: "Player Review Volume",
        data: volumeData,
        yAxisID: "yVolume",
        backgroundColor: isDark ? "rgba(255, 199, 44, 0.20)" : "rgba(217, 119, 6, 0.22)",
        hoverBackgroundColor: isDark ? "rgba(255, 199, 44, 0.45)" : "rgba(217, 119, 6, 0.45)",
        borderRadius: isZoomedIn ? 4 : 2,
        order: 5,
        barPercentage: isZoomedIn ? 0.6 : 0.8,
      });
    }

    // Critic Benchmark Line - Rich Rockstar Amber / Gold
    if (showCriticBench) {
      datasets.push({
        type: "line",
        label: "Critic Consensus Benchmark (~92%)",
        data: criticBenchData,
        yAxisID: "yScore",
        borderColor: isDark ? "#ffc72c" : "#d97706",
        borderWidth: 2,
        borderDash: [5, 4],
        pointRadius: 0,
        pointHoverRadius: 0,
        tension: 0.1,
        order: 3,
      });
    }

    // Critic Individual Review Scores (Diamonds)
    if (showCriticScore) {
      datasets.push({
        type: "line",
        label: "Critic Release Scores (0–100)",
        data: criticScoreData,
        yAxisID: "yScore",
        borderColor: "transparent",
        backgroundColor: isDark ? "#ffc72c" : "#d97706",
        pointBackgroundColor: isDark ? "#ffdd34" : "#ffc72c",
        pointBorderColor: isDark ? "#08090d" : "#78350f",
        pointBorderWidth: 1.5,
        pointRadius: activeTimeline.map(d => {
          if (d.c_cnt === 0) return 0;
          return isZoomedIn ? 8 : (d.c_cnt > 10 ? 7 : 5);
        }),
        pointHoverRadius: 10,
        pointStyle: "rectRot",
        showLine: false,
        order: 1,
      });
    }

    // Player Monthly Raw %
    if (showRaw) {
      datasets.push({
        type: "line",
        label: "Player Monthly Raw %",
        data: playerRawData,
        yAxisID: "yScore",
        borderColor: isDark ? "rgba(56, 189, 248, 0.4)" : "rgba(2, 132, 199, 0.35)",
        borderWidth: isZoomedIn ? 2 : 1.5,
        pointRadius: activeTimeline.map(() => (isZoomedIn ? 4 : 1.5)),
        pointHoverRadius: 7,
        pointBackgroundColor: "#38bdf8",
        tension: 0.15,
        order: 4,
      });
    }

    // Player 3-Month Rolling Trend (Primary Bold Line) - Pacific Ocean Blue
    if (showRolling) {
      datasets.push({
        type: "line",
        label: "Player 3-Mo Rolling Trend",
        data: playerRollingData,
        yAxisID: "yScore",
        borderColor: isDark ? "#38bdf8" : "#0284c7",
        borderWidth: isZoomedIn ? 3.5 : 3,
        pointRadius: activeTimeline.map(d => {
          if (isZoomedIn) return 5;
          return d.event ? 5 : 0;
        }),
        pointBackgroundColor: activeTimeline.map(d => {
          if (d.m === "2017-06") return isDark ? "#ff4d4d" : "#dc2626";
          if (d.m === "2020-05") return "#16a34a";
          return d.event ? (isDark ? "#ffc72c" : "#d97706") : (isDark ? "#38bdf8" : "#0284c7");
        }),
        pointBorderColor: isDark ? "#12141c" : "#ffffff",
        pointBorderWidth: 2,
        pointHoverRadius: 9,
        tension: 0.25,
        order: 2,
      });
    }

    return { labels, datasets };
  }

  // Initialize Chart.js
  function initChart() {
    const { labels, datasets } = getDatasets();

    chart = new Chart(ctx, {
      data: { labels, datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 500 },
        interaction: {
          mode: "index",
          intersect: false,
        },
        onClick: (event, elements) => {
          if (elements && elements.length > 0) {
            const elIndex = elements[0].index;
            const clickedItem = activeTimeline[elIndex];
            if (clickedItem) {
              const yrStr = String(clickedItem.yr);
              zoomYearSelect.value = yrStr;
              populateMonthDropdown(yrStr);
              zoomMonthSelect.value = clickedItem.m;
              applyZoomFilter(clickedItem.m);
            }
          }
        },
        plugins: {
          legend: {
            display: false,
          },
          tooltip: {
            enabled: false,
            external: (context) => {
              const { tooltip } = context;
              if (tooltip.opacity === 0) {
                if (plotHoverCard) {
                  plotHoverCard.classList.add("hidden");
                  plotHoverCard.style.opacity = "0";
                }
                return;
              }
              if (!tooltip.dataPoints || tooltip.dataPoints.length === 0) return;
              const idx = tooltip.dataPoints[0].dataIndex;
              updateFloatingPlotCard(idx, tooltip);
              updateInspectorWithIndex(idx);
            },
          },
        },
        scales: {
          x: {
            grid: {
              color: document.documentElement.classList.contains("dark") ? "rgba(255, 255, 255, 0.06)" : "rgba(0, 0, 0, 0.05)",
              drawBorder: false,
            },
            ticks: {
              color: document.documentElement.classList.contains("dark") ? "#a1a1aa" : "#71717a",
              font: { family: "'JetBrains Mono', monospace", size: 10 },
              maxRotation: 0,
              autoSkip: false,
              callback: function(val, index) {
                const label = this.getLabelForValue(val);
                if (!label) return "";

                const count = activeTimeline.length;
                const [yr, mo] = label.split("-");
                const mShort = monthNames[parseInt(mo, 10) - 1].slice(0, 3);

                // Zoomed in (<= 15 months): label every single month!
                if (count <= 15) {
                  return `${mShort} '${yr.slice(2)}`;
                }
                // Moderate zoom (16 - 36 months): label odd months
                if (count <= 36) {
                  if (parseInt(mo, 10) % 2 === 1 || index === 0 || index === count - 1) {
                    return `${mShort} '${yr.slice(2)}`;
                  }
                  return "";
                }
                // Era zoom (37 - 60 months): label quarters
                if (count <= 60) {
                  if (["01", "04", "07", "10"].includes(mo)) {
                    return `${mShort} '${yr.slice(2)}`;
                  }
                  return "";
                }
                // Full timeline (159 months): label January of each year
                if (label.endsWith("-01") || index === 0 || index === count - 1) {
                  return `'${yr.slice(2)}`;
                }
                return "";
              },
            },
          },
          yScore: {
            type: "linear",
            position: "left",
            min: 0,
            max: 105,
            grid: {
              color: document.documentElement.classList.contains("dark") ? "rgba(255, 255, 255, 0.06)" : "rgba(0, 0, 0, 0.06)",
            },
            ticks: {
              color: document.documentElement.classList.contains("dark") ? "#a1a1aa" : "#71717a",
              font: { family: "'JetBrains Mono', monospace", size: 10 },
              stepSize: 20,
              callback: (v) => (v <= 100 ? v + "%" : ""),
            },
            title: {
              display: true,
              text: "Rating / Sentiment Score (0–100)",
              color: document.documentElement.classList.contains("dark") ? "#d4d4d8" : "#52525b",
              font: { family: "Montserrat, sans-serif", size: 11, weight: "bold" },
            },
          },
          yVolume: {
            type: "linear",
            position: "right",
            min: 0,
            max: 95000,
            grid: {
              display: false,
            },
            ticks: {
              display: false,
            },
          },
        },
      },
    });
  }

  function updateChart() {
    if (!chart) return;
    const { labels, datasets } = getDatasets();
    chart.data.labels = labels;
    chart.data.datasets = datasets;
    chart.update();
  }

  // Update and dynamically position the floating card attached right next to the hovered plot point
  function updateFloatingPlotCard(idx, tooltip) {
    if (idx < 0 || idx >= activeTimeline.length) return;
    if (!plotHoverCard || !chartCanvasContainer) return;

    const item = activeTimeline[idx];

    // Format Month
    const [year, month] = item.m.split("-");
    const dateObj = new Date(year, month - 1);
    const monthName = dateObj.toLocaleString("en-US", { month: "long", year: "numeric" });

    if (phMonth) phMonth.textContent = monthName;

    // Milestone Event / Context
    if (item.event_title) {
      if (phTitle) phTitle.textContent = item.event_title;
      if (phDesc) phDesc.textContent = item.event_desc;
      if (phTag) {
        phTag.textContent = item.event_tag;
        phTag.className = `px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
          item.event_impact === "negative"
            ? "bg-red-100 text-red-800 border border-red-300"
            : item.event_impact === "legendary"
            ? "bg-purple-100 text-purple-800 border border-purple-300"
            : "bg-emerald-100 text-emerald-800 border border-emerald-300"
        }`;
        phTag.classList.remove("hidden");
      }
    } else {
      if (phTitle) phTitle.textContent = "Standard Live Operations";
      if (phDesc) phDesc.textContent = `Continuous multiplayer operations in ${monthName}. ${item.p_cnt.toLocaleString()} verified Steam reviews.`;
      if (phTag) {
        phTag.textContent = "Live Season";
        phTag.className = "px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-stone-100 text-stone-600 border border-stone-300";
        phTag.classList.remove("hidden");
      }
    }

    // Player Sentiment
    if (item.p_pct !== null) {
      const pScore = item.p_pct;
      if (phPlayerScore) phPlayerScore.textContent = `${pScore.toFixed(1)}%`;
      if (phPlayerVol) phPlayerVol.textContent = `${item.p_cnt.toLocaleString()} revs`;
      if (phPlayerRoll) phPlayerRoll.textContent = item.p_roll !== null ? `${item.p_roll.toFixed(1)}% 3-Mo` : "--";

      let badgeText = "Overwhelmingly Pos";
      let badgeStyle = "bg-emerald-100 text-emerald-800 border-emerald-300";
      let barColor = "bg-emerald-600";
      if (pScore < 30) {
        badgeText = "Review Bomb";
        badgeStyle = "bg-red-100 text-red-800 border-red-300 animate-pulse";
        barColor = "bg-red-600";
      } else if (pScore < 60) {
        badgeText = "Mixed";
        badgeStyle = "bg-amber-100 text-amber-800 border-amber-300";
        barColor = "bg-amber-500";
      } else if (pScore < 75) {
        badgeText = "Mostly Pos";
        badgeStyle = "bg-sky-100 text-sky-800 border-sky-300";
        barColor = "bg-sky-600";
      } else if (pScore < 90) {
        badgeText = "Very Pos";
        badgeStyle = "bg-emerald-100 text-emerald-800 border-emerald-300";
        barColor = "bg-emerald-600";
      }

      if (phPlayerBadge) {
        phPlayerBadge.textContent = badgeText;
        phPlayerBadge.className = `px-1.5 py-0.5 rounded text-[8px] font-bold border ${badgeStyle}`;
      }
      if (phPlayerBar) {
        phPlayerBar.style.width = `${Math.min(100, Math.max(5, pScore))}%`;
        phPlayerBar.className = `h-full rounded-full transition-all duration-150 ${barColor}`;
      }
    } else {
      if (phPlayerScore) phPlayerScore.textContent = "Console Era";
      if (phPlayerVol) phPlayerVol.textContent = "Pre-Steam PC";
      if (phPlayerRoll) phPlayerRoll.textContent = "PS3/360/PS4";
      if (phPlayerBadge) {
        phPlayerBadge.textContent = "Pre-PC Launch";
        phPlayerBadge.className = "px-1.5 py-0.5 rounded text-[8px] font-bold bg-stone-100 text-stone-600 border border-stone-300";
      }
      if (phPlayerBar) {
        phPlayerBar.style.width = "0%";
      }
    }

    // Critic Benchmark & Divergence Gap
    const cScore = item.c_avg !== null ? item.c_avg : (item.c_cum !== null ? item.c_cum : 92.0);
    if (phCriticScore) phCriticScore.textContent = `${cScore.toFixed(1)}`;
    if (phCriticCount) phCriticCount.textContent = item.c_cnt > 0 ? `${item.c_cnt} Critics` : "Benchmark";
    if (phCriticBar) {
      phCriticBar.style.width = `${Math.min(100, Math.max(5, cScore))}%`;
    }

    if (phCriticGap) {
      if (item.p_pct !== null) {
        const gap = cScore - item.p_pct;
        if (gap > 15) {
          phCriticGap.textContent = `+${gap.toFixed(1)}% (Critics Higher)`;
          phCriticGap.className = "font-bold text-red-600";
        } else if (gap > 5) {
          phCriticGap.textContent = `+${gap.toFixed(1)}% (Mild Gap)`;
          phCriticGap.className = "font-bold text-amber-700";
        } else if (Math.abs(gap) <= 5) {
          phCriticGap.textContent = `Aligned (±${Math.abs(gap).toFixed(1)}%)`;
          phCriticGap.className = "font-bold text-emerald-700";
        } else {
          phCriticGap.textContent = `Players +${Math.abs(gap).toFixed(1)}%`;
          phCriticGap.className = "font-bold text-emerald-700";
        }
      } else {
        phCriticGap.textContent = "Console Benchmark";
        phCriticGap.className = "font-bold text-stone-500";
      }
    }

    // Real Community Quote from this Month
    const mConsensus = (data.consensus && data.consensus[item.m]) || {};
    const sampleQuote = mConsensus.quote || (item.p_pct !== null ? `Community review rating holding at ${item.p_pct.toFixed(1)}% positive in Los Santos.` : "Grand Theft Auto V critical praise across major outlets.");
    const sampleAuthor = mConsensus.quote_author || (item.p_pct !== null ? `Steam Reviewer (${monthName})` : "Official Games Journalist");

    if (phQuote) phQuote.textContent = `“${sampleQuote}”`;
    if (phAuthor) phAuthor.textContent = `— ${sampleAuthor}`;

    // Smart Dynamic Positioning attached right next to the plot point
    plotHoverCard.classList.remove("hidden");
    plotHoverCard.style.opacity = "1";

    const containerRect = chartCanvasContainer.getBoundingClientRect();
    const cWidth = containerRect.width;
    const cHeight = containerRect.height;
    const cardWidth = plotHoverCard.offsetWidth || 340;
    const cardHeight = plotHoverCard.offsetHeight || 250;

    const caretX = tooltip.caretX;
    const caretY = tooltip.caretY;

    // Horizontal: If point is in the right half, position to the LEFT of the point
    let posX = caretX + 16;
    if (posX + cardWidth > cWidth - 10) {
      posX = caretX - cardWidth - 16;
    }
    // Clamp within container
    posX = Math.max(8, Math.min(cWidth - cardWidth - 8, posX));

    // Vertical: Center on caretY, clamped within container
    let posY = caretY - cardHeight / 2;
    posY = Math.max(8, Math.min(cHeight - cardHeight - 8, posY));

    plotHoverCard.style.left = `${posX}px`;
    plotHoverCard.style.top = `${posY}px`;
  }

  // Update Inspector Card with details of selected month
  function updateInspectorWithIndex(idx) {
    if (idx < 0 || idx >= activeTimeline.length) return;
    const item = activeTimeline[idx];

    // Format Month
    const [year, month] = item.m.split("-");
    const dateObj = new Date(year, month - 1);
    const monthName = dateObj.toLocaleString("en-US", { month: "long", year: "numeric" });

    if (inspectorMonth) inspectorMonth.textContent = monthName;
    if (dockActiveDate) dockActiveDate.textContent = monthName;

    // Card 1: Milestone Event / Context
    if (item.event_title) {
      if (inspectorTitle) inspectorTitle.textContent = item.event_title;
      if (inspectorDesc) inspectorDesc.textContent = item.event_desc;
      if (inspectorTag) {
        inspectorTag.textContent = item.event_tag;
        inspectorTag.className = `px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
          item.event_impact === "negative"
            ? "bg-red-100 text-red-800 border border-red-300"
            : item.event_impact === "legendary"
            ? "bg-purple-100 text-purple-800 border border-purple-300"
            : "bg-emerald-100 text-emerald-800 border border-emerald-300"
        }`;
        inspectorTag.classList.remove("hidden");
      }
    } else {
      if (inspectorTitle) inspectorTitle.textContent = "Standard Live Operations";
      if (inspectorDesc) inspectorDesc.textContent = `Continuous gameplay & multiplayer operations in ${monthName}. ${item.p_cnt.toLocaleString()} verified Steam reviews recorded.`;
      if (inspectorTag) {
        inspectorTag.textContent = "Live Season";
        inspectorTag.className = "px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-stone-100 text-stone-600 border border-stone-300";
        inspectorTag.classList.remove("hidden");
      }
    }

    // Card 2: Steam Player Sentiment
    if (item.p_pct !== null) {
      const pScore = item.p_pct;
      if (valPlayerScore) valPlayerScore.textContent = `${pScore.toFixed(1)}%`;
      if (valPlayerVolume) valPlayerVolume.textContent = `${item.p_cnt.toLocaleString()} reviews`;
      if (valPlayerRolling) valPlayerRolling.textContent = item.p_roll !== null ? `${item.p_roll.toFixed(1)}% 3-Mo Avg` : "--";

      let badgeText = "Overwhelmingly Pos";
      let badgeStyle = "bg-emerald-100 text-emerald-800 border border-emerald-300";
      let barColor = "bg-emerald-600";
      if (pScore < 30) {
        badgeText = "Review Bomb";
        badgeStyle = "bg-red-100 text-red-800 border border-red-300 animate-pulse";
        barColor = "bg-red-600";
      } else if (pScore < 60) {
        badgeText = "Mixed / Contentious";
        badgeStyle = "bg-amber-100 text-amber-800 border border-amber-300";
        barColor = "bg-amber-500";
      } else if (pScore < 75) {
        badgeText = "Mostly Positive";
        badgeStyle = "bg-sky-100 text-sky-800 border border-sky-300";
        barColor = "bg-sky-600";
      } else if (pScore < 90) {
        badgeText = "Very Positive";
        badgeStyle = "bg-emerald-100 text-emerald-800 border border-emerald-300";
        barColor = "bg-emerald-600";
      }

      if (valPlayerBadge) {
        valPlayerBadge.textContent = badgeText;
        valPlayerBadge.className = `px-1.5 py-0.5 rounded text-[9px] font-bold ${badgeStyle}`;
      }
      if (valPlayerBar) {
        valPlayerBar.style.width = `${Math.min(100, Math.max(5, pScore))}%`;
        valPlayerBar.className = `h-full rounded-full transition-all duration-200 ${barColor}`;
      }
    } else {
      if (valPlayerScore) valPlayerScore.textContent = "Console Era";
      if (valPlayerVolume) valPlayerVolume.textContent = "Pre-Steam PC Launch";
      if (valPlayerRolling) valPlayerRolling.textContent = "PS3 / Xbox 360 / PS4";
      if (valPlayerBadge) {
        valPlayerBadge.textContent = "Pre-PC Launch";
        valPlayerBadge.className = "px-1.5 py-0.5 rounded text-[9px] font-bold bg-stone-100 text-stone-600 border border-stone-300";
      }
      if (valPlayerBar) {
        valPlayerBar.style.width = "0%";
      }
    }

    // Card 3: Critic Benchmark & Sentiment Divergence
    const cScore = item.c_avg !== null ? item.c_avg : (item.c_cum !== null ? item.c_cum : 92.0);
    if (valCriticScore) valCriticScore.textContent = `${cScore.toFixed(1)}`;
    if (valCriticCount) valCriticCount.textContent = item.c_cnt > 0 ? `${item.c_cnt} Critic Reviews` : "Benchmark Avg";
    if (valCriticBar) {
      valCriticBar.style.width = `${Math.min(100, Math.max(5, cScore))}%`;
    }

    if (valCriticGap) {
      if (item.p_pct !== null) {
        const gap = cScore - item.p_pct;
        if (gap > 15) {
          valCriticGap.textContent = `Critics +${gap.toFixed(1)}% (Divergence Spike)`;
          valCriticGap.className = "font-bold text-red-600";
        } else if (gap > 5) {
          valCriticGap.textContent = `Critics +${gap.toFixed(1)}% (Mild Gap)`;
          valCriticGap.className = "font-bold text-amber-700";
        } else if (Math.abs(gap) <= 5) {
          valCriticGap.textContent = `High Alignment (±${Math.abs(gap).toFixed(1)}%)`;
          valCriticGap.className = "font-bold text-emerald-700";
        } else {
          valCriticGap.textContent = `Players +${Math.abs(gap).toFixed(1)}% Higher`;
          valCriticGap.className = "font-bold text-emerald-700";
        }
      } else {
        valCriticGap.textContent = "Critical Benchmark Era";
        valCriticGap.className = "font-bold text-stone-500";
      }
    }

    // Card 4: Community Voice / Takeaway Quote
    const mConsensus = (data.consensus && data.consensus[item.m]) || {};
    const sampleQuote = mConsensus.quote || (item.p_pct !== null ? `Community review rating holding at ${item.p_pct.toFixed(1)}% positive in Los Santos.` : "Grand Theft Auto V critical praise across major outlets.");
    const sampleAuthor = mConsensus.quote_author || (item.p_pct !== null ? `Steam Reviewer (${monthName})` : "Official Games Journalist");

    if (dockQuoteText) dockQuoteText.textContent = `“${sampleQuote}”`;
    if (dockQuoteAuthor) dockQuoteAuthor.textContent = `— ${sampleAuthor}`;
  }

  // Focus on specific milestone from pill / button
  window.jumpToMilestone = function(dateStr) {
    const [yrStr] = dateStr.split("-");

    // Sync dropdowns to the milestone's year and month
    zoomYearSelect.value = yrStr;
    populateMonthDropdown(yrStr);
    zoomMonthSelect.value = dateStr;

    applyZoomFilter(dateStr);

    // Scroll chart container into view if on mobile
    const chartCard = document.getElementById("chart-card");
    if (chartCard && window.innerWidth < 768) {
      chartCard.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    // Highlight point in chart
    if (chart) {
      const idx = activeTimeline.findIndex(d => d.m === dateStr);
      if (idx !== -1) {
        chart.setActiveElements([
          { datasetIndex: 0, index: idx },
          { datasetIndex: showRolling ? 1 : 0, index: idx },
        ]);
        chart.render();
      }
    }
  };

  // Wire Dropdown Listeners
  zoomYearSelect.addEventListener("change", (e) => {
    const selectedYear = e.target.value;
    populateMonthDropdown(selectedYear);
    applyZoomFilter();
  });

  zoomMonthSelect.addEventListener("change", () => {
    applyZoomFilter();
  });

  btnResetZoom.addEventListener("click", () => {
    zoomYearSelect.value = "all";
    populateMonthDropdown("all");
    applyZoomFilter();
  });

  // Wire Series Toggles
  const toggleRolling = document.getElementById("toggle-rolling");
  const toggleRaw = document.getElementById("toggle-raw");
  const toggleCriticScore = document.getElementById("toggle-critic-score");
  const toggleCriticBench = document.getElementById("toggle-critic-bench");
  const toggleVolume = document.getElementById("toggle-volume");

  if (toggleRolling) {
    toggleRolling.addEventListener("change", (e) => {
      showRolling = e.target.checked;
      updateChart();
    });
  }
  if (toggleRaw) {
    toggleRaw.addEventListener("change", (e) => {
      showRaw = e.target.checked;
      updateChart();
    });
  }
  if (toggleCriticScore) {
    toggleCriticScore.addEventListener("change", (e) => {
      showCriticScore = e.target.checked;
      updateChart();
    });
  }
  if (toggleCriticBench) {
    toggleCriticBench.addEventListener("change", (e) => {
      showCriticBench = e.target.checked;
      updateChart();
    });
  }
  if (toggleVolume) {
    toggleVolume.addEventListener("change", (e) => {
      showVolume = e.target.checked;
      updateChart();
    });
  }

  // Playtime vs. Sentiment Paradox Scatter Chart
  function initPlaytimeScatterChart() {
    const canvas = document.getElementById("playtimeScatterChart");
    if (!canvas || !data.playtime_scatter) return;
    const scatterCtx = canvas.getContext("2d");
    const scatterPayload = data.playtime_scatter;
    const pointsData = scatterPayload.points || [];
    const trendData = scatterPayload.trend || [];

    scatterChart = new Chart(scatterCtx, {
      type: "scatter",
      data: {
        datasets: [
          {
            type: "scatter",
            label: "Historical Cohorts (845 Observations)",
            data: pointsData,
            pointRadius: 3.5,
            pointHoverRadius: 6.5,
            backgroundColor: pointsData.map(d => d.color),
            borderColor: document.documentElement.classList.contains("dark") ? "rgba(0, 0, 0, 0.6)" : "rgba(255, 255, 255, 0.9)",
            borderWidth: 1,
            hoverBorderColor: "#d97706",
            hoverBorderWidth: 2,
            order: 2,
          },
          {
            type: "line",
            label: "Paradox Trajectory",
            data: trendData,
            borderColor: document.documentElement.classList.contains("dark") ? "#ffc72c" : "#d97706",
            borderWidth: 2.5,
            borderDash: [5, 4],
            tension: 0.35,
            fill: false,
            pointRadius: 0,
            pointHoverRadius: 0,
            order: 1,
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 600 },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: "rgba(24, 24, 27, 0.95)",
            titleColor: "#ffc72c",
            bodyColor: "#f4f4f5",
            borderColor: "rgba(217, 119, 6, 0.4)",
            borderWidth: 1,
            padding: 12,
            boxPadding: 6,
            cornerRadius: 12,
            titleFont: { family: "'JetBrains Mono', monospace", size: 12, weight: "bold" },
            bodyFont: { family: "Montserrat, sans-serif", size: 11 },
            callbacks: {
              title: (items) => {
                if (!items.length) return "";
                const raw = items[0].raw;
                if (!raw) return "";
                return raw.period ? `${raw.period} • ${raw.stage}` : "Paradox Trajectory";
              },
              label: (item) => {
                const raw = item.raw;
                if (!raw || raw.count === undefined) {
                  return [
                    `⏱️ Playtime: ${raw.x >= 100 ? raw.x.toFixed(0) : raw.x.toFixed(1)} hrs`,
                    `📈 Paradox Trend: ${raw.y}% Approval`
                  ];
                }
                return [
                  `⏱️ Median Playtime: ${raw.x >= 100 ? raw.x.toFixed(0) : raw.x.toFixed(1)} hrs`,
                  `👍 Approval Rating: ${raw.y}% Positive`,
                  `👥 Sampled Reviews: ${raw.count.toLocaleString()} submissions`
                ];
              },
              afterBody: (items) => {
                if (!items.length) return "";
                const raw = items[0].raw;
                return raw && raw.note ? `\n💡 ${raw.note}` : "";
              }
            },
            filter: (item) => {
              return item.datasetIndex === 0;
            }
          }
        },
        scales: {
          x: {
            type: "logarithmic",
            min: 0.2,
            max: 4500,
            title: {
              display: true,
              text: "Playtime at Review (Hours, Logarithmic Scale)",
              color: document.documentElement.classList.contains("dark") ? "#d4d4d8" : "#52525b",
              font: { family: "'JetBrains Mono', monospace", size: 10, weight: "bold" }
            },
            grid: { color: document.documentElement.classList.contains("dark") ? "rgba(255, 255, 255, 0.06)" : "rgba(0, 0, 0, 0.05)", drawBorder: false },
            ticks: {
              color: document.documentElement.classList.contains("dark") ? "#a1a1aa" : "#71717a",
              font: { family: "'JetBrains Mono', monospace", size: 10 },
              callback: function(val) {
                const standardTicks = [0.5, 1, 5, 20, 50, 100, 300, 1000, 3000];
                if (standardTicks.includes(val)) {
                  return val >= 1000 ? `${val / 1000}k hrs` : `${val}h`;
                }
                return "";
              }
            }
          },
          y: {
            min: 20,
            max: 100,
            title: {
              display: true,
              text: "Approval %",
              color: document.documentElement.classList.contains("dark") ? "#d4d4d8" : "#52525b",
              font: { family: "'JetBrains Mono', monospace", size: 10, weight: "bold" }
            },
            grid: { color: document.documentElement.classList.contains("dark") ? "rgba(255, 255, 255, 0.06)" : "rgba(0, 0, 0, 0.05)", drawBorder: false },
            ticks: {
              color: document.documentElement.classList.contains("dark") ? "#a1a1aa" : "#71717a",
              font: { family: "'JetBrains Mono', monospace", size: 10 },
              stepSize: 10,
              callback: (val) => `${val}%`
            }
          }
        }
      }
    });
  }


  // Initialize Slidable Milestone Chronicle Timeline Carousel with Pull Scroll Wheel
  function initMilestoneCarousel() {
    const slider = document.getElementById("milestone-slider");
    const track = document.getElementById("milestone-track");
    const prevBtn = document.getElementById("milestone-prev-btn");
    const nextBtn = document.getElementById("milestone-next-btn");
    const currentPill = document.getElementById("milestone-current-pill");
    const counterBadge = document.getElementById("milestone-counter-badge");
    const wheelRange = document.getElementById("milestone-wheel-range");
    const wheelContainer = document.getElementById("milestone-wheel-container");
    const wheelActiveYear = document.getElementById("wheel-active-year");

    if (!slider || !data.milestones || !data.milestones.length) return;

    const milestones = data.milestones;
    if (counterBadge) counterBadge.textContent = `${milestones.length} Key Milestones`;

    // 1. Populate Timeline Track Pips
    if (track) {
      track.innerHTML = milestones.map((m, idx) => {
        return `
          <button data-idx="${idx}" class="milestone-pip flex-shrink-0 px-2.5 py-1 rounded-lg text-[10px] font-mono font-medium transition-all duration-200 border bg-stone-100 text-stone-600 border-stone-200 hover:text-amber-900 hover:border-amber-400">
            ${m.date}
          </button>
        `;
      }).join("");

      track.querySelectorAll(".milestone-pip").forEach(btn => {
        btn.addEventListener("click", () => {
          const idx = parseInt(btn.dataset.idx, 10);
          scrollToMilestone(idx, true);
        });
      });
    }

    // 2. Populate Milestone Cards in Slider
    slider.innerHTML = milestones.map((m, idx) => {
      const isBomb = m.impact === "negative";
      const isLegend = m.impact === "legendary";

      const tagClass = isBomb
        ? "bg-red-50 text-red-700 border-red-200"
        : isLegend
        ? "bg-emerald-50 text-emerald-700 border-emerald-200"
        : "bg-amber-50 text-amber-800 border-amber-200";

      const impactBadge = isBomb
        ? `<span class="text-[9px] font-mono uppercase px-2 py-0.5 rounded bg-red-100 text-red-800 border border-red-300 flex items-center gap-1 font-bold">★ COMMUNITY REVOLT</span>`
        : isLegend
        ? `<span class="text-[9px] font-mono uppercase px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 border border-emerald-300 flex items-center gap-1 font-bold">⭐ LANDMARK LAUNCH</span>`
        : `<span class="text-[9px] font-mono uppercase px-2 py-0.5 rounded bg-amber-100 text-amber-900 border border-amber-300 flex items-center gap-1 font-bold">🚀 MAJOR EXPANSION</span>`;

      return `
        <div data-idx="${idx}" data-date="${m.date}" class="milestone-card snap-center flex-shrink-0 w-[290px] sm:w-[360px] md:w-[410px] hud-card rounded-2xl border border-stone-200 p-5 flex flex-col justify-between cursor-pointer select-none bg-white shadow-md" style="will-change: transform, opacity, filter; transition: border-color 0.25s ease, box-shadow 0.25s ease;">
          
          <!-- Card Header -->
          <div class="space-y-3">
            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-2">
                <span class="font-mono font-bold text-xs text-amber-900 bg-amber-100 px-2 py-0.5 rounded border border-amber-300">${m.date}</span>
                <span class="text-[10px] font-mono uppercase font-semibold px-2 py-0.5 rounded-full border ${tagClass}">${m.tag}</span>
              </div>
              ${impactBadge}
            </div>

            <h4 class="gta-heading font-bold text-lg sm:text-xl text-stone-950 leading-snug line-clamp-2">
              ${m.title}
            </h4>

            <p class="text-xs text-stone-600 leading-relaxed line-clamp-3 sm:line-clamp-4 font-sans">
              ${m.desc}
            </p>
          </div>

          <!-- Card Metrics & Action -->
          <div class="space-y-3 pt-4 border-t border-stone-200 mt-4">
            <div class="grid grid-cols-3 gap-2 text-center">
              <div class="hud-card bg-stone-50 rounded-xl p-2 border border-stone-200">
                <div class="text-[9px] font-mono text-stone-500 uppercase font-bold">Critics</div>
                <div class="font-mono font-bold text-amber-800 text-xs sm:text-sm mt-0.5">
                  ${m.critic_avg ? m.critic_avg + "/100" : (m.critic_cum ? "~" + m.critic_cum : "Pre-PC")}
                </div>
              </div>
              <div class="hud-card bg-stone-50 rounded-xl p-2 border border-stone-200">
                <div class="text-[9px] font-mono text-stone-500 uppercase font-bold">Player %</div>
                <div class="font-mono font-bold ${isBomb ? 'text-red-700 glow-red' : 'text-amber-800 glow-gold'} text-xs sm:text-sm mt-0.5">
                  ${m.player_pct ? m.player_pct + "%" : "Pre-PC"}
                </div>
              </div>
              <div class="hud-card bg-stone-50 rounded-xl p-2 border border-stone-200">
                <div class="text-[9px] font-mono text-stone-500 uppercase font-bold">Volume</div>
                <div class="font-mono font-bold text-stone-900 text-xs sm:text-sm mt-0.5">
                  ${m.player_vol ? (m.player_vol > 9999 ? (m.player_vol/1000).toFixed(0) + 'k' : m.player_vol.toLocaleString()) : "-"}
                </div>
              </div>
            </div>

            <button onclick="event.stopPropagation(); jumpToMilestone('${m.date}')" class="zoom-btn w-full py-2 px-3 rounded-xl bg-stone-100 hover:bg-amber-400 hover:text-stone-950 border border-stone-300 hover:border-amber-500 text-amber-900 transition-all text-xs font-mono font-bold flex items-center justify-center gap-1.5 shadow-sm">
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0zM10 7v3m0 0v3m0-3h3m-3 0H7"/></svg>
              <span>ZOOM TIMELINE TO ${m.date}</span>
            </button>
          </div>

        </div>
      `;
    }).join("");

    const cards = slider.querySelectorAll(".milestone-card");
    const pips = track ? track.querySelectorAll(".milestone-pip") : [];
    let activeIndex = 0;
    let isProgrammaticScroll = false;
    let isWheelDragging = false;
    let wheelSnapTimeout = null;

    // Helper: Update Active Pill, Track Pips, and Buttons
    function updateActivePillAndPips(idx) {
      if (prevBtn) prevBtn.disabled = idx <= 0;
      if (nextBtn) nextBtn.disabled = idx >= milestones.length - 1;

      const curM = milestones[idx];
      if (currentPill && curM) {
        currentPill.textContent = `Event ${idx + 1} of ${milestones.length} • ${curM.date}`;
      }
      if (wheelActiveYear && curM) {
        wheelActiveYear.textContent = curM.date;
      }

      pips.forEach((pip, pIdx) => {
        if (pIdx === idx) {
          pip.className = "milestone-pip flex-shrink-0 px-2.5 py-1 rounded-lg text-[10px] font-mono font-bold transition-all duration-200 border bg-amber-100 text-amber-900 border-amber-500 shadow-sm scale-105";
          pip.scrollIntoView({ behavior: "smooth", inline: "nearest", block: "nearest" });
        } else {
          pip.className = "milestone-pip flex-shrink-0 px-2.5 py-1 rounded-lg text-[10px] font-mono font-medium transition-all duration-200 border bg-stone-100 text-stone-600 border-stone-200 hover:text-amber-900 hover:border-amber-400";
        }
      });
    }

    // Dynamic, continuous 60fps card visuals (smooth scaling, fading, and subtle blur)
    function updateContinuousCardVisuals() {
      const sliderWidth = slider.clientWidth;
      const sliderCenter = slider.scrollLeft + (sliderWidth / 2);
      let closestIdx = 0;
      let minDiff = Infinity;

      cards.forEach((card, idx) => {
        const cardCenter = card.offsetLeft + (card.offsetWidth / 2);
        const diff = Math.abs(cardCenter - sliderCenter);

        if (diff < minDiff) {
          minDiff = diff;
          closestIdx = idx;
        }

        // Distance normalized by card width
        const maxDist = card.offsetWidth * 0.95;
        const normDist = Math.min(1.0, diff / maxDist);

        // Smooth cosine bell-curve: 1.0 at dead-center, dropping to 0.0 off-center
        const focus = 0.5 * (1 + Math.cos(normDist * Math.PI));

        // Scale: 0.90 (away) to 1.03 (center)
        const scale = 0.90 + 0.13 * focus;
        // Blur: 2.2px (away) to 0.0px (center)
        const blurPx = (1 - focus) * 2.2;
        // Opacity: 0.50 (away) to 1.0 (center)
        const opacity = 0.50 + 0.50 * focus;

        card.style.transform = `scale(${scale.toFixed(3)})`;
        card.style.opacity = opacity.toFixed(3);
        card.style.filter = blurPx > 0.08 ? `blur(${blurPx.toFixed(2)}px)` : "none";

        const m = milestones[idx];
        const isBomb = m.impact === "negative";
        const isLegend = m.impact === "legendary";

        if (focus > 0.65) {
          card.style.zIndex = "10";
          if (isBomb) {
            card.style.borderColor = `rgba(220, 38, 38, ${focus.toFixed(2)})`;
            card.style.boxShadow = `0 12px 28px -4px rgba(220, 38, 38, ${(focus * 0.25).toFixed(2)})`;
          } else if (isLegend) {
            card.style.borderColor = `rgba(22, 163, 74, ${focus.toFixed(2)})`;
            card.style.boxShadow = `0 12px 28px -4px rgba(22, 163, 74, ${(focus * 0.25).toFixed(2)})`;
          } else {
            card.style.borderColor = `rgba(217, 119, 6, ${focus.toFixed(2)})`;
            card.style.boxShadow = `0 12px 28px -4px rgba(217, 119, 6, ${(focus * 0.22).toFixed(2)})`;
          }
        } else {
          card.style.zIndex = "1";
          card.style.borderColor = "rgba(0, 0, 0, 0.08)";
          card.style.boxShadow = "none";
        }
      });

      if (closestIdx !== activeIndex) {
        activeIndex = closestIdx;
        updateActivePillAndPips(closestIdx);
      }

      // Sync wheel range slider with current scroll position
      const maxScroll = slider.scrollWidth - slider.clientWidth;
      if (wheelRange && !isWheelDragging && maxScroll > 0) {
        const ratio = Math.max(0, Math.min(1, slider.scrollLeft / maxScroll));
        wheelRange.value = Math.round(ratio * 1000);
      }
    }

    // Smooth scroll to a specific milestone card
    function scrollToMilestone(idx, smooth = true) {
      if (idx < 0 || idx >= cards.length) return;
      isProgrammaticScroll = true;
      const card = cards[idx];
      const sliderWidth = slider.offsetWidth;
      const cardLeft = card.offsetLeft;
      const cardWidth = card.offsetWidth;
      const targetScroll = cardLeft - (sliderWidth / 2) + (cardWidth / 2);

      slider.scrollTo({
        left: targetScroll,
        behavior: smooth ? "smooth" : "auto"
      });

      updateContinuousCardVisuals();
      setTimeout(() => { isProgrammaticScroll = false; }, smooth ? 500 : 50);
    }

    // Scroll listener with RAF throttling for natural swipes/drags
    let scrollRaf = null;
    slider.addEventListener("scroll", () => {
      if (scrollRaf) cancelAnimationFrame(scrollRaf);
      scrollRaf = requestAnimationFrame(() => {
        updateContinuousCardVisuals();
      });
    }, { passive: true });

    // 3. Mouse Wheel Handling (Translate vertical scroll wheel into smooth horizontal timeline scroll)
    function handleWheelScroll(e) {
      if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) {
        e.preventDefault();
        slider.style.scrollSnapType = "none"; // Temporarily disable snapping while scrolling with wheel
        slider.style.scrollBehavior = "auto";
        slider.scrollLeft += e.deltaY * 1.5;
        updateContinuousCardVisuals();

        clearTimeout(wheelSnapTimeout);
        wheelSnapTimeout = setTimeout(() => {
          slider.style.scrollSnapType = "x mandatory";
          slider.style.scrollBehavior = "smooth";
          scrollToMilestone(activeIndex, true);
        }, 200);
      }
    }

    slider.addEventListener("wheel", handleWheelScroll, { passive: false });
    if (wheelContainer) {
      wheelContainer.addEventListener("wheel", handleWheelScroll, { passive: false });
    }

    // 4. Pull Scroll Wheel Drag Control (Two-Way Synced Range Slider)
    if (wheelRange) {
      wheelRange.addEventListener("input", (e) => {
        isWheelDragging = true;
        slider.style.scrollSnapType = "none";
        slider.style.scrollBehavior = "auto";
        const ratio = parseFloat(e.target.value) / 1000;
        const maxScroll = slider.scrollWidth - slider.clientWidth;
        slider.scrollLeft = ratio * maxScroll;
        updateContinuousCardVisuals();
      });

      wheelRange.addEventListener("change", () => {
        isWheelDragging = false;
        slider.style.scrollSnapType = "x mandatory";
        slider.style.scrollBehavior = "smooth";
        scrollToMilestone(activeIndex, true);
      });
    }

    // Card click: brings clicked card to center
    cards.forEach((card, idx) => {
      card.addEventListener("click", () => {
        if (idx !== activeIndex) {
          scrollToMilestone(idx, true);
        }
      });
    });

    // Prev / Next button clicks
    if (prevBtn) {
      prevBtn.addEventListener("click", () => {
        if (activeIndex > 0) {
          scrollToMilestone(activeIndex - 1, true);
        }
      });
    }

    if (nextBtn) {
      nextBtn.addEventListener("click", () => {
        if (activeIndex < milestones.length - 1) {
          scrollToMilestone(activeIndex + 1, true);
        }
      });
    }

    // Hook jumpToMilestone to also center the milestone card in this carousel
    const origJump = window.jumpToMilestone;
    window.jumpToMilestone = function(dateStr) {
      if (typeof origJump === "function") {
        origJump(dateStr);
      }
      const targetIdx = milestones.findIndex(m => m.date === dateStr);
      if (targetIdx !== -1) {
        scrollToMilestone(targetIdx, true);
      }
    };

    // Initialize carousel on 2017-06 (The iconic review bomb milestone)
    const startIdx = milestones.findIndex(m => m.date === "2017-06");
    scrollToMilestone(startIdx !== -1 ? startIdx : 0, false);
  }

  // Hide floating plot hover card on mouse leave
  const canvasEl = document.getElementById("timelineChart");
  if (canvasEl) {
    canvasEl.addEventListener("mouseleave", () => {
      if (plotHoverCard) {
        plotHoverCard.classList.add("hidden");
        plotHoverCard.style.opacity = "0";
      }
    });
  }

  // Dark / Light Mode Theme Controller
  const themeToggle = document.getElementById("theme-toggle");
  const themeKnob = document.getElementById("theme-knob");
  const themeModeText = document.getElementById("theme-mode-text");

  function applyTheme(theme) {
    const isDark = theme === "dark";
    document.documentElement.classList.toggle("dark", isDark);
    try {
      localStorage.setItem("gta_theme", theme);
    } catch (e) {
      // safe fallback if storage restricted
    }

    if (themeToggle) {
      themeToggle.setAttribute("aria-checked", isDark ? "true" : "false");
    }
    if (themeKnob) {
      themeKnob.style.transform = isDark ? "translateX(28px)" : "translateX(0px)";
      themeKnob.textContent = isDark ? "🌙" : "☀️";
      themeKnob.className = `absolute left-0.5 top-0.5 w-6 h-6 rounded-full shadow-md transform transition-transform duration-300 flex items-center justify-center text-xs select-none pointer-events-none ${
        isDark ? "bg-stone-900 text-sky-300" : "bg-white text-amber-500"
      }`;
    }
    if (themeModeText) {
      themeModeText.textContent = isDark ? "DARK" : "LIGHT";
      themeModeText.className = `text-[10px] font-mono font-bold hidden md:inline-block pr-1.5 select-none tracking-wider ${
        isDark ? "text-amber-400" : "text-stone-600"
      }`;
    }

    // Recalibrate Chart themes and dataset contrasts
    if (chart) {
      const gridColor = isDark ? "rgba(255, 255, 255, 0.06)" : "rgba(0, 0, 0, 0.06)";
      const tickColor = isDark ? "#a1a1aa" : "#71717a";
      const titleColor = isDark ? "#d4d4d8" : "#52525b";

      if (chart.options.scales.x) {
        if (chart.options.scales.x.grid) chart.options.scales.x.grid.color = gridColor;
        if (chart.options.scales.x.ticks) chart.options.scales.x.ticks.color = tickColor;
      }
      if (chart.options.scales.yScore) {
        if (chart.options.scales.yScore.grid) chart.options.scales.yScore.grid.color = gridColor;
        if (chart.options.scales.yScore.ticks) chart.options.scales.yScore.ticks.color = tickColor;
        if (chart.options.scales.yScore.title) chart.options.scales.yScore.title.color = titleColor;
      }
      updateChart();
    }

    if (scatterChart) {
      const gridColor = isDark ? "rgba(255, 255, 255, 0.06)" : "rgba(0, 0, 0, 0.05)";
      const tickColor = isDark ? "#a1a1aa" : "#71717a";
      const titleColor = isDark ? "#d4d4d8" : "#52525b";

      if (scatterChart.options.scales.x) {
        if (scatterChart.options.scales.x.grid) scatterChart.options.scales.x.grid.color = gridColor;
        if (scatterChart.options.scales.x.ticks) scatterChart.options.scales.x.ticks.color = tickColor;
        if (scatterChart.options.scales.x.title) scatterChart.options.scales.x.title.color = titleColor;
      }
      if (scatterChart.options.scales.y) {
        if (scatterChart.options.scales.y.grid) scatterChart.options.scales.y.grid.color = gridColor;
        if (scatterChart.options.scales.y.ticks) scatterChart.options.scales.y.ticks.color = tickColor;
        if (scatterChart.options.scales.y.title) scatterChart.options.scales.y.title.color = titleColor;
      }
      if (scatterChart.data.datasets && scatterChart.data.datasets[0]) {
        scatterChart.data.datasets[0].borderColor = isDark ? "rgba(0, 0, 0, 0.6)" : "rgba(255, 255, 255, 0.9)";
      }
      if (scatterChart.data.datasets && scatterChart.data.datasets[1]) {
        scatterChart.data.datasets[1].borderColor = isDark ? "#ffc72c" : "#d97706";
      }
      scatterChart.update();
    }
  }

  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const isCurrentlyDark = document.documentElement.classList.contains("dark");
      applyTheme(isCurrentlyDark ? "light" : "dark");
    });
  }

  // Initialize dropdowns, charts, carousel, and consensus
  populateMonthDropdown("all");
  initChart();
  initPlaytimeScatterChart();
  initMilestoneCarousel();
  updateConsensusCard("all", "all");

  // Sync initial theme with switch UI & charts
  const initialTheme = document.documentElement.classList.contains("dark") ? "dark" : (localStorage.getItem("gta_theme") || "light");
  applyTheme(initialTheme);

  // Set default inspector to 2017-06 (The iconic review bomb)
  const initialEventIdx = fullTimeline.findIndex(d => d.m === "2017-06");
  if (initialEventIdx !== -1) {
    updateInspectorWithIndex(initialEventIdx);
  }
});
