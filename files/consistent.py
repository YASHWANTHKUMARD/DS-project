<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>WalSight — Walmart Sales Predictor</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Syne:wght@400;600;700;800&family=Inter:wght@300;400;500&display=swap" rel="stylesheet" />
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  :root {
--bg:        #f8fafc;
    --surface:   #ffffff;
    --card:      #f1f5f9;
    --border:    #e2e8f0;
    --border2:   #cbd5e1;
    --accent:    #3b82f6;
    --accent2:   #60a5fa;
    --green:     #22c55e;
    --amber:     #f59e0b;
    --red:       #ef4444;
    --muted:     #64748b;
    --text:      #0f172a;
    --text2:     #475569;
    --radius:    12px;
    --radius-sm: 8px;
  }


  body {
    background: var(--bg);
    color: var(--text);
    font-family: 'Inter', sans-serif;
    font-weight: 300;
    min-height: 100vh;
    overflow-x: hidden;
  }

  /* ── Animated grid background ───────────────────────────────────── */
  body::before {
    content: '';
    position: fixed; inset: 0; z-index: 0;
background-image:
      linear-gradient(rgba(59,130,246,0.03) 1px, transparent 1px),
      linear-gradient(90deg, rgba(59,130,246,0.03) 1px, transparent 1px);

    background-size: 48px 48px;
    pointer-events: none;
  }

  .wrapper { position: relative; z-index: 1; max-width: 1100px; margin: 0 auto; padding: 0 24px 80px; }

  /* ── Header ─────────────────────────────────────────────────────── */
  header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 28px 0 24px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 40px;
  }
  .logo { display: flex; align-items: center; gap: 12px; }
  .logo-mark {
    width: 40px; height: 40px; border-radius: 10px;
    background: linear-gradient(135deg, #3b82f6, #8b5cf6);
    display: flex; align-items: center; justify-content: center;
    font-family: 'Syne', sans-serif; font-weight: 800; font-size: 18px;
    color: #fff; letter-spacing: -1px;
  }
  .logo-text { font-family: 'Syne', sans-serif; font-size: 22px; font-weight: 700; color: var(--text); }
  .logo-sub  { font-size: 11px; color: var(--muted); letter-spacing: .5px; text-transform: uppercase; margin-top: 2px; }
  .status-pill {
    display: flex; align-items: center; gap: 6px;
    background: rgba(34,197,94,.1); border: 1px solid rgba(34,197,94,.25);
    border-radius: 20px; padding: 6px 14px;
    font-size: 12px; color: var(--green); font-family: 'DM Mono', monospace;
  }
  .dot { width: 6px; height: 6px; border-radius: 50%; background: var(--green); animation: pulse 2s infinite; }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.3} }

  /* ── Grid ───────────────────────────────────────────────────────── */
  .main-grid { display: grid; grid-template-columns: 380px 1fr; gap: 24px; margin-bottom: 24px; }
  @media(max-width:860px){ .main-grid{ grid-template-columns:1fr } }

  /* ── Cards ──────────────────────────────────────────────────────── */
  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 24px;
  }
  .card-title {
    font-family: 'Syne', sans-serif; font-size: 13px; font-weight: 600;
    text-transform: uppercase; letter-spacing: 1px;
    color: var(--muted); margin-bottom: 20px;
  }

  /* ── Form ───────────────────────────────────────────────────────── */
  .form-row { margin-bottom: 14px; }
  label { display: block; font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: .5px; margin-bottom: 6px; font-weight: 500; }
  input, select {
    width: 100%; background: var(--surface);
    border: 1px solid var(--border2); border-radius: var(--radius-sm);
    color: var(--text); font-family: 'DM Mono', monospace; font-size: 13px;
    padding: 10px 12px; outline: none; transition: border-color .2s;
    -webkit-appearance: none;
  }
  input:focus, select:focus { border-color: var(--accent); box-shadow: 0 0 0 2px rgba(59,130,246,.15); }
  select option { background: #1e2330; }

  .toggle-row { display: flex; gap: 8px; }
  .toggle-btn {
    flex: 1; padding: 10px; border-radius: var(--radius-sm);
    border: 1px solid var(--border2); background: var(--surface);
    color: var(--muted); font-size: 12px; font-family: 'DM Mono', monospace;
    cursor: pointer; transition: all .2s; text-align: center;
  }
  .toggle-btn.active { background: rgba(59,130,246,.15); border-color: var(--accent); color: var(--accent2); }

  .predict-btn {
    width: 100%; margin-top: 20px; padding: 14px;
    background: linear-gradient(135deg, #3b82f6, #6366f1);
    border: none; border-radius: var(--radius-sm);
    color: #fff; font-family: 'Syne', sans-serif; font-size: 14px; font-weight: 600;
    cursor: pointer; transition: opacity .2s, transform .1s;
    letter-spacing: .5px;
  }
  .predict-btn:hover  { opacity: .9; }
  .predict-btn:active { transform: scale(.98); }
  .predict-btn:disabled { opacity: .5; cursor: not-allowed; transform: none; }

  /* ── Result panel ───────────────────────────────────────────────── */
  .result-area {
    margin-top: 20px; padding: 20px;
    background: var(--surface); border-radius: var(--radius-sm);
    border: 1px solid var(--border); display: none;
  }
  .result-area.show { display: block; animation: fadeUp .3s ease; }
  @keyframes fadeUp { from{opacity:0;transform:translateY(8px)} to{opacity:1;transform:none} }
  .result-label { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: .5px; margin-bottom: 8px; }
  .result-value {
    font-family: 'Syne', sans-serif; font-size: 32px; font-weight: 800;
    color: var(--accent2); line-height: 1;
  }
  .result-model { font-size: 11px; color: var(--muted); margin-top: 6px; font-family: 'DM Mono', monospace; }

  .error-box {
    margin-top: 12px; padding: 12px; background: rgba(239,68,68,.1);
    border: 1px solid rgba(239,68,68,.3); border-radius: var(--radius-sm);
    color: #fca5a5; font-size: 13px; display: none;
  }
  .error-box.show { display: block; }

  /* ── Right panel ────────────────────────────────────────────────── */
  .chart-wrapper { position: relative; height: 240px; }
  .chart-controls {
    display: flex; gap: 8px; margin-bottom: 16px;
    align-items: center; flex-wrap: wrap;
  }
  .store-select-sm {
    background: var(--surface); border: 1px solid var(--border2);
    border-radius: 6px; color: var(--text); padding: 6px 10px;
    font-size: 12px; font-family: 'DM Mono', monospace; outline: none;
    -webkit-appearance: none;
  }
  .store-select-sm:focus { border-color: var(--accent); }
  .weeks-label { font-size: 11px; color: var(--muted); margin-left: auto; font-family: 'DM Mono', monospace; }

  /* ── Metrics row ────────────────────────────────────────────────── */
  .metrics-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 24px; }
  @media(max-width:700px){ .metrics-grid{ grid-template-columns:repeat(2,1fr) } }
  .metric-card {
    background: var(--card); border: 1px solid var(--border);
    border-radius: var(--radius); padding: 18px 20px;
  }
  .metric-label { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: .5px; margin-bottom: 8px; }
  .metric-value { font-family: 'Syne', sans-serif; font-size: 26px; font-weight: 700; color: var(--text); line-height: 1; }
  .metric-sub   { font-size: 11px; color: var(--muted); margin-top: 4px; font-family: 'DM Mono', monospace; }

  /* ── Models comparison ──────────────────────────────────────────── */
  .models-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
  @media(max-width:600px){ .models-grid{ grid-template-columns:1fr } }
  .model-card {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: var(--radius-sm); padding: 16px;
    transition: border-color .2s;
  }
  .model-card.best { border-color: var(--accent); background: rgba(59,130,246,.06); }
  .model-name { font-family: 'Syne', sans-serif; font-weight: 600; font-size: 14px; margin-bottom: 10px; display: flex; align-items: center; gap: 8px; }
  .best-badge {
    font-size: 9px; background: var(--accent); color: #fff;
    padding: 2px 7px; border-radius: 10px; text-transform: uppercase; letter-spacing: .5px; font-weight: 600;
  }
  .model-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  .stat { }
  .stat-key { font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: .5px; }
  .stat-val { font-family: 'DM Mono', monospace; font-size: 14px; font-weight: 500; color: var(--text2); margin-top: 2px; }

  /* ── Feature importance ─────────────────────────────────────────── */
  .fi-row { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }
  .fi-name { font-family: 'DM Mono', monospace; font-size: 12px; color: var(--text2); width: 160px; flex-shrink: 0; }
  .fi-bar-wrap { flex: 1; height: 6px; background: var(--border); border-radius: 3px; overflow: hidden; }
  .fi-bar { height: 100%; background: linear-gradient(90deg, #3b82f6, #8b5cf6); border-radius: 3px; transition: width .6s ease; }
  .fi-pct { font-family: 'DM Mono', monospace; font-size: 11px; color: var(--muted); width: 40px; text-align: right; }

  /* ── Loading overlay ────────────────────────────────────────────── */
  .loading-spin {
    display: inline-block; width: 16px; height: 16px;
    border: 2px solid rgba(255,255,255,.3); border-top-color: #fff;
    border-radius: 50%; animation: spin .6s linear infinite;
  }
  @keyframes spin { to{ transform: rotate(360deg) } }

  /* ── Skeleton ───────────────────────────────────────────────────── */
  .skeleton {
    background: var(--border); border-radius: 4px;
    animation: shimmer 1.5s infinite;
  }
  @keyframes shimmer {
    0%{ opacity:.5 } 50%{ opacity:1 } 100%{ opacity:.5 }
  }
</style>
</head>
<body>
<div class="wrapper">

  <!-- Header -->
  <header>
    <div class="logo">
      <div class="logo-mark">W</div>
      <div>
        <div class="logo-text">WalSight</div>
        <div class="logo-sub">Sales Intelligence · 45 Stores · 6,435 Records</div>
      </div>
    </div>
    <div class="status-pill">
      <div class="dot"></div>
      <span id="model-status">Loading model…</span>
    </div>
  </header>

  <!-- Metric Cards (loaded from /metrics) -->
  <div class="metrics-grid" id="metrics-row">
    <div class="metric-card"><div class="metric-label">Best Model</div><div class="metric-value skeleton" style="height:30px;width:140px;"> </div></div>
    <div class="metric-card"><div class="metric-label">R² Score</div><div class="metric-value skeleton" style="height:30px;width:80px;"> </div></div>
    <div class="metric-card"><div class="metric-label">RMSE</div><div class="metric-value skeleton" style="height:30px;width:100px;"> </div></div>
    <div class="metric-card"><div class="metric-label">Training Set</div><div class="metric-value skeleton" style="height:30px;width:80px;"> </div></div>
  </div>

  <!-- Main: Predictor + Chart -->
  <div class="main-grid">

    <!-- Left: Prediction Form -->
    <div class="card">
      <div class="card-title">Predict Weekly Sales</div>

      <div class="form-row">
        <label>Store Number</label>
        <select id="f-store">
          <script>for(let i=1;i<=45;i++) document.write(`<option value="${i}">Store ${i}</option>`);</script>
        </select>
      </div>

      <div class="form-row">
        <label>Week Start Date</label>
        <input type="date" id="f-date" value="2012-06-15" />
      </div>

      <div class="form-row">
        <label>Temperature (°F)</label>
        <input type="number" id="f-temp" value="72.5" step="0.1" />
      </div>

      <div class="form-row">
        <label>Fuel Price ($/gallon)</label>
        <input type="number" id="f-fuel" value="3.45" step="0.01" />
      </div>

      <div class="form-row">
        <label>CPI (Consumer Price Index)</label>
        <input type="number" id="f-cpi" value="220.5" step="0.01" />
      </div>

      <div class="form-row">
        <label>Unemployment Rate (%)</label>
        <input type="number" id="f-unemp" value="7.2" step="0.1" />
      </div>

      <div class="form-row">
        <label>Holiday Week?</label>
        <div class="toggle-row">
          <button class="toggle-btn active" id="hol-no"  onclick="setHoliday(0)">No</button>
          <button class="toggle-btn"        id="hol-yes" onclick="setHoliday(1)">Yes — Holiday</button>
        </div>
      </div>

      <div class="form-row">
        <label>Previous Week Sales (optional)</label>
        <input type="number" id="f-prev" placeholder="Leave blank to auto-fill" step="1" />
      </div>

      <button class="predict-btn" id="predict-btn" onclick="runPredict()">
        Predict Sales
      </button>

      <div class="error-box" id="error-box"></div>

      <div class="result-area" id="result-area">
        <div class="result-label">Predicted Weekly Sales</div>
        <div class="result-value" id="result-value">—</div>
        <div class="result-model" id="result-model"></div>
      </div>
    </div>

    <!-- Right: Sales History Chart -->
    <div class="card">
      <div class="card-title">Historical Sales Trend</div>
      <div class="chart-controls">
        <select class="store-select-sm" id="chart-store" onchange="loadHistory()">
          <script>for(let i=1;i<=45;i++) document.write(`<option value="${i}">Store ${i}</option>`);</script>
        </select>
        <span class="weeks-label" id="weeks-label"></span>
      </div>
      <div class="chart-wrapper">
        <canvas id="history-chart"></canvas>
      </div>

      <!-- Predicted point highlight -->
      <div id="pred-callout" style="display:none; margin-top:16px; padding:14px; background:rgba(59,130,246,.1); border:1px solid rgba(59,130,246,.3); border-radius:8px;">
        <div style="font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.5px;">Latest Prediction</div>
        <div style="font-family:'Syne',sans-serif;font-size:20px;font-weight:700;color:var(--accent2);margin-top:4px;" id="callout-val"></div>
        <div style="font-size:11px;color:var(--muted);font-family:'DM Mono',monospace;margin-top:2px;" id="callout-date"></div>
      </div>
    </div>
  </div>

  <!-- Model Comparison -->
  <div class="card" style="margin-bottom:24px;">
    <div class="card-title">Model Comparison</div>
    <div class="models-grid" id="models-grid">
      <div class="model-card"><div class="skeleton" style="height:80px;"> </div></div>
      <div class="model-card"><div class="skeleton" style="height:80px;"> </div></div>
    </div>
  </div>

  <!-- Feature Importance -->
  <div class="card">
    <div class="card-title">Feature Importance</div>
    <div id="fi-container">
      <div class="skeleton" style="height:180px;"> </div>
    </div>
  </div>

</div><!-- end wrapper -->

<script>
const API = 'http://localhost:5000';
let holidayFlag = 0;
let histChart   = null;
let metaCache   = null;
let lastPred    = null;

function setHoliday(v) {
  holidayFlag = v;
  document.getElementById('hol-no').classList.toggle('active', v === 0);
  document.getElementById('hol-yes').classList.toggle('active', v === 1);
}

async function runPredict() {
  const btn = document.getElementById('predict-btn');
  const err = document.getElementById('error-box');
  const res = document.getElementById('result-area');

  err.classList.remove('show');
  btn.disabled = true;
  btn.innerHTML = '<span class="loading-spin"></span>';

  const prevRaw = document.getElementById('f-prev').value;
  const body = {
    store:       parseInt(document.getElementById('f-store').value),
    date:        document.getElementById('f-date').value,
    temperature: parseFloat(document.getElementById('f-temp').value),
    fuel_price:  parseFloat(document.getElementById('f-fuel').value),
    cpi:         parseFloat(document.getElementById('f-cpi').value),
    unemployment:parseFloat(document.getElementById('f-unemp').value),
    holiday_flag: holidayFlag,
  };
  if (prevRaw) body.prev_week_sales = parseFloat(prevRaw);

  try {
    const r = await fetch(`${API}/predict`, {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify(body)
    });
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || 'API error');

    const sales = data.predicted_sales;
    document.getElementById('result-value').textContent = '$' + Math.round(sales).toLocaleString();
    document.getElementById('result-model').textContent = 'Model: ' + data.model_used;
    res.classList.add('show');
    lastPred = { date: body.date, sales };
    addPredictionToChart(body.date, sales);

  } catch(e) {
    err.textContent = '⚠ ' + e.message;
    err.classList.add('show');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Predict Sales';
  }
}

function addPredictionToChart(dateStr, sales) {
  if (!histChart) return;
  const labels = histChart.data.labels;
  const actDs  = histChart.data.datasets[0];
  const predDs = histChart.data.datasets[1];

  predDs.data = predDs.data.map(() => null);
  const existIdx = labels.indexOf(dateStr);
  if (existIdx >= 0) {
    predDs.data[existIdx] = sales;
  } else {
    labels.push(dateStr);
    actDs.data.push(null);
    predDs.data.push(sales);
    if (labels.length > 60) {
      labels.shift(); actDs.data.shift(); predDs.data.shift();
    }
  }
  histChart.update();

  const callout = document.getElementById('pred-callout');
  callout.style.display = 'block';
  document.getElementById('callout-val').textContent = '$' + Math.round(sales).toLocaleString();
  document.getElementById('callout-date').textContent = dateStr;
}

async function loadHistory() {
  const store = document.getElementById('chart-store').value;
  document.getElementById('f-store').value = store;
  try {
    const r = await fetch(`${API}/history?store=${store}&n=52`);
    const data = await r.json();
    renderChart(data.history);
    document.getElementById('weeks-label').textContent = `${data.history.length} weeks`;
  } catch(e) {
    document.getElementById('weeks-label').textContent = 'Failed to load';
  }
}

function renderChart(history) {
  const ctx = document.getElementById('history-chart').getContext('2d');
  if (histChart) histChart.destroy();

  const labels = history.map(r => r.date);
  const sales  = history.map(r => r.sales);

  histChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [
        {
          label: 'Actual Sales',
          data: sales,
          borderColor: '#3b82f6',
          backgroundColor: 'rgba(59,130,246,.08)',
          borderWidth: 2,
          pointRadius: 0,
          pointHoverRadius: 4,
          fill: true,
          tension: .3,
        },
        {
          label: 'Predicted',
          data: new Array(labels.length).fill(null),
          borderColor: '#f59e0b',
          backgroundColor: 'rgba(245,158,11,.2)',
          borderWidth: 0,
          pointRadius: 8,
          pointHoverRadius: 10,
          pointBackgroundColor: '#f59e0b',
          pointBorderColor: '#fff',
          pointBorderWidth: 2,
          showLine: false,
        }
      ]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      animation: { duration: 400 },
      interaction: { intersect: false, mode: 'index' },
      plugins: {
        legend: {
          labels: { color: '#94a3b8', font: { family: 'DM Mono', size: 11 }, boxWidth: 12 }
        },
        tooltip: {
          backgroundColor: '#181c23', borderColor: '#252932', borderWidth: 1,
          titleColor: '#e2e8f0', bodyColor: '#94a3b8',
          titleFont: { family: 'Syne', size: 12, weight: '600' },
          bodyFont:  { family: 'DM Mono', size: 11 },
          callbacks: {
            label: ctx => {
              const v = ctx.raw;
              return v != null ? ` $${Math.round(v).toLocaleString()}` : null;
            }
          }
        }
      },
      scales: {
        x: {
          ticks: { color: '#6b7280', font: { family:'DM Mono', size:10 }, maxTicksLimit: 8 },
          grid:  { color: 'rgba(255,255,255,.04)' },
        },
        y: {
          ticks: {
            color: '#6b7280', font: { family:'DM Mono', size:10 },
            callback: v => '$' + (v/1e6).toFixed(1)+'M'
          },
          grid: { color: 'rgba(255,255,255,.04)' },
        }
      }
    }
  });
}

async function loadMetrics() {
  try {
    const r = await fetch(`${API}/metrics`);
    const m = await r.json();
    metaCache = m;

    // Status pill
    document.getElementById('model-status').textContent =
      m.best_model + ' · R² ' + (m.best_r2*100).toFixed(1)+'%';

    // Metric cards
    document.getElementById('metrics-row').innerHTML = `
      <div class="metric-card">
        <div class="metric-label">Best Model</div>
        <div class="metric-value" style="font-size:18px;line-height:1.2">${m.best_model}</div>
        <div class="metric-sub">selected automatically</div>
      </div>
      <div class="metric-card">
        <div class="metric-label">R² Score</div>
        <div class="metric-value">${(m.best_r2*100).toFixed(1)}%</div>
        <div class="metric-sub">variance explained</div>
      </div>
      <div class="metric-card">
        <div class="metric-label">RMSE</div>
        <div class="metric-value" style="font-size:20px">$${Math.round(m.best_rmse/1000)}K</div>
        <div class="metric-sub">avg prediction error</div>
      </div>
      <div class="metric-card">
        <div class="metric-label">Training Set</div>
        <div class="metric-value" style="font-size:20px">${m.train_size.toLocaleString()}</div>
        <div class="metric-sub">weekly records</div>
      </div>
    `;

    // Model comparison
    const models = m.all_model_results;
    const best   = m.best_model;
    const names  = Object.keys(models);
    document.getElementById('models-grid').innerHTML = names.map(name => {
      const mv = models[name];
      const isBest = name === best;
      return `
        <div class="model-card ${isBest ? 'best' : ''}">
          <div class="model-name">
            ${name} ${isBest ? '<span class="best-badge">Best</span>' : ''}
          </div>
          <div class="model-stats">
            <div class="stat"><div class="stat-key">R²</div><div class="stat-val">${mv.r2.toFixed(4)}</div></div>
            <div class="stat"><div class="stat-key">RMSE</div><div class="stat-val">$${Math.round(mv.rmse/1000)}K</div></div>
            <div class="stat"><div class="stat-key">CV R²</div><div class="stat-val">${mv.cv_r2.toFixed(4)}</div></div>
          </div>
        </div>`;
    }).join('');

    // Feature importance
    const fi  = m.feature_importance.slice(0, 10);
    const max = fi[0].importance;
    document.getElementById('fi-container').innerHTML = fi.map(f => `
      <div class="fi-row">
        <div class="fi-name">${f.feature}</div>
        <div class="fi-bar-wrap">
          <div class="fi-bar" style="width:${(f.importance/max*100).toFixed(1)}%"></div>
        </div>
        <div class="fi-pct">${(f.importance*100).toFixed(1)}%</div>
      </div>`).join('');

  } catch(e) {
    document.getElementById('model-status').textContent = 'Backend offline';
    document.getElementById('model-status').closest('.status-pill').style.background = 'rgba(239,68,68,.1)';
    document.getElementById('model-status').closest('.status-pill').style.borderColor = 'rgba(239,68,68,.25)';
    document.getElementById('model-status').closest('.status-pill').style.color = '#fca5a5';
  }
}

// Boot
loadMetrics();
loadHistory();
</script>
</body>
</html>
