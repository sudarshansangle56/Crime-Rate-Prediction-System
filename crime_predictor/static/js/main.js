// ── Globals ──────────────────────────────────────────
let currentCity = null;

// ── Upload ───────────────────────────────────────────
const uploadZone = document.getElementById('uploadZone');
const fileInput = document.getElementById('fileInput');

uploadZone.addEventListener('dragover', e => { e.preventDefault(); uploadZone.classList.add('dragover'); });
uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('dragover'));
uploadZone.addEventListener('drop', e => {
  e.preventDefault(); uploadZone.classList.remove('dragover');
  const file = e.dataTransfer.files[0];
  if (file) handleFile(file);
});
fileInput.addEventListener('change', () => { if (fileInput.files[0]) handleFile(fileInput.files[0]); });

function handleFile(file) {
  if (!file.name.endsWith('.csv')) { alert('Please upload a CSV file.'); return; }
  const formData = new FormData();
  formData.append('file', file);

  show('uploadProgress');
  animateProgress();

  fetch('/upload', { method: 'POST', body: formData })
    .then(r => r.json())
    .then(data => {
      if (data.error) { alert(data.error); hide('uploadProgress'); return; }
      document.getElementById('progressFill').style.width = '100%';
      document.getElementById('progressLabel').textContent = `✓ Loaded ${data.rows.toLocaleString()} rows`;
      setNavStatus(true);
      renderPreview(data);
      loadDashboard();
    })
    .catch(() => { alert('Upload failed. Try again.'); hide('uploadProgress'); });
}

function animateProgress() {
  const fill = document.getElementById('progressFill');
  let w = 0;
  const iv = setInterval(() => {
    w = Math.min(w + Math.random() * 15, 85);
    fill.style.width = w + '%';
    if (w >= 85) clearInterval(iv);
  }, 120);
}

function setNavStatus(active) {
  const el = document.getElementById('navStatus');
  el.innerHTML = active
    ? '<span class="status-dot active"></span> Dataset Ready'
    : '<span class="status-dot"></span> No Dataset';
}

// ── Preview Table ─────────────────────────────────────
function renderPreview(data) {
  const cols = data.columns;
  const rows = data.preview;
  let html = `<table class="data-table"><thead><tr>`;
  cols.forEach(c => html += `<th>${c}</th>`);
  html += `</tr></thead><tbody>`;
  rows.forEach(row => {
    html += '<tr>';
    cols.forEach(c => html += `<td>${row[c] ?? ''}</td>`);
    html += '</tr>';
  });
  html += '</tbody></table>';
  document.getElementById('previewTable').innerHTML = html;
  document.getElementById('previewMeta').textContent = `${data.rows.toLocaleString()} rows × ${data.cols} columns`;
  show('previewSection');
}

// ── Dashboard ─────────────────────────────────────────
function loadDashboard() {
  fetch('/dashboard').then(r => r.json()).then(data => {
    if (data.error) return;
    renderStats(data);
    renderInsights(data.insights);
    populateCities(data.cities);
    show('dashboardSection');
    show('chartsSection');
    show('citySection');
    loadCharts();
    scrollToSection('dashboardSection');
  });
}

function renderStats(data) {
  const riskStyle = `color:${data.risk_color}`;
  const grid = document.getElementById('statsGrid');
  grid.innerHTML = `
    <div class="stat-card">
      <div class="stat-icon">📋</div>
      <div class="stat-label">Total Records</div>
      <div class="stat-value">${data.total_records.toLocaleString()}</div>
    </div>
    <div class="stat-card">
      <div class="stat-icon">🏙️</div>
      <div class="stat-label">Cities Covered</div>
      <div class="stat-value">${data.num_cities}</div>
    </div>
    <div class="stat-card">
      <div class="stat-icon">🔥</div>
      <div class="stat-label">Most Crime-Prone City</div>
      <div class="stat-value" style="font-size:1.3rem">${data.top_city}</div>
      <div class="stat-sub">${data.top_city_count.toLocaleString()} incidents</div>
    </div>
    <div class="stat-card">
      <div class="stat-icon">⚠️</div>
      <div class="stat-label">Risk Level (Top City)</div>
      <div class="stat-value" style="${riskStyle}">${data.risk_emoji} ${data.risk_label}</div>
    </div>
    <div class="stat-card">
      <div class="stat-icon">🔍</div>
      <div class="stat-label">Most Common Crime</div>
      <div class="stat-value" style="font-size:1.1rem">${data.common_crime}</div>
    </div>
  `;
}

function renderInsights(insights) {
  const bullets = ['▸', '▸', '▸', '▸', '▸'];
  let html = '';
  insights.forEach((ins, i) => {
    html += `<div class="insight-item" style="animation-delay:${i * 0.08}s">
      <span class="insight-bullet">${bullets[i] || '▸'}</span>
      <span>${ins}</span>
    </div>`;
  });
  document.getElementById('insightsList').innerHTML = html;
}

function refreshInsights() { loadDashboard(); }

function populateCities(cities) {
  const sel = document.getElementById('citySelect');
  sel.innerHTML = '<option value="">— Select a City —</option>';
  cities.forEach(c => { const opt = document.createElement('option'); opt.value = opt.textContent = c; sel.appendChild(opt); });
}

// ── Charts ────────────────────────────────────────────
function loadCharts() {
  fetch('/charts/overview').then(r => r.json()).then(data => {
    if (data.error) return;
    document.getElementById('barChart').src = 'data:image/png;base64,' + data.bar;
    document.getElementById('pieChart').src = 'data:image/png;base64,' + data.pie;
    document.getElementById('lineChart').src = 'data:image/png;base64,' + data.line;
  });
}

// ── City Analysis ─────────────────────────────────────
function loadCity() {
  const city = document.getElementById('citySelect').value;
  if (!city) return;
  currentCity = city;

  fetch(`/city/${encodeURIComponent(city)}`).then(r => r.json()).then(data => {
    if (data.error) { alert(data.error); return; }

    const riskStyle = `background:${data.risk_color}22;color:${data.risk_color};border:1px solid ${data.risk_color}44`;
    const statsEl = document.getElementById('cityStats');
    statsEl.innerHTML = `
      <div class="city-stat"><div class="city-stat-label">City</div><div class="city-stat-val">${data.city}</div></div>
      <div class="city-stat"><div class="city-stat-label">Total Crimes</div><div class="city-stat-val">${data.total.toLocaleString()}</div></div>
      <div class="city-stat"><div class="city-stat-label">Risk Level</div>
        <div class="city-stat-val risk-badge" style="${riskStyle}">${data.risk_emoji} ${data.risk_label}</div></div>
    `;
    show('cityStats');

    document.getElementById('cityCharts').innerHTML = `
      <div class="chart-card"><div class="chart-label">Crime Category Distribution</div>
        <div class="chart-img-wrap"><img src="data:image/png;base64,${data.city_pie}" class="chart-img"/></div></div>
      <div class="chart-card"><div class="chart-label">Year-wise Crime Trend</div>
        <div class="chart-img-wrap"><img src="data:image/png;base64,${data.city_line}" class="chart-img"/></div></div>
    `;

    // Weapon breakdown
    if (data.weapon_dist && Object.keys(data.weapon_dist).length) {
      const maxW = Math.max(...Object.values(data.weapon_dist));
      let whtml = '';
      Object.entries(data.weapon_dist).forEach(([name, count]) => {
        const pct = Math.round((count / maxW) * 100);
        whtml += `<div class="weapon-row">
          <span class="weapon-name">${name}</span>
          <div class="weapon-bar-bg"><div class="weapon-bar-fill" style="width:${pct}%"></div></div>
          <span class="weapon-count">${count}</span>
        </div>`;
      });
      document.getElementById('weaponBars').innerHTML = whtml;
      show('weaponSection');
    }

    document.getElementById('reportBtn').style.display = 'inline-block';
    hide('predictionSection');
  });
}

// ── Prediction ────────────────────────────────────────
function runPrediction() {
  const city = document.getElementById('citySelect').value;
  if (!city) { alert('Please select a city first.'); return; }

  fetch(`/predict/${encodeURIComponent(city)}`).then(r => r.json()).then(data => {
    if (data.error) { alert(data.error); return; }

    const riskStyle = `background:${data.risk_color}22;color:${data.risk_color};border:1px solid ${data.risk_color}44`;
    document.getElementById('predictionCard').innerHTML = `
      <div class="pred-header">
        <div>
          <div style="font-size:.75rem;color:var(--muted);text-transform:uppercase;letter-spacing:.1em;margin-bottom:.3rem">Prediction for</div>
          <div class="pred-city">${data.city}</div>
        </div>
        <div class="pred-value-box">
          <div class="pred-year">${data.next_year} Forecast</div>
          <div class="pred-number">${data.predicted.toLocaleString()}</div>
          <div class="pred-label">Predicted Crimes</div>
        </div>
        <div class="pred-risk risk-badge" style="${riskStyle}">${data.risk_emoji} ${data.risk_label} Risk</div>
      </div>
      <div class="pred-chart">
        <img src="data:image/png;base64,${data.chart}" class="chart-img"/>
        <div class="pred-r2">Model R² Score: <strong>${data.r2}</strong> (Linear Regression on ${data.history.length} years of data)</div>
      </div>
    `;
    show('predictionSection');
    scrollToSection('predictionSection');
  });
}

// ── Report Download ───────────────────────────────────
function downloadReport() {
  if (!currentCity) return;
  window.location.href = `/report/${encodeURIComponent(currentCity)}`;
}

// ── Helpers ───────────────────────────────────────────
function show(id) { document.getElementById(id)?.classList.remove('hidden'); }
function hide(id) { document.getElementById(id)?.classList.add('hidden'); }
function scrollToSection(id) { setTimeout(() => document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100); }

// ── Auto-load if dataset present ─────────────────────
window.addEventListener('DOMContentLoaded', () => {
  const preloadedBadge = document.querySelector('.preloaded-badge');
  if (preloadedBadge) {
    // Dataset already exists, auto-load dashboard
    setTimeout(loadDashboard, 300);
  }
});
