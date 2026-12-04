
"""Starlette JSON REST API and interactive dashboard for LeetCode Profile Analysis ML models."""

from __future__ import annotations

import json
import os
import time
import secrets

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Route

from config.config import (
    CATALOG_SUMMARY_REPORT,
    MODEL_FILE,
    MODEL_METADATA_FILE,
    PROBLEM_CATALOG_CLEANED_FILE,
    REGRESSOR_MODEL_FILE,
)

from src.prediction import ReadinessPredictor

from assessment.engine import (
    create_assessment,
    get_current_question,
    submit_code,
    get_assessment_result,
)


# =========================================================
# CONFIGURATION
# =========================================================

_predictor: ReadinessPredictor | None = None

ASSESSMENT_SESSIONS = {}

ASSESSMENT_API_KEY = os.environ.get(
    "ASSESSMENT_API_KEY", ""
)


def verify_assessment_key(request: Request) -> bool:
    supplied_key = request.headers.get(
        "X-Assessment-Key", ""
    )

    return (
        bool(ASSESSMENT_API_KEY)
        and secrets.compare_digest(
            supplied_key,
            ASSESSMENT_API_KEY
        )
    )


def _get_predictor() -> ReadinessPredictor:
    global _predictor

    if _predictor is None:
        _predictor = ReadinessPredictor(
            classifier_path=MODEL_FILE,
            regressor_path=REGRESSOR_MODEL_FILE,
            catalog_path=PROBLEM_CATALOG_CLEANED_FILE,
        )

    return _predictor


# =========================================================
# ORIGINAL LEETCODE DASHBOARD
# =========================================================

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>LeetCode Profile Analysis - ML Model Dashboard</title>
  <style>
    :root {
      --bg: #0b1120;
      --card: #131c31;
      --subcard: #0b1324;
      --border: #26334d;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --green: #22c55e;
      --amber: #f59e0b;
      --red: #ef4444;
    }
    * { box-sizing: border-box; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }
    body { margin: 0; background: var(--bg); color: var(--text); padding: 24px; }
    .container { max-width: 1220px; margin: 0 auto; }
    .topbar { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 12px; margin-bottom: 18px; }
    h1 { margin: 0 0 4px; font-size: 1.8rem; }
    .subtitle { color: var(--muted); font-size: 0.92rem; }
    .model-pill { background: #16223b; border: 1px solid var(--border); border-radius: 10px; padding: 8px 12px; font-size: 0.8rem; color: var(--muted); }
    .model-pill strong { color: var(--accent); }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 20px; margin-bottom: 18px; }
    .search-bar { display: flex; gap: 10px; flex-wrap: wrap; }
    .search-bar input {
      flex: 1; min-width: 260px; padding: 12px 14px; border-radius: 10px;
      border: 1px solid var(--border); background: var(--subcard); color: var(--text); font-size: 1rem;
    }
    button { cursor: pointer; border: none; border-radius: 10px; padding: 11px 18px; font-weight: 600; transition: opacity 0.15s; }
    button:hover { opacity: 0.9; }
    .btn-live { background: var(--green); color: #052e16; font-size: 0.95rem; }
    .btn-primary { background: var(--accent); color: #082f49; font-size: 0.9rem; width: 100%; margin-top: 12px; }
    .btn-assessment { background: var(--green); color: #052e16; font-size: 0.95rem; width: 100%; margin-top: 16px; padding: 13px 18px; }
    .btn-chip { background: #1e293b; color: var(--text); border: 1px solid var(--border); padding: 6px 11px; font-size: 0.8rem; border-radius: 999px; }
    .chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; align-items: center; }
    .grid { display: grid; grid-template-columns: 350px 1fr; gap: 18px; align-items: start; }
    @media (max-width: 940px) { .grid { grid-template-columns: 1fr; } }
    .form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    label { display: block; font-size: 0.78rem; color: var(--muted); margin-bottom: 4px; }
    .form-grid input { width: 100%; padding: 8px 10px; border-radius: 8px; border: 1px solid var(--border); background: var(--subcard); color: var(--text); }
    .profile-header { display: flex; gap: 16px; align-items: center; flex-wrap: wrap; margin-bottom: 14px; }
    .avatar { width: 64px; height: 64px; border-radius: 50%; border: 2px solid var(--accent); object-fit: cover; background: var(--subcard); }
    .badge-pill { display: inline-block; padding: 5px 12px; border-radius: 999px; background: rgba(56,189,248,0.16); color: var(--accent); font-weight: 700; font-size: 0.85rem; }
    .score-cards { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 14px; }
    .score-hero { background: var(--subcard); border: 1px solid var(--border); border-radius: 12px; padding: 14px; }
    .score-hero .num { font-size: 1.9rem; font-weight: 800; margin-top: 4px; color: var(--accent); }
    .stats-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(112px, 1fr)); gap: 10px; margin: 14px 0; }
    .stat-box { background: var(--subcard); border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px; }
    .stat-label { font-size: 0.74rem; color: var(--muted); }
    .stat-val { font-size: 1.15rem; font-weight: 700; margin-top: 2px; }
    .easy { color: #22c55e; } .medium { color: #f59e0b; } .hard { color: #ef4444; }
    .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 14px; }
    @media (max-width: 720px) { .two-col, .score-cards { grid-template-columns: 1fr; } }
    .subbox { background: var(--subcard); border: 1px solid var(--border); border-radius: 10px; padding: 14px; }
    .subbox h3 { margin: 0 0 10px; font-size: 0.94rem; color: var(--accent); }
    .bar-wrap { margin: 7px 0; }
    .bar-label { display: flex; justify-content: space-between; font-size: 0.8rem; margin-bottom: 3px; }
    .bar-bg { height: 7px; background: #1e293b; border-radius: 6px; overflow: hidden; }
    .bar-fill { height: 100%; background: var(--accent); }
    .badges-wrap { display: flex; flex-wrap: wrap; gap: 10px; }
    .ach-card { display: flex; align-items: center; gap: 8px; background: #162036; border: 1px solid var(--border); border-radius: 10px; padding: 8px 10px; font-size: 0.82rem; }
    .ach-card img { width: 28px; height: 28px; object-fit: contain; }
    .tag-wrap { display: flex; flex-wrap: wrap; gap: 6px; }
    .tag { background: #1e293b; border: 1px solid var(--border); border-radius: 6px; padding: 4px 8px; font-size: 0.78rem; }
    .tag-weak { border-color: rgba(245,158,11,0.5); color: #fcd34d; }
    table { width: 100%; border-collapse: collapse; font-size: 0.84rem; }
    th, td { text-align: left; padding: 8px 6px; border-bottom: 1px solid var(--border); }
    th { color: var(--muted); font-weight: 600; font-size: 0.76rem; }
    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; }
    .status-msg { margin-top: 10px; font-size: 0.88rem; color: var(--accent); }
    .error-msg { margin-top: 10px; font-size: 0.88rem; color: #f87171; }
    ul { padding-left: 18px; margin: 6px 0; }
    li { margin-bottom: 6px; font-size: 0.86rem; }
  </style>
</head>
<body>
  <div class="container">
    <div class="topbar">
      <div>
        <h1>LeetCode Profile Analysis - ML Dashboard</h1>
        <div class="subtitle">AI Placement Management System &bull; Dual Classifier + Regressor Models + Live LeetCode Fetcher</div>
      </div>
      <div class="model-pill" id="model-pill">Loading model metadata...</div>
    </div>

    <div class="card">
      <div class="search-bar">
        <input id="live_input" placeholder="Enter LeetCode username or profile URL (e.g. lee215 or https://leetcode.com/u/lee215/)" />
        <button class="btn-live" onclick="fetchAndAnalyze()">Fetch Live LeetCode Profile</button>
      </div>
      <div class="chips">
        <span style="font-size:0.8rem;color:var(--muted);">Try live profiles:</span>
        <button class="btn-chip" onclick="quickLive('lee215')">lee215</button>
        <button class="btn-chip" onclick="quickLive('neal_wu')">neal_wu</button>
        <button class="btn-chip" onclick="quickLive('StefanPochmann')">StefanPochmann</button>
      </div>
      <div id="status" class="status-msg"></div>
      <div id="err" class="error-msg"></div>
    </div>

    <div class="grid">
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
          <strong style="font-size:0.95rem;">Candidate Metrics</strong>
          <span style="font-size:0.75rem;color:var(--muted);">Auto-filled on live fetch</span>
        </div>
        <div class="form-grid">
          <div><label>Username</label><input id="username" value="candidate_1" /></div>
          <div><label>Easy Solved</label><input id="easy_solved" type="number" value="110" /></div>
          <div><label>Medium Solved</label><input id="medium_solved" type="number" value="145" /></div>
          <div><label>Hard Solved</label><input id="hard_solved" type="number" value="28" /></div>
          <div><label>Acceptance Rate (%)</label><input id="acceptance_rate" type="number" step="0.1" value="58.5" /></div>
          <div><label>Contest Rating</label><input id="contest_rating" type="number" step="1" value="1685" /></div>
          <div><label>Contests Attended</label><input id="contests_attended" type="number" value="12" /></div>
          <div><label>Streak Days</label><input id="streak_days" type="number" value="42" /></div>
          <div><label>Active Days (1Y)</label><input id="active_days_last_year" type="number" value="175" /></div>
          <div><label>Core Topics (0-15)</label><input id="topics_covered" type="number" min="0" max="15" value="12" /></div>
        </div>
        <button class="btn-primary" onclick="predictManual()">Run ML Model on Metrics</button>
      </div>

      <div class="card" id="analysis-panel">
        <div style="color:var(--muted);">Loading initial prediction...</div>
      </div>
    </div>
  </div>

  <script>
    async function loadModelInfo() {
      try {
        const res = await fetch('/model/info');
        if (!res.ok) return;
        const m = await res.json();
        const clsM = m.classifier_test_metrics[m.selected_classifier];
        const regM = m.regressor_test_metrics[m.selected_regressor];
        document.getElementById('model-pill').innerHTML =
          `Classifier: <strong>${m.selected_classifier}</strong> (${(clsM.accuracy * 100).toFixed(1)}% acc) &bull; ` +
          `Regressor: <strong>${m.selected_regressor}</strong> (R² ${regM.r2_score}, RMSE ${regM.rmse})`;
      } catch (_) {}
    }

    function quickLive(u) {
      document.getElementById('live_input').value = u;
      fetchAndAnalyze();
    }

    function fillStatsForm(username, stats) {
      document.getElementById('username').value = username || 'candidate';
      const fields = ['easy_solved', 'medium_solved', 'hard_solved', 'acceptance_rate', 'contest_rating', 'contests_attended', 'streak_days', 'active_days_last_year', 'topics_covered'];
      fields.forEach(f => {
        if (stats && stats[f] !== undefined) document.getElementById(f).value = stats[f];
      });
    }

    function renderAnalysis(data) {
      window.latestProfileData = data;
      const panel = document.getElementById('analysis-panel');
      const details = data.profile_details || {};
      const stats = data.profile_stats || {};

      const avatarHtml = details.avatar
        ? `<img class="avatar" src="${details.avatar}" alt="avatar" />`
        : '';
      const metaParts = [
        details.country,
        details.company,
        details.school,
        stats.ranking ? `Global Rank #${stats.ranking.toLocaleString()}` : '',
        details.reputation ? `Reputation ${details.reputation.toLocaleString()}` : ''
      ].filter(Boolean).join(' &bull; ');

      const profileLink = details.profile_url
        ? `<a href="${details.profile_url}" target="_blank">View on LeetCode &nearr;</a>`
        : '';

      const breakdownHtml = Object.entries(data.score_breakdown || {}).map(([k, v]) => `
        <div class="bar-wrap">
          <div class="bar-label"><span>${k.replaceAll('_', ' ')}</span><span>${Number(v).toFixed(1)}%</span></div>
          <div class="bar-bg"><div class="bar-fill" style="width:${Math.min(100, Number(v))}%"></div></div>
        </div>
      `).join('');

      const probsHtml = Object.entries(data.class_probabilities || {}).map(([k, v]) => `
        <div class="bar-wrap">
          <div class="bar-label"><span>${k}</span><span>${(Number(v) * 100).toFixed(1)}%</span></div>
          <div class="bar-bg"><div class="bar-fill" style="width:${Math.min(100, Number(v) * 100)}%;background:#22c55e;"></div></div>
        </div>
      `).join('');

      const badgesHtml = (data.badges && data.badges.length)
        ? data.badges.map(b => `
            <div class="ach-card">
              ${b.icon ? `<img src="${b.icon}" alt="" />` : ''}
              <div>
                <div><strong>${b.name}</strong></div>
                <div style="font-size:0.72rem;color:var(--muted);">${b.creation_date || ''}</div>
              </div>
            </div>
          `).join('')
        : '<span style="color:var(--muted);font-size:0.84rem;">No public badges (manual input or none earned).</span>';

      const langsHtml = (data.languages && data.languages.length)
        ? data.languages.map(l => `<span class="tag">${l.language}: <strong>${l.problems_solved}</strong></span>`).join('')
        : '<span style="color:var(--muted);font-size:0.84rem;">N/A</span>';

      const topTopicsHtml = (data.topic_breakdown && data.topic_breakdown.length)
        ? data.topic_breakdown.slice(0, 12).map(t => `<span class="tag">${t.topic}: <strong>${t.problems_solved}</strong></span>`).join('')
        : '<span style="color:var(--muted);font-size:0.84rem;">N/A</span>';

      const weakTopicsHtml = (data.weak_topics && data.weak_topics.length)
        ? data.weak_topics.map(t => `<span class="tag tag-weak">${t}</span>`).join('')
        : '<span style="color:var(--muted);font-size:0.84rem;">Fetch a live profile to detect weak core topics.</span>';

      const recentRows = (data.recent_submissions && data.recent_submissions.length)
        ? data.recent_submissions.map(s => `
            <tr>
              <td><a href="${s.url}" target="_blank">${s.title}</a></td>
              <td>${s.difficulty || '-'}</td>
              <td>${s.lang || '-'}</td>
              <td style="color:var(--muted);">${s.submitted_at || ''}</td>
            </tr>
          `).join('')
        : '<tr><td colspan="4" style="color:var(--muted);">No recent accepted submissions available.</td></tr>';

      const recTips = (data.recommendations || []).map(t => `<li>${t}</li>`).join('');
      const recProblems = (data.recommended_problems || []).map(p => `
        <li><a href="${p.url}" target="_blank">#${p.question_id} ${p.title}</a> - <strong>${p.difficulty}</strong> (${p.acceptance_rate}% acc) [${(p.topic_tags || []).slice(0, 3).join(', ')}]</li>
      `).join('');

      panel.innerHTML = `
        <div class="profile-header">
          ${avatarHtml}
          <div style="flex:1;">
            <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
              <h2 style="margin:0;font-size:1.35rem;">${details.real_name || data.username}</h2>
              <span class="badge-pill">${data.predicted_readiness_level}</span>
            </div>
            <div style="color:var(--muted);font-size:0.84rem;margin-top:4px;">@${data.username} ${metaParts ? '&bull; ' + metaParts : ''} ${profileLink ? '&bull; ' + profileLink : ''}</div>
          </div>
        </div>

        <div class="score-cards">
          <div class="score-hero">
            <div class="stat-label">ML Regressor Predicted Score (${data.regressor_model || 'Regressor'})</div>
            <div class="num">${data.predicted_readiness_score} / 100</div>
          </div>
          <div class="score-hero">
            <div class="stat-label">Deterministic Benchmark Score</div>
            <div class="num" style="color:var(--green);">${data.rule_based_readiness_score} / 100</div>
          </div>
        </div>

        <div class="stats-row">
          <div class="stat-box"><div class="stat-label">Total Solved</div><div class="stat-val">${stats.total_solved ?? 0}</div></div>
          <div class="stat-box"><div class="stat-label">Easy</div><div class="stat-val easy">${stats.easy_solved ?? 0}</div></div>
          <div class="stat-box"><div class="stat-label">Medium</div><div class="stat-val medium">${stats.medium_solved ?? 0}</div></div>
          <div class="stat-box"><div class="stat-label">Hard</div><div class="stat-val hard">${stats.hard_solved ?? 0}</div></div>
          <div class="stat-box"><div class="stat-label">Acceptance</div><div class="stat-val">${stats.acceptance_rate ?? 0}%</div></div>
          <div class="stat-box"><div class="stat-label">Contest Rating</div><div class="stat-val">${stats.contest_rating ?? 0}</div></div>
          <div class="stat-box"><div class="stat-label">Contests</div><div class="stat-val">${stats.contests_attended ?? 0}</div></div>
          <div class="stat-box"><div class="stat-label">Streak / 1Y Days</div><div class="stat-val">${stats.streak_days ?? 0} / ${stats.active_days_last_year ?? 0}</div></div>
        </div>

        <div class="two-col">
          <div class="subbox">
            <h3>Score Component Breakdown</h3>
            ${breakdownHtml}
          </div>
          <div class="subbox">
            <h3>Classifier Probabilities (${data.classifier_model || 'Classifier'})</h3>
            ${probsHtml}
          </div>
        </div>

        <div class="two-col">
          <div class="subbox">
            <h3>Achievements &amp; Badges</h3>
            <div class="badges-wrap">${badgesHtml}</div>
          </div>
          <div class="subbox">
            <h3>Languages &amp; Weakest Core Topics</h3>
            <div class="tag-wrap" style="margin-bottom:10px;">${langsHtml}</div>
            <div style="font-size:0.78rem;color:var(--muted);margin-bottom:6px;">Weakest Core Interview Topics:</div>
            <div class="tag-wrap">${weakTopicsHtml}</div>
          </div>
        </div>

        <div class="subbox" style="margin-top:14px;">
          <h3>Top Practiced DSA Topics</h3>
          <div class="tag-wrap">${topTopicsHtml}</div>
        </div>

        <div class="subbox" style="margin-top:14px;">
          <h3>Recent Accepted Questions Done</h3>
          <table>
            <thead><tr><th>Problem</th><th>Difficulty</th><th>Language</th><th>Submitted</th></tr></thead>
            <tbody>${recentRows}</tbody>
          </table>
        </div>

        <div class="two-col">
          <div class="subbox">
            <h3>Preparation Recommendations</h3>
            <ul>${recTips}</ul>
          </div>
          <div class="subbox">
            <h3>Recommended Next Problems (From Catalog)</h3>
            <ul>${recProblems || '<li>No catalog recommendations available.</li>'}</ul>
          </div>
        </div>
      `;

      panel.insertAdjacentHTML('beforeend', `
        <div class="subbox" style="margin-top:16px;">
          <h3>Adaptive Coding Assessment</h3>
          <p style="color:var(--muted);font-size:0.86rem;">
            Start a separate coding test based on this LeetCode profile. The question difficulty adapts to your performance.
          </p>
          <button class="btn-assessment" id="start-assessment-btn" onclick="startAssessment()">
            Start Coding Assessment &rarr;
          </button>
          <div id="assessment-start-status" class="status-msg"></div>
        </div>
      `);
    }

    async function startAssessment() {
      const profileData = window.latestProfileData || {};
      const username = profileData.username || document.getElementById('username').value || 'candidate';
      const profile = profileData.profile_stats || {};
      const status = document.getElementById('assessment-start-status');
      const button = document.getElementById('start-assessment-btn');

      const assessmentTab = window.open('about:blank', '_blank');
      if (!assessmentTab) {
        status.textContent = 'Please allow pop-ups for this local site and click again.';
        return;
      }

      button.disabled = true;
      status.textContent = 'Creating your adaptive assessment...';
      try {
        const response = await fetch('/assessment/start-browser', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ student_id: username, profile })
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Could not start assessment.');
        assessmentTab.location.href = new URL(data.assessment_url, window.location.href).href;
        status.textContent = 'Assessment opened in a new tab.';
      } catch (error) {
        if (!assessmentTab.closed) assessmentTab.close();
        status.textContent = error.message || 'Could not start assessment.';
      } finally {
        button.disabled = false;
      }
    }

    async function fetchAndAnalyze() {
      const raw = document.getElementById('live_input').value.trim();
      const err = document.getElementById('err');
      const status = document.getElementById('status');
      err.textContent = '';
      if (!raw) { err.textContent = 'Please enter a LeetCode username or profile URL.'; return; }

      status.textContent = 'Connecting live to LeetCode and running ML models...';
      try {
        const res = await fetch('/predict?username=' + encodeURIComponent(raw));
        const data = await res.json();
        status.textContent = '';
        if (!res.ok) { err.textContent = data.error || 'Could not fetch profile.'; return; }
        fillStatsForm(data.username, data.profile_stats);
        renderAnalysis(data);
      } catch (e) {
        status.textContent = '';
        err.textContent = 'Network error while fetching profile.';
      }
    }

    async function predictManual() {
      const err = document.getElementById('err');
      err.textContent = '';
      const payload = {
        username: document.getElementById('username').value,
        easy_solved: Number(document.getElementById('easy_solved').value),
        medium_solved: Number(document.getElementById('medium_solved').value),
        hard_solved: Number(document.getElementById('hard_solved').value),
        acceptance_rate: Number(document.getElementById('acceptance_rate').value),
        contest_rating: Number(document.getElementById('contest_rating').value),
        contests_attended: Number(document.getElementById('contests_attended').value),
        streak_days: Number(document.getElementById('streak_days').value),
        active_days_last_year: Number(document.getElementById('active_days_last_year').value),
        topics_covered: Number(document.getElementById('topics_covered').value)
      };
      const res = await fetch('/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!res.ok) { err.textContent = data.error || 'Prediction failed'; return; }
      renderAnalysis(data);
    }

    document.getElementById('live_input').addEventListener('keydown', (e) => {
      if (e.key === 'Enter') fetchAndAnalyze();
    });

    loadModelInfo();
    predictManual();
  </script>
</body>
</html>
"""


# =========================================================
# ORIGINAL DASHBOARD AND PREDICTION ENDPOINTS
# =========================================================

async def root(request: Request) -> HTMLResponse:
    """Serve the interactive dual-model dashboard."""
    return HTMLResponse(DASHBOARD_HTML)


async def api_overview(request: Request) -> JSONResponse:
    """Return service overview and available JSON endpoints."""
    return JSONResponse(
        {
            "service": "LeetCode Profile Analysis ML API",
            "module": "AI Placement Management System",
            "endpoints": {
                "GET /": "Interactive dual-model dashboard",
                "GET /api": "JSON API endpoint summary",
                "GET /health": "Check API, classifier, regressor, and catalog status",
                "GET /model/info": "Return trained classifier and regressor metrics and metadata",
                "GET /catalog/summary": "Return LeetCode problem catalog statistics",
                "GET /predict?username=<handle_or_url>": "Fetch live LeetCode profile and predict readiness",
                "GET /predict/{username}": "Fetch live LeetCode profile by username and predict readiness",
                "POST /predict": "Predict readiness score and level from profile JSON",
                "POST /assessment/start": "Start a coding assessment (protected server-to-server endpoint)",
                "POST /assessment/start-browser": "Start an assessment from the local dashboard",
                "GET /assessment/{token}/editor": "Open browser-based coding assessment UI",
                "GET /assessment/{token}": "Get current assessment question",
                "POST /assessment/{token}/submit": "Submit Python code",
                "GET /assessment/{token}/result": "Get assessment result",
            },
        }
    )


async def health(request: Request) -> JSONResponse:
    """Return API health and trained model artifact availability."""
    classifier_ready = MODEL_FILE.exists()
    regressor_ready = REGRESSOR_MODEL_FILE.exists()
    catalog_ready = PROBLEM_CATALOG_CLEANED_FILE.exists()

    return JSONResponse(
        {
            "status": "ok" if (classifier_ready and regressor_ready) else "model_missing",
            "classifier_exists": classifier_ready,
            "regressor_exists": regressor_ready,
            "catalog_exists": catalog_ready,
            "classifier_path": str(MODEL_FILE),
            "regressor_path": str(REGRESSOR_MODEL_FILE),
        }
    )


async def model_info(request: Request) -> JSONResponse:
    """Return trained model comparison, cross-validation, and evaluation metadata."""
    if not MODEL_METADATA_FILE.exists():
        return JSONResponse(
            {"error": "Model metadata not found. Run training pipeline first."},
            status_code=404,
        )

    with open(MODEL_METADATA_FILE, "r", encoding="utf-8") as f:
        return JSONResponse(json.load(f))


async def catalog_summary(request: Request) -> JSONResponse:
    """Return summary statistics of the cleaned LeetCode problem catalog."""
    if not CATALOG_SUMMARY_REPORT.exists():
        return JSONResponse(
            {"error": "Catalog summary report not found. Run training pipeline first."},
            status_code=404,
        )

    with open(CATALOG_SUMMARY_REPORT, "r", encoding="utf-8") as f:
        return JSONResponse(json.load(f))


async def predict_from_payload(request: Request) -> JSONResponse:
    """Predict placement readiness from submitted profile JSON."""
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse(
            {"error": "Invalid JSON request body."},
            status_code=400
        )

    if not isinstance(payload, dict):
        return JSONResponse(
            {"error": "JSON body must be an object."},
            status_code=400
        )

    try:
        predictor = _get_predictor()

        if payload.get("username") and "easy_solved" not in payload:
            result = predictor.predict_username(str(payload["username"]))
        else:
            result = predictor.predict_profile(payload)

        return JSONResponse(result)

    except FileNotFoundError as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)

    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=404)

    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


async def predict_from_username(request: Request) -> JSONResponse:
    """Fetch live public LeetCode profile and predict readiness."""
    username = (
        request.path_params.get("username")
        or request.query_params.get("username")
        or ""
    ).strip()

    if not username:
        return JSONResponse(
            {"error": "Username or LeetCode profile URL is required."},
            status_code=400
        )

    try:
        predictor = _get_predictor()
        result = predictor.predict_username(username)
        return JSONResponse(result)

    except FileNotFoundError as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)

    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=404)

    except Exception as exc:
        return JSONResponse(
            {"error": f"Failed to analyze profile: {exc}"},
            status_code=502
        )


# =========================================================
# BROWSER-BASED ASSESSMENT PAGE
# =========================================================

ASSESSMENT_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Adaptive Coding Assessment</title>
  <style>
    :root { color-scheme: dark; --bg:#0b1120; --card:#131c31; --sub:#0b1324; --border:#26334d; --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; --green:#22c55e; --amber:#f59e0b; --red:#ef4444; }
    * { box-sizing:border-box; font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; }
    body { margin:0; padding:22px; background:var(--bg); color:var(--text); }
    .wrap { max-width:1400px; margin:0 auto; }
    header { display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap; margin-bottom:18px; }
    h1 { margin:0; font-size:1.55rem; } .muted { color:var(--muted); }
    .pill { padding:7px 12px; border:1px solid var(--border); border-radius:999px; color:var(--accent); background:var(--card); font-size:.85rem; }
    .layout { display:grid; grid-template-columns:minmax(280px, .9fr) minmax(360px,1.1fr); gap:18px; align-items:start; }
    .card { background:var(--card); border:1px solid var(--border); border-radius:14px; padding:20px; min-width:0; }
    .editor { width:100%; min-height:440px; resize:vertical; background:#070d19; color:#dbeafe; border:1px solid var(--border); border-radius:10px; padding:15px; font:14px/1.6 Consolas,Monaco,monospace; tab-size:4; white-space:pre; }
    .toolbar { display:flex; gap:10px; flex-wrap:wrap; margin-top:12px; }
    button { border:0; border-radius:9px; padding:11px 16px; font-weight:700; cursor:pointer; }
    button:disabled { opacity:.5; cursor:not-allowed; }
    .submit { background:var(--green); color:#052e16; } .secondary { background:#26334d; color:var(--text); }
    .meta { display:flex; gap:8px; align-items:center; flex-wrap:wrap; margin:10px 0 16px; }
    .statement { line-height:1.65; white-space:pre-wrap; }
    .example-card { margin-top:14px; padding:13px; background:var(--sub); border:1px solid var(--border); border-radius:10px; }
    .example-card h3, .constraints-box h3 { margin:0 0 10px; font-size:.95rem; color:var(--accent); }
    .example-label { color:var(--muted); font-size:.72rem; font-weight:700; letter-spacing:.05em; margin:9px 0 5px; }
    .example-code { margin:0; padding:10px; background:#070d19; border:1px solid var(--border); border-radius:7px; color:#dbeafe; white-space:pre-wrap; overflow-wrap:anywhere; font:13px/1.5 Consolas,Monaco,monospace; }
    .example-explanation { color:var(--muted); font-size:.85rem; line-height:1.5; margin-top:9px; }
    .constraints-box { margin-top:14px; padding:13px; background:var(--sub); border:1px solid var(--border); border-radius:10px; }
    .constraints-box ul { margin:0; padding-left:19px; }
    .result { margin-top:14px; padding:13px; background:var(--sub); border:1px solid var(--border); border-radius:10px; white-space:pre-wrap; overflow-wrap:anywhere; }
    .timer { font-size:1.2rem; font-weight:800; color:var(--green); font-variant-numeric:tabular-nums; }
    .timer.warning { color:var(--red); }
    @media(max-width:850px) { .layout { grid-template-columns:1fr; } .editor { min-height:330px; } }
  </style>
</head>
<body>
<div class="wrap">
  <header>
    <div><h1>Adaptive Coding Assessment</h1><div class="muted">Python 3 · Hidden test cases · Adaptive difficulty</div></div>
    <div class="meta"><span class="pill" id="progress">Question — / —</span><span class="pill" id="difficulty">Difficulty —</span><span class="timer" id="timer">90:00</span></div>
  </header>
  <main class="layout">
    <section class="card">
      <div class="muted" id="question-id">QUESTION</div>
      <h2 id="question-title">Loading question...</h2>
      <div class="statement" id="statement">Please wait while your question loads.</div>
      <div class="result" id="question-hint">Implement the requested method inside the Solution class. Submit your Python solution to run the hidden tests.</div>
    </section>
    <section class="card">
      <div style="display:flex;justify-content:space-between;gap:10px;align-items:center;flex-wrap:wrap;">
        <strong>Code Editor</strong><span class="muted">Python 3</span>
      </div>
      <textarea id="code" class="editor" spellcheck="false" autocomplete="off"></textarea>
      <div class="toolbar">
        <button class="submit" id="submit-btn" onclick="submitSolution()">Run &amp; Submit</button>
        <button class="secondary" onclick="resetCode()">Reset Code</button>
      </div>
      <div class="result" id="output" aria-live="polite">Your test results will appear here.</div>
    </section>
  </main>
</div>
<script>
const TOKEN = "__TOKEN__";
let timerInterval = null;
let currentStarter = "";
const PROBLEMS = {
  "1": {
    statement: "Given an array of integers nums and an integer target, return the indices of the two numbers such that they add up to target. Assume exactly one valid answer exists. You may not use the same element twice.",
    starter: "class Solution:\\n    def twoSum(self, nums, target):\\n        # Write your solution here\\n        pass"
  },
  "20": {
    statement: "Given a string s containing only '(', ')', '{', '}', '[' and ']', determine whether the input string is valid. Brackets must close in the correct order.",
    starter: "class Solution:\\n    def isValid(self, s):\\n        # Write your solution here\\n        pass"
  },
  "704": {
    statement: "Given a sorted array of distinct integers nums and a target value, return the index if the target is found. If not, return -1. Your solution should use binary search.",
    starter: "class Solution:\\n    def search(self, nums, target):\\n        # Write your solution here\\n        pass"
  },
  "53": {
    statement: "Given an integer array nums, find the contiguous subarray with the largest sum and return that sum.",
    starter: "class Solution:\\n    def maxSubArray(self, nums):\\n        # Write your solution here\\n        pass"
  },
  "70": {
    statement: "You are climbing a staircase with n steps. Each time you can climb 1 or 2 steps. Return the number of distinct ways to reach the top.",
    starter: "class Solution:\\n    def climbStairs(self, n):\\n        # Write your solution here\\n        pass"
  }
};

function problemKey(q) { return String(q.question_id ?? q.id ?? ""); }

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;",
    '"': "&quot;", "'": "&#39;"
  })[char]);
}

function renderQuestion(q, number, total) {
  if (!q) { showFinalResult(); return; }

  const details = PROBLEMS[problemKey(q)] || {
    statement: "Solve the problem using the required method shown below. Implement the method inside the Solution class.",
    starter: `class Solution:\\n    def ${q.method_name || "solve"}(self):\\n        # Write your solution here\\n        pass`
  };

  currentStarter = details.starter.replaceAll("\\\\n", "\\n");

  document.getElementById("question-id").textContent = "QUESTION " + number;
  document.getElementById("question-title").textContent = q.title || "Coding Problem";
  document.getElementById("statement").textContent = q.description || details.statement;
  document.getElementById("difficulty").textContent = "Difficulty: " + (q.difficulty || "—");
  document.getElementById("progress").textContent = "Question " + number + " / " + total;

  const examples = Array.isArray(q.examples) ? q.examples : [];
  const examplesHtml = examples.length
    ? examples.map((example, index) => `
        <div class="example-card">
          <h3>Example ${index + 1}</h3>
          <div class="example-label">INPUT</div>
          <pre class="example-code">${escapeHtml(example.input)}</pre>
          <div class="example-label">OUTPUT</div>
          <pre class="example-code">${escapeHtml(example.output)}</pre>
          ${example.explanation ? `<div class="example-explanation"><strong>Explanation:</strong> ${escapeHtml(example.explanation)}</div>` : ""}
        </div>
      `).join("")
    : '<div class="example-card"><span class="muted">No sample examples are available for this question.</span></div>';

  const constraints = Array.isArray(q.constraints) ? q.constraints : [];
  const constraintsHtml = constraints.length
    ? `<div class="constraints-box"><h3>Constraints</h3><ul>${constraints.map(item => `<li>${escapeHtml(item)}</li>`).join("")}</ul></div>`
    : "";

  document.getElementById("question-hint").innerHTML =
    `<h3 style="margin:0 0 10px;color:var(--accent);font-size:.95rem;">Sample Test Cases</h3>` +
    examplesHtml + constraintsHtml;

  document.getElementById("code").value = currentStarter;
  document.getElementById("output").textContent = "Write your solution and click Run & Submit.";
  document.getElementById("submit-btn").disabled = false;
}

async function loadQuestion() {
  const response = await fetch("/assessment/" + TOKEN);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Unable to load question.");
  updateTimer(data.remaining_seconds);
  if (data.completed || !data.question) { await showFinalResult(); return; }
  renderQuestion(data.question, data.question_number, data.total_questions);
}

function updateTimer(seconds) {
  let remaining = Math.max(0, Number(seconds) || 0);
  const el = document.getElementById("timer");
  const draw = () => {
    const mins = Math.floor(remaining / 60);
    const secs = remaining % 60;
    el.textContent = String(mins).padStart(2,"0") + ":" + String(secs).padStart(2,"0");
    el.classList.toggle("warning", remaining <= 300);
    if (remaining <= 0) {
      clearInterval(timerInterval);
      document.getElementById("submit-btn").disabled = true;
      document.getElementById("output").textContent = "Assessment time has ended.";
    }
    remaining = Math.max(0, remaining - 1);
  };
  clearInterval(timerInterval);
  draw();
  timerInterval = setInterval(draw, 1000);
}

function resetCode() { document.getElementById("code").value = currentStarter; }



async function submitSolution() {
  const button = document.getElementById("submit-btn");
  const output = document.getElementById("output");
  const code = document.getElementById("code").value;

  button.disabled = true;
  output.textContent = "Running your code against hidden test cases...";

  try {
    const response = await fetch("/assessment/" + TOKEN + "/submit", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({code})
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || "Submission failed.");
    }

    const rawTestResults = data.test_results;

    const testCases = Array.isArray(rawTestResults)
      ? rawTestResults
      : Array.isArray(rawTestResults?.results)
        ? rawTestResults.results
        : [];

    const testLines = testCases.map((t, i) => {
      const status = t.status || (t.passed ? "Passed" : "Failed");

      return "Test " + (t.test_case || i + 1) + ": " + status +
        (t.error ? " — " + t.error : "");
    });


    const newline = String.fromCharCode(10);

    output.textContent =
      (data.passed ? "All available hidden tests passed." : "Some hidden tests failed.") +
      newline + "Score: " + (data.current_score ?? "—") +
      newline + "Questions attempted: " + (data.questions_attempted ?? "—") +
      (testLines.length ? newline + newline + testLines.join(newline) : "");



    if (data.completed) {
      await showFinalResult();
    } else if (data.passed && data.next_question) {
      renderQuestion(
        data.next_question,
        Math.min((data.questions_attempted || 0) + 1, 5),
        5
      );

      output.textContent = "Correct! Your next adaptive question is ready.";
    }

  } catch (error) {
    output.textContent = error.message || "Submission error.";
  } finally {
    button.disabled = false;
  }
}


async function showFinalResult() {
  clearInterval(timerInterval);
  const response = await fetch("/assessment/" + TOKEN + "/result");
  const result = await response.json();
  document.querySelector(".layout").innerHTML = `
    <section class="card" style="grid-column:1/-1;">
      <h2>Assessment Completed</h2>
      <div class="result">Final assessment report\\n\\n${JSON.stringify(result, null, 2)}</div>
      <p class="muted">You can close this tab and return to the LeetCode profile dashboard.</p>
    </section>`;
}
loadQuestion().catch(error => {
  document.getElementById("output").textContent = error.message;
  document.getElementById("submit-btn").disabled = true;
});
</script>
</body>
</html>
"""


async def assessment_editor_page(request: Request) -> HTMLResponse:
    token = request.path_params["token"]
    if token not in ASSESSMENT_SESSIONS:
        return HTMLResponse("Assessment session not found or expired.", status_code=404)
    return HTMLResponse(ASSESSMENT_HTML.replace("__TOKEN__", token))


async def start_assessment_from_dashboard(request: Request) -> JSONResponse:
    """Local dashboard launcher. For production, call the protected server endpoint."""
    try:
        payload = await request.json()
        if not isinstance(payload, dict):
            return JSONResponse({"error": "Request body must be a JSON object."}, status_code=400)

        student_id = str(payload.get("student_id", "")).strip()
        profile = payload.get("profile", {})
        if not student_id:
            return JSONResponse({"error": "student_id is required."}, status_code=400)
        if not isinstance(profile, dict):
            return JSONResponse({"error": "profile must be an object."}, status_code=400)

        session = create_assessment(student_id=student_id, profile=profile)
        token = secrets.token_urlsafe(32)
        ASSESSMENT_SESSIONS[token] = session
        return JSONResponse({
            "status": "success",
            "assessment_token": token,
            "assessment_url": f"/assessment/{token}/editor",
            "starting_difficulty": session["starting_difficulty"],
            "total_questions": session["total_questions"],
            "duration_seconds": session["duration_seconds"],
            "question": get_current_question(session),
        })
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=500)


# =========================================================
# ASSESSMENT ENDPOINTS
# =========================================================

async def start_assessment(request: Request) -> JSONResponse:
    """Create a new adaptive coding assessment session."""

    if not verify_assessment_key(request):
        return JSONResponse(
            {"error": "Unauthorized"},
            status_code=401
        )

    try:
        payload = await request.json()

        if not isinstance(payload, dict):
            return JSONResponse(
                {"error": "Request body must be a JSON object"},
                status_code=400
            )

        student_id = payload.get("student_id")
        profile = payload.get("profile", {})

        if student_id is None or str(student_id).strip() == "":
            return JSONResponse(
                {"error": "student_id is required"},
                status_code=400
            )

        if not isinstance(profile, dict):
            return JSONResponse(
                {"error": "profile must be a JSON object"},
                status_code=400
            )

        session = create_assessment(
            student_id=student_id,
            profile=profile
        )

        token = secrets.token_urlsafe(32)

        ASSESSMENT_SESSIONS[token] = session

        return JSONResponse({
            "status": "success",
            "assessment_token": token,
            "assessment_url": f"/assessment/{token}",
            "starting_difficulty": session["starting_difficulty"],
            "total_questions": session["total_questions"],
            "duration_seconds": session["duration_seconds"],
            "question": get_current_question(session)
        })

    except Exception as exc:
        return JSONResponse(
            {"error": str(exc)},
            status_code=500
        )


async def get_assessment_question(request: Request) -> JSONResponse:
    """Return the current question for a valid assessment token."""

    token = request.path_params["token"]
    session = ASSESSMENT_SESSIONS.get(token)

    if session is None:
        return JSONResponse(
            {"error": "Invalid or expired assessment token"},
            status_code=404
        )

    question = get_current_question(session)

    remaining_seconds = max(
        0,
        int(session["expires_at"] - time.time())
    )

    return JSONResponse({
        "question": question,
        "question_number": min(
            session["current_index"] + 1,
            session["total_questions"]
        ),
        "total_questions": session["total_questions"],
        "remaining_seconds": remaining_seconds,
        "completed": session["completed"]
    })


async def submit_assessment_code(request: Request) -> JSONResponse:
    """Execute and evaluate submitted Python code."""

    token = request.path_params["token"]
    session = ASSESSMENT_SESSIONS.get(token)

    if session is None:
        return JSONResponse(
            {"error": "Invalid or expired assessment token"},
            status_code=404
        )

    try:
        payload = await request.json()

        if not isinstance(payload, dict):
            return JSONResponse(
                {"error": "Request body must be a JSON object"},
                status_code=400
            )

        code = payload.get("code", "")

        if not isinstance(code, str) or not code.strip():
            return JSONResponse(
                {"error": "Code cannot be empty"},
                status_code=400
            )

        result = submit_code(
            session=session,
            code=code
        )

        return JSONResponse(result)

    except TimeoutError:
        return JSONResponse(
            {"error": "Code execution timed out"},
            status_code=408
        )

    except ValueError as exc:
        return JSONResponse(
            {"error": str(exc)},
            status_code=400
        )

    except Exception as exc:
        return JSONResponse(
            {"error": str(exc)},
            status_code=500
        )


async def assessment_result(request: Request) -> JSONResponse:
    """Return the final assessment result."""

    token = request.path_params["token"]
    session = ASSESSMENT_SESSIONS.get(token)

    if session is None:
        return JSONResponse(
            {"error": "Invalid or expired assessment token"},
            status_code=404
        )

    try:
        result = get_assessment_result(session)
        return JSONResponse(result)

    except Exception as exc:
        return JSONResponse(
            {"error": str(exc)},
            status_code=500
        )


# =========================================================
# ROUTES
# =========================================================

app = Starlette(
    debug=False,
    routes=[
        Route("/", root, methods=["GET"]),
        Route("/api", api_overview, methods=["GET"]),
        Route("/health", health, methods=["GET"]),
        Route("/model/info", model_info, methods=["GET"]),
        Route("/catalog/summary", catalog_summary, methods=["GET"]),

        Route("/predict", predict_from_username, methods=["GET"]),
        Route("/predict", predict_from_payload, methods=["POST"]),
        Route("/predict/{username:str}", predict_from_username, methods=["GET"]),

        Route("/assessment/start", start_assessment, methods=["POST"]),
        Route("/assessment/start-browser", start_assessment_from_dashboard, methods=["POST"]),
        Route("/assessment/{token:str}/editor", assessment_editor_page, methods=["GET"]),
        Route("/assessment/{token:str}/submit", submit_assessment_code, methods=["POST"]),
        Route("/assessment/{token:str}/result", assessment_result, methods=["GET"]),
        Route("/assessment/{token:str}", get_assessment_question, methods=["GET"]),
    ],
)
