/**
 * GTA V: Critics vs. Players Timeline Web App
 * Interactive Chart.js & UI Controller
 */

document.addEventListener("DOMContentLoaded", () => {
  // Ensure data exists
  if (!window.GTA_DATA) {
    console.error("GTA_DATA not loaded");
    return;
  }

  const data = window.GTA_DATA;
  const fullTimeline = data.timeline;
  let activeTimeline = [...fullTimeline];
  let chart = null;

  // State
  let currentRange = "all";
  let showRolling = true;
  let showRaw = true;
  let showCriticScore = true;
  let showCriticBench = true;
  let showVolume = true;
  let activeMilestoneIndex = null;

  // DOM Elements
  const ctx = document.getElementById("timelineChart").getContext("2d");
  const inspectorMonth = document.getElementById("inspector-month");
  const inspectorTitle = document.getElementById("inspector-title");
  const inspectorDesc = document.getElementById("inspector-desc");
  const inspectorTag = document.getElementById("inspector-tag");
  const valPlayerScore = document.getElementById("val-player-score");
  const valPlayerVolume = document.getElementById("val-player-volume");
  const valCriticScore = document.getElementById("val-critic-score");
  const valCriticCount = document.getElementById("val-critic-count");

  // Helper to parse dates
  function filterByEra(era) {
    currentRange = era;
    if (era === "all") {
      activeTimeline = [...fullTimeline];
    } else if (era === "launch") {
      activeTimeline = fullTimeline.filter(d => d.yr >= 2013 && d.yr <= 2016);
    } else if (era === "golden") {
      activeTimeline = fullTimeline.filter(d => d.yr >= 2017 && d.yr <= 2020);
    } else if (era === "modern") {
      activeTimeline = fullTimeline.filter(d => d.yr >= 2021);
    }
    updateChart();
    updateMilestoneButtons();
  }

  // Create chart datasets
  function getDatasets() {
    const labels = activeTimeline.map(d => d.m);

    // 1. Player Rolling Avg (Cyan / Blue Gradient)
    const playerRollingData = activeTimeline.map(d => d.p_roll);

    // 2. Player Monthly Raw %
    const playerRawData = activeTimeline.map(d => d.p_pct);

    // 3. Critic Cumulative Benchmark
    const criticBenchData = activeTimeline.map(d => d.c_cum);

    // 4. Critic Monthly Individual Scores (scattered dots)
    const criticScoreData = activeTimeline.map(d => (d.c_cnt > 0 ? d.c_avg : null));

    // 5. Monthly Volume (Bars)
    const volumeData = activeTimeline.map(d => d.p_cnt);

    const datasets = [];

    // Volume Bars (bottom Y2 axis)
    if (showVolume) {
      datasets.push({
        type: "bar",
        label: "Player Review Volume",
        data: volumeData,
        yAxisID: "yVolume",
        backgroundColor: "rgba(59, 130, 246, 0.15)",
        hoverBackgroundColor: "rgba(59, 130, 246, 0.4)",
        borderRadius: 2,
        order: 5,
        barPercentage: 0.8,
      });
    }

    // Critic Benchmark Line
    if (showCriticBench) {
      datasets.push({
        type: "line",
        label: "Critic Consensus Benchmark (~92%)",
        data: criticBenchData,
        yAxisID: "yScore",
        borderColor: "#f59e0b",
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
        backgroundColor: "#f59e0b",
        pointBackgroundColor: "#f59e0b",
        pointBorderColor: "#78350f",
        pointBorderWidth: 1.5,
        pointRadius: activeTimeline.map(d => (d.c_cnt > 0 ? (d.c_cnt > 10 ? 7 : 5) : 0)),
        pointHoverRadius: 9,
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
        borderColor: "rgba(96, 165, 250, 0.4)",
        borderWidth: 1.5,
        pointRadius: 1.5,
        pointHoverRadius: 5,
        pointBackgroundColor: "#60a5fa",
        tension: 0.15,
        order: 4,
      });
    }

    // Player 3-Month Rolling Trend (Primary Bold Line)
    if (showRolling) {
      datasets.push({
        type: "line",
        label: "Player 3-Mo Rolling Trend",
        data: playerRollingData,
        yAxisID: "yScore",
        borderColor: "#38bdf8",
        borderWidth: 3,
        pointRadius: activeTimeline.map(d => (d.event ? 5 : 0)),
        pointBackgroundColor: activeTimeline.map(d => {
          if (d.m === "2017-06") return "#ef4444";
          if (d.m === "2020-05") return "#06b6d4";
          return d.event ? "#38bdf8" : "transparent";
        }),
        pointBorderColor: "#0f172a",
        pointBorderWidth: 2,
        pointHoverRadius: 8,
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
        animation: { duration: 600 },
        interaction: {
          mode: "index",
          intersect: false,
        },
        plugins: {
          legend: {
            display: false, // Custom HTML legend used
          },
          tooltip: {
            enabled: false, // Using custom rich DOM inspector
            external: (context) => {
              const { chart, tooltip } = context;
              if (tooltip.opacity === 0) return;
              const idx = tooltip.dataPoints[0].dataIndex;
              updateInspectorWithIndex(idx);
            },
          },
        },
        scales: {
          x: {
            grid: {
              color: "rgba(255, 255, 255, 0.04)",
              drawBorder: false,
            },
            ticks: {
              color: "#94a3b8",
              font: { family: "monospace", size: 11 },
              maxRotation: 0,
              autoSkip: true,
              maxTicksLimit: 14,
              callback: function(val, index) {
                const label = this.getLabelForValue(val);
                if (label && (label.endsWith("-01") || index === 0 || index === activeTimeline.length - 1)) {
                  return "'" + label.slice(2, 4);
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
              color: "rgba(255, 255, 255, 0.05)",
            },
            ticks: {
              color: "#94a3b8",
              font: { family: "monospace", size: 11 },
              stepSize: 20,
              callback: (v) => (v <= 100 ? v + "%" : ""),
            },
            title: {
              display: true,
              text: "Rating / Sentiment Score (0–100)",
              color: "#64748b",
              font: { size: 11, weight: "bold" },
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

  // Update Inspector Card with details of selected month
  function updateInspectorWithIndex(idx) {
    if (idx < 0 || idx >= activeTimeline.length) return;
    const item = activeTimeline[idx];

    // Format Month
    const [year, month] = item.m.split("-");
    const dateObj = new Date(year, month - 1);
    const monthName = dateObj.toLocaleString("en-US", { month: "long", year: "numeric" });
    inspectorMonth.textContent = monthName;

    // Milestone Event
    if (item.event_title) {
      inspectorTitle.textContent = item.event_title;
      inspectorDesc.textContent = item.event_desc;
      inspectorTag.textContent = item.event_tag;
      inspectorTag.className = `px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
        item.event_impact === "negative"
          ? "bg-red-500/20 text-red-400 border border-red-500/30"
          : item.event_impact === "legendary"
          ? "bg-purple-500/20 text-purple-400 border border-purple-500/30"
          : "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
      }`;
      inspectorTag.classList.remove("hidden");
    } else {
      inspectorTitle.textContent = "Standard Live Service Period";
      inspectorDesc.textContent = `Continuous gameplay & multiplayer operations in ${monthName}. Review volume: ${item.p_cnt.toLocaleString()} submissions.`;
      inspectorTag.classList.add("hidden");
    }

    // Metrics
    if (item.p_roll !== null) {
      valPlayerScore.textContent = `${item.p_roll}%`;
      valPlayerVolume.textContent = `${item.p_cnt.toLocaleString()} reviews (${item.p_pct || "-"}% raw)`;
    } else {
      valPlayerScore.textContent = "Pre-PC Launch";
      valPlayerVolume.textContent = "0 reviews on Steam";
    }

    if (item.c_avg !== null) {
      valCriticScore.textContent = `${item.c_avg}/100`;
      valCriticCount.textContent = `${item.c_cnt} reviews recorded`;
    } else if (item.c_cum !== null) {
      valCriticScore.textContent = `~${item.c_cum}/100`;
      valCriticCount.textContent = "Cumulative Benchmark";
    } else {
      valCriticScore.textContent = "--";
      valCriticCount.textContent = "No critic scores";
    }
  }

  // Focus on specific milestone from button
  window.jumpToMilestone = function(dateStr) {
    // If not in current range, switch to all
    if (currentRange !== "all") {
      filterByEra("all");
      document.querySelectorAll(".era-btn").forEach(btn => {
        btn.classList.toggle("active", btn.dataset.era === "all");
      });
    }

    const idx = activeTimeline.findIndex(d => d.m === dateStr);
    if (idx !== -1) {
      updateInspectorWithIndex(idx);

      // Scroll chart container into view if on mobile
      const chartCard = document.getElementById("chart-card");
      if (chartCard && window.innerWidth < 768) {
        chartCard.scrollIntoView({ behavior: "smooth", block: "center" });
      }

      // Highlight point in chart
      if (chart) {
        chart.setActiveElements([
          { datasetIndex: 0, index: idx },
          { datasetIndex: showRolling ? 1 : 0, index: idx },
        ]);
        chart.render();
      }
    }
  };

  // Wire Era Preset Buttons
  document.querySelectorAll(".era-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".era-btn").forEach(b => b.classList.remove("bg-blue-600", "text-white"));
      document.querySelectorAll(".era-btn").forEach(b => b.classList.add("text-slate-400", "hover:text-white"));
      btn.classList.remove("text-slate-400", "hover:text-white");
      btn.classList.add("bg-blue-600", "text-white");
      filterByEra(btn.dataset.era);
    });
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

  function updateMilestoneButtons() {
    // Keep UI synced
  }

  // Populate Playtime Bars
  const playtimeContainer = document.getElementById("playtime-bars");
  if (playtimeContainer && data.playtime_distribution) {
    playtimeContainer.innerHTML = data.playtime_distribution.map(item => {
      return `
        <div class="space-y-1">
          <div class="flex justify-between text-xs font-mono">
            <span class="text-slate-300 font-medium">${item.bracket}</span>
            <span class="text-blue-400 font-bold">${item.approval_pct}% <span class="text-slate-500 font-normal">(${item.count.toLocaleString()})</span></span>
          </div>
          <div class="w-full bg-slate-800 rounded-full h-2 overflow-hidden">
            <div class="bg-gradient-to-r from-blue-600 to-cyan-400 h-2 rounded-full" style="width: ${item.approval_pct}%"></div>
          </div>
        </div>
      `;
    }).join("");
  }

  // Populate Top Outlets Table
  const outletsContainer = document.getElementById("outlets-table");
  if (outletsContainer && data.top_outlets) {
    outletsContainer.innerHTML = data.top_outlets.map((o, idx) => {
      return `
        <tr class="border-b border-slate-800/60 hover:bg-slate-800/30 text-xs transition-colors">
          <td class="py-2.5 font-medium text-slate-200">${o.outlet_name}</td>
          <td class="py-2.5 text-center font-mono text-slate-400">${o.count}</td>
          <td class="py-2.5 text-right font-mono font-bold text-amber-400">${o.avg_score}/100</td>
        </tr>
      `;
    }).join("");
  }

  // Populate Full Milestone Table
  const milestoneTable = document.getElementById("milestones-full-table");
  if (milestoneTable && data.milestones) {
    milestoneTable.innerHTML = data.milestones.map(m => {
      const isBomb = m.impact === "negative";
      const isLegend = m.impact === "legendary";
      const pillClass = isBomb
        ? "bg-red-500/10 text-red-400 border-red-500/20"
        : isLegend
        ? "bg-purple-500/10 text-purple-400 border-purple-500/20"
        : "bg-emerald-500/10 text-emerald-400 border-emerald-500/20";

      return `
        <tr class="border-b border-slate-800 hover:bg-slate-800/40 text-xs transition-colors">
          <td class="py-3 font-mono font-bold text-slate-300">${m.date}</td>
          <td class="py-3">
            <div class="font-semibold text-slate-100">${m.title}</div>
            <div class="text-[11px] text-slate-400 mt-0.5 line-clamp-1">${m.desc}</div>
          </td>
          <td class="py-3 text-center">
            <span class="px-2 py-0.5 rounded text-[10px] font-semibold uppercase border ${pillClass}">${m.tag}</span>
          </td>
          <td class="py-3 text-center font-mono font-bold text-amber-400">${m.critic_avg ? m.critic_avg + "/100" : (m.critic_cum ? "~" + m.critic_cum : "-")}</td>
          <td class="py-3 text-center font-mono font-bold ${isBomb ? 'text-red-400' : 'text-cyan-400'}">${m.player_pct ? m.player_pct + "%" : "Pre-PC"}</td>
          <td class="py-3 text-center font-mono text-slate-400">${m.player_vol ? m.player_vol.toLocaleString() : "-"}</td>
          <td class="py-3 text-right">
            <button onclick="jumpToMilestone('${m.date}')" class="px-2 py-1 rounded bg-blue-600/20 hover:bg-blue-600 border border-blue-500/30 hover:border-transparent text-blue-400 hover:text-white transition-all text-[11px] font-medium">
              View
            </button>
          </td>
        </tr>
      `;
    }).join("");
  }

  // Initialize
  initChart();

  // Set default inspector to 2017-06 (The iconic review bomb) or initial launch
  const initialEventIdx = fullTimeline.findIndex(d => d.m === "2017-06");
  if (initialEventIdx !== -1) {
    updateInspectorWithIndex(initialEventIdx);
  }
});
