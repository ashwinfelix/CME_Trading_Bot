const BIAS_COLORS = {
  "STRONG BUY": "#16c784",
  "BUY": "#4caf50",
  "NEUTRAL": "#9e9e9e",
  "SELL": "#ef5350",
  "STRONG SELL": "#d32f2f",
};
const BIAS_ARROWS = {
  "STRONG BUY": "▲▲",
  "BUY": "▲",
  "NEUTRAL": "–",
  "SELL": "▼",
  "STRONG SELL": "▼▼",
};

const el = (id) => document.getElementById(id);
const avatarEl = el("avatar");
const statusEl = el("status");
const titleEl = el("title");
const contentEl = el("content");
const errorEl = el("errorBanner");
const symbolSel = el("symbol");
const balanceInput = el("balance");
const riskInput = el("riskPct");

const prefs = JSON.parse(localStorage.getItem("cme-bot-prefs") || "{}");
let refreshTimer = null;
let refreshMs = 45000;

function savePrefs() {
  localStorage.setItem(
    "cme-bot-prefs",
    JSON.stringify({ symbol: symbolSel.value, balance: balanceInput.value, riskPct: riskInput.value })
  );
}

function fmt(n, decimals = 2) {
  return Number(n).toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

async function loadSymbols() {
  const res = await fetch("/api/symbols");
  const symbols = await res.json();
  symbolSel.innerHTML = symbols.map((s) => `<option value="${s.symbol}">${s.symbol} – ${s.name}</option>`).join("");
  symbolSel.value = prefs.symbol && symbols.some((s) => s.symbol === prefs.symbol) ? prefs.symbol : "ES";
  if (prefs.balance) balanceInput.value = prefs.balance;
  if (prefs.riskPct) riskInput.value = prefs.riskPct;
}

function setAvatar(color, text) {
  avatarEl.style.backgroundColor = color;
  avatarEl.textContent = text;
}

function renderPlan(tp) {
  if (!tp) {
    return `<p class="no-plan">No clear directional edge right now - no trade plan suggested.</p>`;
  }
  const dirColor = tp.direction === "BUY" ? "var(--buy)" : "var(--sell)";
  const note = tp.note ? `<div style="color:#e0a020;font-size:12px;margin-top:4px">${tp.note}</div>` : "";
  return `
    <div class="plan-card">
      <span class="plan-title" style="color:${dirColor}">${tp.direction} plan</span>
      <span style="color:var(--muted)">(ATR ${fmt(tp.atr)})</span>
      <div class="plan-grid">
        <div><span class="label">Entry</span>${fmt(tp.entry)}</div>
        <div><span class="label">Stop</span><span style="color:var(--sell)">${fmt(tp.stop)}</span></div>
        <div><span class="label">Target</span><span style="color:var(--buy)">${fmt(tp.target)}</span></div>
        <div><span class="label">Size</span>${tp.contracts} contract(s)</div>
        <div><span class="label">Risk</span>$${fmt(tp.dollar_risk, 0)}</div>
        <div><span class="label">Reward</span>$${fmt(tp.dollar_reward, 0)}</div>
      </div>
      <div style="color:var(--muted);font-size:12px">
        Margin used: $${fmt(tp.margin_used, 0)} &middot; available: $${fmt(tp.margin_available, 0)}
      </div>
      ${note}
    </div>`;
}

function renderStrategies(results) {
  const rows = results
    .map(
      (r) => `
      <tr>
        <td>${r.name}</td>
        <td style="color:var(--dim)">${r.timeframe}</td>
        <td class="sig ${r.signal}">${r.signal}</td>
        <td class="conf">${Math.round(r.confidence * 100)}%</td>
      </tr>
      <tr class="reason"><td colspan="4">${r.reason}</td></tr>`
    )
    .join("");
  return `<table class="strategies">${rows}</table>`;
}

function renderHeadlines(headlines) {
  if (!headlines || !headlines.length) return "";
  const items = headlines
    .slice(0, 6)
    .map((h) => `<li>${h.title} <span class="src">(${h.source})</span></li>`)
    .join("");
  return `<div class="card"><div class="section-title">News</div><ul class="headlines">${items}</ul></div>`;
}

function render(data) {
  const bias = data.ensemble.bias;
  const color = BIAS_COLORS[bias] || "var(--neutral)";
  setAvatar(color, BIAS_ARROWS[bias] || "–");
  titleEl.textContent = `${data.spec.name} (${data.symbol})`;
  statusEl.textContent = "Live · auto-refreshing";

  let html = "";
  if (data.snapshot) {
    const s = data.snapshot;
    const changeClass = s.change >= 0 ? "pos" : "neg";
    html += `
      <div class="card">
        <div class="price-row">
          <span class="price">${fmt(s.last_price)}</span>
          <span class="change ${changeClass}">${s.change >= 0 ? "+" : ""}${fmt(s.change)} (${s.change_pct >= 0 ? "+" : ""}${fmt(s.change_pct)}%)</span>
        </div>
        <div class="bias-row">
          <span class="bias-pill" style="background:${color}22;color:${color}">${bias}</span>
          <span class="bias-score">score ${data.ensemble.score >= 0 ? "+" : ""}${fmt(data.ensemble.score)}</span>
        </div>
      </div>`;
  }

  html += `<div class="card">${renderPlan(data.trade_plan)}</div>`;
  html += `<div class="card"><div class="section-title">Strategy breakdown</div>${renderStrategies(data.ensemble.results)}</div>`;
  html += renderHeadlines(data.headlines);

  contentEl.innerHTML = html;
}

function showError(message) {
  errorEl.textContent = `⚠ ${message}`;
  errorEl.style.display = "block";
}

function clearError() {
  errorEl.style.display = "none";
}

async function refresh() {
  statusEl.textContent = "Refreshing…";
  const params = new URLSearchParams({
    symbol: symbolSel.value,
    balance: balanceInput.value || "25000",
    risk_pct: riskInput.value || "1",
  });
  try {
    const res = await fetch(`/api/signal?${params}`);
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || `server error (${res.status})`);
    }
    const data = await res.json();
    clearError();
    render(data);
    refreshMs = (data.refresh_interval_seconds || 45) * 1000;
  } catch (err) {
    setAvatar("#9e9e9e", "!");
    statusEl.textContent = "Error";
    showError(err.message || "failed to fetch signal");
  } finally {
    scheduleNext();
  }
}

function scheduleNext() {
  if (refreshTimer) clearTimeout(refreshTimer);
  refreshTimer = setTimeout(refresh, refreshMs);
}

function restartRefresh() {
  savePrefs();
  contentEl.innerHTML = `<div class="skeleton">Fetching live data&hellip;</div>`;
  refresh();
}

symbolSel.addEventListener("change", restartRefresh);
let debounceTimer = null;
[balanceInput, riskInput].forEach((input) =>
  input.addEventListener("input", () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(restartRefresh, 600);
  })
);

document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible") refresh();
});

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
}

loadSymbols().then(refresh);
