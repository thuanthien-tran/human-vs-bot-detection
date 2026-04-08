/**
 * Dashboard: upload CSV, gọi /analyze, vẽ Chart.js, bảng nghi vấn, Modal chi tiết.
 */

let pieChartInstance = null;
let barChartInstance = null;

/** @type {Array<Record<string, unknown>> | null} */
let lastRows = null;

/** Bản đồ tên cột → nhãn tiếng Việt (từ API) */
let lastFeatureLabels = {};

const $ = (id) => document.getElementById(id);

/** Giá trị hiển thị an toàn */
function formatDisplayValue(v) {
  if (v === null || v === undefined) return "—";
  if (typeof v === "number" && !Number.isFinite(v)) return "—";
  return String(v);
}

/** Nhãn tiếng Việt cho tên cột gốc */
function labelVi(key) {
  const k = String(key);
  return (lastFeatureLabels && lastFeatureLabels[k]) || k;
}

/** Rút gọn nhãn trên trục biểu đồ */
function shortChartLabel(s, maxLen = 36) {
  if (!s) return "";
  return s.length > maxLen ? s.slice(0, maxLen) + "…" : s;
}

function setStatus(text, isError = false) {
  const el = $("statusMsg");
  if (!el) return;
  el.textContent = text;
  el.className = isError
    ? "rounded-2xl border border-red-900/60 bg-red-950/40 px-4 py-3 text-sm text-red-200"
    : "rounded-2xl border border-slate-800 bg-slate-900/60 px-4 py-3 text-sm text-slate-300";
}

function dangerBadgeClass(code) {
  const map = {
    critical: "bg-red-950 text-red-200 border-red-800",
    high: "bg-red-900/80 text-red-100 border-red-800",
    medium: "bg-orange-900/60 text-orange-100 border-orange-800",
    low: "bg-amber-900/40 text-amber-100 border-amber-800",
    safe: "bg-emerald-900/30 text-emerald-100 border-emerald-800",
  };
  return map[code] || map.safe;
}

function destroyChart(chart) {
  if (chart) {
    try {
      chart.destroy();
    } catch (_) {}
  }
  return null;
}

async function analyzeFile() {
  const input = $("fileInput");
  const btn = $("btnAnalyze");
  const file = input?.files?.[0];
  if (!file) {
    setStatus("Vui lòng chọn file CSV.", true);
    return;
  }

  btn.disabled = true;
  setStatus("Đang phân tích…");

  const modelSelect = $("modelSelect");
  const modelKey = modelSelect?.value || "xgb";

  const fd = new FormData();
  fd.append("file", file);
  fd.append("model", modelKey);

  try {
    const res = await fetch("/analyze", {
      method: "POST",
      body: fd,
    });
    const json = await res.json();

    if (!res.ok) {
      const detail = json.detail;
      const msg = typeof detail === "string" ? detail : JSON.stringify(detail);
      throw new Error(msg || res.statusText);
    }

    if (!json.success || !json.data) {
      throw new Error("Phản hồi không hợp lệ.");
    }

    renderResults(json.data);
    $("resultsSection")?.classList.remove("hidden");
    setStatus("Hoàn tất.");
  } catch (e) {
    console.error(e);
    setStatus(e.message || "Lỗi không xác định.", true);
  } finally {
    btn.disabled = false;
  }
}

function renderResults(data) {
  const chart = data.chart_summary;
  const labels = chart.labels || [];
  const values = chart.values || [];

  const ctx = $("pieChart")?.getContext("2d");
  if (ctx) {
    pieChartInstance = destroyChart(pieChartInstance);
    pieChartInstance = new Chart(ctx, {
      type: "pie",
      data: {
        labels,
        datasets: [
          {
            data: values,
            backgroundColor: ["#22c55e", "#ef4444"],
            borderWidth: 0,
          },
        ],
      },
      options: {
        plugins: {
          legend: { labels: { color: "#cbd5e1" } },
        },
      },
    });
  }

  const stats = $("summaryStats");
  if (stats) {
    stats.innerHTML = "";
    const items = [
      ["Tổng dòng", data.total_rows],
      ["Dự đoán Bot (≥0.5)", data.predicted_bot_count],
      ["Dự đoán Human", data.predicted_human_count],
      ["Mô hình", data.model_label || data.model_used || "—"],
      ["Lớp sklearn", data.model_used || "—"],
      ["Ngưỡng Thám tử", (data.suspicion_threshold ?? 0.7) * 100 + "% Bot"],
    ];
    for (const [k, v] of items) {
      const card = document.createElement("div");
      card.className =
        "rounded-2xl border border-slate-800 bg-slate-950/60 p-4 shadow-lg shadow-black/10";
      card.innerHTML = `
        <div class="text-[11px] font-semibold uppercase tracking-wide text-slate-500">${k}</div>
        <div class="mt-2 text-lg font-bold text-white">${v}</div>
      `;
      stats.appendChild(card);
    }
  }

  lastFeatureLabels = data.feature_labels_vi || {};
  lastRows = data.rows || [];
  renderSuspiciousTable(data.suspicious || []);
}

function renderSuspiciousTable(rows) {
  const tbody = $("suspiciousBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  if (!rows.length) {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td colspan="4" class="px-4 py-8 text-center text-slate-500">Không có dòng nào có xác suất Bot ≥ 0.5.</td>`;
    tbody.appendChild(tr);
    return;
  }

  rows.forEach((r) => {
    const tr = document.createElement("tr");
    tr.className =
      "cursor-pointer transition hover:bg-slate-800/70 focus-within:bg-slate-800/70";
    tr.tabIndex = 0;
    tr.dataset.rowIndex = String(r.row_index);

    const prob = (r.bot_probability * 100).toFixed(2) + "%";
    const badgeClass = dangerBadgeClass(r.danger_level);

    tr.innerHTML = `
      <td class="px-4 py-3 font-mono text-slate-400">${r.row_index}</td>
      <td class="px-4 py-3 font-semibold text-blue-300">${prob}</td>
      <td class="px-4 py-3">${r.predicted_name}</td>
      <td class="px-4 py-3">
        <span class="inline-flex rounded-full border px-3 py-1 text-xs font-medium ${badgeClass}">${r.danger_label}</span>
      </td>
    `;

    tr.addEventListener("click", () => openModal(r.row_index));
    tr.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        openModal(r.row_index);
      }
    });

    tbody.appendChild(tr);
  });
}

function openModal(rowIndex) {
  const rows = lastRows;
  if (!rows) return;
  const row = rows.find((r) => r.row_index === rowIndex);
  if (!row) return;

  $("modalTitle").textContent = `Chi tiết — dòng #${row.row_index}`;
  $("modalExplanation").textContent = row.explanation || "";

  const modalFeatures = $("modalFeatures");
  if (modalFeatures) {
    modalFeatures.innerHTML = "";
    const display = row.features_display;
    if (Array.isArray(display) && display.length) {
      for (const item of display) {
        const div = document.createElement("div");
        div.className = "border-b border-slate-800/80 py-2 text-sm leading-snug";
        const name = document.createElement("div");
        name.className = "font-medium text-slate-200";
        name.textContent = item.label_vi || labelVi(item.key);
        const val = document.createElement("div");
        val.className = "mt-0.5 font-mono text-xs text-slate-400";
        val.textContent = `${formatDisplayValue(item.value)}  (${String(item.key)})`;
        div.appendChild(name);
        div.appendChild(val);
        modalFeatures.appendChild(div);
      }
    } else {
      const feats = row.features || {};
      for (const [k, v] of Object.entries(feats)) {
        const div = document.createElement("div");
        div.className = "border-b border-slate-800/80 py-2 text-sm";
        div.innerHTML = `<span class="font-medium text-slate-200">${labelVi(k)}</span><br/><span class="font-mono text-xs text-slate-400">${formatDisplayValue(v)} (${k})</span>`;
        modalFeatures.appendChild(div);
      }
    }
  }

  const pairs = row.chart_comparison || [];
  const ctx = $("barChart")?.getContext("2d");
  if (ctx) {
    barChartInstance = destroyChart(barChartInstance);
    const labels = pairs.map((p) =>
      shortChartLabel(p.feature_label_vi || labelVi(p.feature))
    );
    const userData = pairs.map((p) => p.user);
    const humanData = pairs.map((p) => p.human_mean);

    barChartInstance = new Chart(ctx, {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: "User (dòng này)",
            data: userData,
            backgroundColor: "rgba(59, 130, 246, 0.7)",
          },
          {
            label: "Trung bình Human (dataset)",
            data: humanData,
            backgroundColor: "rgba(34, 197, 94, 0.5)",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: {
            ticks: { color: "#94a3b8", maxRotation: 45, minRotation: 45, font: { size: 9 } },
            grid: { color: "rgba(148,163,184,0.1)" },
          },
          y: {
            ticks: { color: "#94a3b8" },
            grid: { color: "rgba(148,163,184,0.1)" },
          },
        },
        plugins: {
          legend: { labels: { color: "#cbd5e1" } },
        },
      },
    });
  }

  $("modal").classList.remove("hidden");
  $("modal").classList.add("flex");
}

function closeModal() {
  $("modal").classList.add("hidden");
  $("modal").classList.remove("flex");
  barChartInstance = destroyChart(barChartInstance);
}

document.addEventListener("DOMContentLoaded", () => {
  $("btnAnalyze")?.addEventListener("click", analyzeFile);
  $("fileInput")?.addEventListener("change", (e) => {
    const file = e.target?.files?.[0];
    const meta = $("fileMeta");
    if (!meta) return;
    if (!file) {
      meta.innerHTML = 'Chưa chọn tệp nào. Định dạng được hỗ trợ: <code class="text-slate-300">.csv</code>';
      return;
    }
    const sizeKb = (file.size / 1024).toFixed(1);
    meta.innerHTML = `Đã chọn: <span class="font-medium text-slate-200">${file.name}</span> · ${sizeKb} KB`;
  });
  $("modalClose")?.addEventListener("click", closeModal);
  $("modal")?.addEventListener("click", (e) => {
    if (e.target.id === "modal") closeModal();
  });
});
