/* ═══ RecruitAI — Application Logic ═══ */
const API = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
  ? 'http://localhost:8503/api'
  : window.location.origin + '/api';
pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/build/pdf.worker.min.js';

let files = [], results = [], currentRole = 'recruiter', authToken = null;

// ── Auth ──
function showLogin() { document.getElementById('loginView').style.display = 'block'; document.getElementById('signupView').style.display = 'none'; }
function showSignup() { document.getElementById('loginView').style.display = 'none'; document.getElementById('signupView').style.display = 'block'; }
function setRole(r, el) {
  currentRole = r;
  document.querySelectorAll('.role-tab').forEach(t => t.classList.remove('on'));
  el.classList.add('on');
  document.getElementById('recruiterFields').style.display = r === 'recruiter' ? 'block' : 'none';
}
function checkPw(v) {
  const m = document.getElementById('pwMeter'), l = document.getElementById('pwLabel');
  const s = v.length >= 8 && /[A-Z]/.test(v) && /[0-9]/.test(v) ? 'strong' : v.length >= 6 ? 'med' : 'weak';
  m.className = 'pw-meter pw-' + s;
  l.textContent = s === 'strong' ? 'Strong password' : s === 'med' ? 'Could be stronger' : v.length > 0 ? 'Too weak' : '';
}
function onEmailInput(el) {
  if (currentRole !== 'recruiter') return;
  const d = el.value.split('@')[1];
  if (d && !['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com'].includes(d)) {
    const c = document.getElementById('sCompany');
    if (!c.value) c.value = d.split('.')[0].charAt(0).toUpperCase() + d.split('.')[0].slice(1);
  }
}
function showErr(id, msg) { const e = document.getElementById(id); e.textContent = msg; e.style.display = 'block'; setTimeout(() => e.style.display = 'none', 5000); }

async function doLogin() {
  const email = document.getElementById('lEmail').value.trim(), pass = document.getElementById('lPass').value;
  if (!email || !pass) { showErr('lErr', 'Please fill in all fields'); return; }
  try {
    const r = await fetch(API + '/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password: pass }) });
    const d = await r.json();
    if (!r.ok) { showErr('lErr', d.detail || 'Invalid credentials'); return; }
    onAuth(d);
  } catch (e) {
    // Fallback to localStorage
    const users = JSON.parse(localStorage.getItem('rai_users') || '{}');
    if (!users[email] || users[email].pass !== btoa(pass)) { showErr('lErr', 'Invalid email or password'); return; }
    onAuth({ user: { id: email, name: users[email].name, email, role: users[email].role || 'recruiter' }, access_token: 'local' });
  }
}

async function doSignup() {
  const name = document.getElementById('sName').value.trim(), email = document.getElementById('sEmail').value.trim(), pass = document.getElementById('sPass').value;
  const company = document.getElementById('sCompany').value.trim();
  if (!name || !email || !pass) { showErr('sErr', 'Please fill in all fields'); return; }
  if (pass.length < 6) { showErr('sErr', 'Password must be at least 6 characters'); return; }
  try {
    const r = await fetch(API + '/auth/signup', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name, email, password: pass, role: currentRole, company_name: company || undefined }) });
    const d = await r.json();
    if (!r.ok) { showErr('sErr', d.detail || 'Signup failed'); return; }
    onAuth(d);
  } catch (e) {
    // Fallback to localStorage
    const users = JSON.parse(localStorage.getItem('rai_users') || '{}');
    if (users[email]) { showErr('sErr', 'Account already exists'); return; }
    users[email] = { name, pass: btoa(pass), role: currentRole, company };
    localStorage.setItem('rai_users', JSON.stringify(users));
    onAuth({ user: { id: email, name, email, role: currentRole }, access_token: 'local' });
  }
}

function googleAuth() { toast('Google OAuth requires API configuration. Use email login.', 'er'); }

function onAuth(data) {
  authToken = data.access_token;
  const u = data.user;
  localStorage.setItem('rai_session', JSON.stringify({ ...u, token: authToken }));
  enterApp(u.name, u.email, u.role);
}

function enterApp(name, email, role) {
  document.getElementById('authScreen').classList.add('hide');
  document.getElementById('app').classList.add('show');
  const av = name.charAt(0).toUpperCase();
  document.getElementById('sbAv').textContent = av;
  document.getElementById('sbName').textContent = name;
  document.getElementById('sbEmail').textContent = email;
  const rb = document.getElementById('sbRole');
  rb.textContent = role;
  rb.className = 'sb-role-badge ' + role;
  document.getElementById('acAv').textContent = av;
  document.getElementById('acName').textContent = name;
  document.getElementById('acEmail').textContent = email;
  buildSidebar(role);
  updateStats();
  if (role === 'candidate') initCandidateDash();
}

function buildSidebar(role) {
  const nav = document.getElementById('sidebarNav');
  if (role === 'recruiter') {
    nav.innerHTML = `
      <div class="sb-section">Workspace</div>
      <div class="sb-item on" onclick="showPanel('screening',this)">New Screening<div class="sb-item-dot"></div></div>
      <div class="sb-item" onclick="showPanel('history',this)">History<div class="sb-item-dot"></div></div>
      <div class="sb-section" style="margin-top:4px">Account</div>
      <div class="sb-item" onclick="showPanel('profile',this)">Profile<div class="sb-item-dot"></div></div>`;
  } else {
    nav.innerHTML = `
      <div class="sb-section">Dashboard</div>
      <div class="sb-item on" onclick="showPanel('cand-dash',this)">My Dashboard<div class="sb-item-dot"></div></div>
      <div class="sb-section" style="margin-top:4px">Account</div>
      <div class="sb-item" onclick="showPanel('profile',this)">Profile<div class="sb-item-dot"></div></div>`;
  }
}

function initCandidateDash() {
  const ring = document.getElementById('profileRing');
  const pct = 35; // placeholder
  const r = 52, c = 2 * Math.PI * r;
  ring.innerHTML = `<svg viewBox="0 0 120 120" width="120" height="120"><circle cx="60" cy="60" r="${r}" fill="none" stroke="var(--bg3)" stroke-width="8"/><circle cx="60" cy="60" r="${r}" fill="none" stroke="var(--pr)" stroke-width="8" stroke-linecap="round" stroke-dasharray="${c * pct / 100} ${c}" transform="rotate(-90 60 60)"/></svg><div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:1.4rem;font-weight:700">${pct}%</div>`;
  document.getElementById('profilePct').textContent = pct + '% Complete';
  document.getElementById('candSuggestions').innerHTML = `
    <div class="suggestion-card">Upload a resume to get matched with relevant opportunities</div>
    <div class="suggestion-card">Add your top skills to improve match accuracy</div>
    <div class="suggestion-card">Include project links to stand out to recruiters</div>`;
}

function doLogout() {
  localStorage.removeItem('rai_session');
  results = [];
  document.getElementById('app').classList.remove('show');
  document.getElementById('authScreen').classList.remove('hide');
  document.getElementById('resultsArea').style.display = 'none';
}

function showPanel(name, el) {
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('on'));
  document.querySelectorAll('.sb-item').forEach(n => n.classList.remove('on'));
  document.getElementById('p-' + name).classList.add('on');
  if (el) el.classList.add('on');
  const titles = { screening: ['New Screening', 'Upload resumes and run AI analysis'], history: ['Screening History', 'Past results'], profile: ['Account', 'Manage your profile'], 'cand-dash': ['My Dashboard', 'Your job readiness overview'] };
  const t = titles[name] || ['Dashboard', ''];
  document.getElementById('tbTitle').textContent = t[0];
  document.getElementById('tbSub').textContent = t[1];
  if (name === 'history') renderHistory();
  if (name === 'profile') updateStats();
}

function updateStats() {
  const h = JSON.parse(localStorage.getItem('rai_history') || '[]');
  document.getElementById('acTotal').textContent = h.length;
  document.getElementById('acCands').textContent = h.reduce((s, x) => s + (x.count || 0), 0);
}

// ── Auto-login ──
(function () {
  const s = localStorage.getItem('rai_session');
  if (s) { const u = JSON.parse(s); authToken = u.token; enterApp(u.name, u.email, u.role || 'recruiter'); }
})();

// ── Skills DB ──
const SK = ["python","java","javascript","typescript","r","scala","go","rust","c++","c#","swift","kotlin","ruby","php","matlab","machine learning","deep learning","nlp","natural language processing","computer vision","tensorflow","pytorch","keras","scikit-learn","xgboost","lightgbm","hugging face","transformers","bert","gpt","spacy","nltk","fastai","jax","sql","mysql","postgresql","mongodb","redis","elasticsearch","bigquery","snowflake","databricks","spark","hadoop","kafka","airflow","dbt","pandas","numpy","matplotlib","plotly","aws","azure","gcp","google cloud","docker","kubernetes","terraform","ci/cd","github actions","jenkins","linux","fastapi","flask","django","react","vue","angular","node.js","graphql","rest api","microservices","git","jira","tableau","power bi","excel","jupyter","agile","scrum","data analysis","statistical analysis","mlops","data science","business intelligence"];

// ── File handling ──
const dz = document.getElementById('dropZone'), fi = document.getElementById('fileInput');
dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('drag'); });
dz.addEventListener('dragleave', () => dz.classList.remove('drag'));
dz.addEventListener('drop', e => { e.preventDefault(); dz.classList.remove('drag'); setFiles(e.dataTransfer.files); });
fi.addEventListener('change', e => setFiles(e.target.files));
function setFiles(f) {
  files = [...f]; const t = document.getElementById('fileTags');
  let p = 0, z = 0, c = 0;
  files.forEach(x => { const e = x.name.split('.').pop().toLowerCase(); if (e === 'pdf') p++; else if (e === 'zip') z++; else if (e === 'csv') c++; });
  t.innerHTML = (p ? `<span class="file-tag">${p} PDF${p > 1 ? 's' : ''}</span>` : '') + (z ? `<span class="file-tag">${z} ZIP</span>` : '') + (c ? `<span class="file-tag">${c} CSV</span>` : '');
}

// ── Core algorithms ──
function exSk(t) { const l = t.toLowerCase(); return SK.filter(s => l.includes(s)); }
function exExp(t) {
  const l = t.toLowerCase(), ps = [/(\d+)\s*\+?\s*(?:year|yr)s?\s*of\s*(?:professional\s+)?experience/g, /experience\s*(?:of\s*)?(\d+)\s*\+?\s*(?:year|yr)s?/g, /(\d+)\s*\+?\s*(?:year|yr)s?\s*(?:in|of)/g], yr = [];
  ps.forEach(p => { let m; while ((m = p.exec(l)) !== null) { const v = +m[1]; if (v > 0 && v < 50) yr.push(v); } }); return yr.length ? Math.max(...yr) : 0;
}
function tok(t) { return t.toLowerCase().replace(/[^a-z0-9\s]/g, ' ').split(/\s+/).filter(w => w.length > 2); }
function tfidf(q, docs) {
  const all = [q, ...docs], tv = all.map(d => tok(d)), vocab = [...new Set(tv.flat())], N = all.length;
  const idf = {}; vocab.forEach(w => { const df = tv.filter(t => t.includes(w)).length; idf[w] = Math.log(N / (1 + df)) + 1; });
  function v(tk) { const f = {}; tk.forEach(w => { f[w] = (f[w] || 0) + 1; }); const m = Math.max(...Object.values(f), 1); return vocab.map(w => ((f[w] || 0) / m) * idf[w]); }
  function cos(a, b) { let d = 0, na = 0, nb = 0; a.forEach((x, i) => { d += x * b[i]; na += x * x; nb += b[i] * b[i]; }); return d / (Math.sqrt(na) * Math.sqrt(nb) || 1); }
  const qv = v(tv[0]); return docs.map((_, i) => Math.max(0, cos(qv, v(tv[i + 1]))));
}
function strength(t, e, s) { return Math.min(t.length / 4000, 1) * .2 + Math.min(e / 15, 1) * .4 + Math.min(s / 20, 1) * .4; }
function readiness(h, s, e) { const a = (h + s + e) / 3; return a >= .6 && s >= .5 ? 'Ready' : a >= .35 || s >= .35 ? 'Potential' : 'Needs Work'; }

async function extractPDF(f) {
  const ar = await f.arrayBuffer(), pdf = await pdfjsLib.getDocument({ data: ar }).promise;
  let t = ''; for (let i = 1; i <= pdf.numPages; i++) { const pg = await pdf.getPage(i); const c = await pg.getTextContent(); t += c.items.map(x => x.str).join(' ') + '\n'; } return t;
}

async function runScreening() {
  const jd = document.getElementById('jobDesc').value.trim();
  if (!jd) { toast('Please enter a job description', 'er'); return; }
  if (!files.length) { toast('Please upload at least one resume', 'er'); return; }
  const btn = document.getElementById('runBtn'); btn.disabled = true;
  progress(5, 'Extracting resumes...');
  const recs = [];
  for (const f of files) {
    const ext = f.name.split('.').pop().toLowerCase();
    if (ext === 'pdf') { try { const t = await extractPDF(f); if (t.trim()) recs.push({ name: f.name, text: t, src: 'PDF' }); } catch (e) { toast('Failed: ' + f.name, 'er'); } }
    else if (ext === 'zip') {
      try {
        const ab = await f.arrayBuffer(), zip = await JSZip.loadAsync(ab);
        for (const [p, en] of Object.entries(zip.files)) {
          if (!en.dir && p.toLowerCase().endsWith('.pdf')) {
            const d = await en.async('arraybuffer'), pdf = await pdfjsLib.getDocument({ data: d }).promise;
            let t = ''; for (let i = 1; i <= pdf.numPages; i++) { const pg = await pdf.getPage(i); const c = await pg.getTextContent(); t += c.items.map(x => x.str).join(' ') + '\n'; }
            if (t.trim()) recs.push({ name: p.split('/').pop(), text: t, src: 'ZIP' });
          }
        }
      } catch (e) { toast('ZIP error: ' + f.name, 'er'); }
    } else if (ext === 'csv') {
      const txt = await f.text(), p = Papa.parse(txt, { header: true, skipEmptyLines: true });
      p.data.forEach(row => {
        const k = Object.keys(row).reduce((a, x) => { a[x.toLowerCase().trim()] = row[x]; return a; }, {});
        recs.push({ name: k['name'] || k['candidate'] || ('Candidate_' + (recs.length + 1)), text: [k['name'] || '', k['summary'] || '', k['experience'] || '', k['skills'] || '', k['tools'] || '', k['education'] || ''].join('\n'), src: 'CSV' });
      });
    }
  }
  if (!recs.length) { toast('No resumes extracted', 'er'); btn.disabled = false; hideProgress(); return; }
  progress(35, recs.length + ' resume(s) found. Scoring...');
  const texts = recs.map(r => r.text), ts = tfidf(jd, texts), js = exSk(jd), tjl = js.length || 1;
  progress(70, 'Ranking candidates...');
  results = recs.map((r, i) => {
    const sk = exSk(r.text), exp = exExp(r.text), matched = js.filter(s => sk.includes(s)), missing = js.filter(s => !sk.includes(s));
    const sr = matched.length / tjl, ec = Math.min(exp / 10, 1), tsc = ts[i], hy = Math.min(.7 * tsc + .2 * sr + .1 * ec, 1), str = strength(r.text, exp, sk.length);
    return { name: r.name, src: r.src, match: +(hy * 100).toFixed(1), ats: +hy.toFixed(3), tfidf: +tsc.toFixed(3), skillMatch: +(sr * 100).toFixed(1), exp, strength: +(str * 100).toFixed(1), readiness: readiness(hy, sr, ec), conf: +(Math.min(.5 + hy * .5, 1)).toFixed(2), skills: sk, matched, missing, text: r.text };
  }).sort((a, b) => b.ats - a.ats);
  saveHistory(jd, results); saveToAPI(jd, results);
  progress(100, 'Complete');
  setTimeout(() => { hideProgress(); document.getElementById('resultsArea').style.display = 'block'; renderResults(); document.getElementById('resultsArea').scrollIntoView({ behavior: 'smooth', block: 'start' }); toast(results.length + ' candidates ranked', 'ok'); btn.disabled = false; }, 400);
}

// ── Render Results ──
const PL = { paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)', font: { color: '#4b5563', family: 'Inter' }, margin: { t: 36, b: 28, l: 28, r: 8 } };
const PC = { displayModeBar: false, responsive: true };

function renderResults() {
  const top = results[0];
  const rc = top.readiness === 'Ready' ? 'gn' : top.readiness === 'Potential' ? 'am' : 'rd';
  const r = 30, c = 2 * Math.PI * r, dash = c * top.match / 100;
  document.getElementById('topResult').innerHTML = `
  <div class="top-result">
    <div class="score-ring"><svg viewBox="0 0 72 72" width="72" height="72"><circle class="score-ring-bg" cx="36" cy="36" r="${r}"/><circle class="score-ring-fill" cx="36" cy="36" r="${r}" stroke-dasharray="${dash} ${c}" stroke-dashoffset="0"/></svg><div class="score-ring-label"><div class="score-pct">${top.match}%</div><div class="score-sub">match</div></div></div>
    <div style="flex:1"><h3>${top.name.replace('.pdf', '').replace(/_/g, ' ')}</h3><p class="muted" style="margin-top:2px">Top candidate &middot; ${top.src} &middot; ${top.exp} years</p><div style="display:flex;gap:6px;margin-top:8px;flex-wrap:wrap"><span class="badge badge-pr">TF-IDF ${(top.tfidf * 100).toFixed(1)}%</span><span class="badge badge-pr">Skills ${top.skillMatch}%</span><span class="badge badge-${rc}">${top.readiness}</span></div></div>
  </div>`;
  const avg = (results.reduce((s, r) => s + r.match, 0) / results.length).toFixed(1), above = results.filter(r => r.match >= 60).length, avgE = (results.reduce((s, r) => s + r.exp, 0) / results.length).toFixed(1);
  document.getElementById('metricsRow').innerHTML = `<div class="metric-card"><div class="metric-val">${results.length}</div><div class="metric-label">Resumes</div></div><div class="metric-card"><div class="metric-val">${avg}%</div><div class="metric-label">Avg Match</div></div><div class="metric-card"><div class="metric-val">${above}</div><div class="metric-label">Above 60%</div></div><div class="metric-card"><div class="metric-val">${avgE}y</div><div class="metric-label">Avg Experience</div></div>`;
  Plotly.newPlot('cDist', [{ x: results.map(r => r.match), type: 'histogram', nbinsx: 10, marker: { color: '#4f46e5', opacity: .8 } }], { ...PL, title: { text: 'Score Distribution', font: { size: 13 } }, xaxis: { gridcolor: '#f3f4f6' }, yaxis: { gridcolor: '#f3f4f6' } }, PC);
  const sc = {}; results.forEach(r => { sc[r.src] = (sc[r.src] || 0) + 1; });
  Plotly.newPlot('cPie', [{ values: Object.values(sc), labels: Object.keys(sc), type: 'pie', hole: .4, marker: { colors: ['#4f46e5', '#059669', '#d97706'] } }], { ...PL, title: { text: 'By Source', font: { size: 13 } } }, PC);
  const t10 = results.slice(0, 10);
  Plotly.newPlot('cBar', [{ x: t10.map(r => r.name.replace('.pdf', '').slice(0, 18)), y: t10.map(r => r.match), type: 'bar', text: t10.map(r => r.match + '%'), textposition: 'outside', marker: { color: '#4f46e5', opacity: .8 } }], { ...PL, title: { text: 'Top 10 Candidates', font: { size: 13 } }, margin: { t: 40, b: 60, l: 10, r: 10 }, xaxis: { gridcolor: '#f3f4f6' }, yaxis: { gridcolor: '#f3f4f6' } }, PC);
  const sf = {}, mf = {};
  results.forEach(r => { r.matched.forEach(s => { sf[s] = (sf[s] || 0) + 1; }); r.missing.forEach(s => { mf[s] = (mf[s] || 0) + 1; }); });
  const ts2 = Object.entries(sf).sort((a, b) => b[1] - a[1]).slice(0, 10), tm = Object.entries(mf).sort((a, b) => b[1] - a[1]).slice(0, 10);
  const lh = { ...PL, margin: { t: 36, b: 8, l: 90, r: 8 } };
  if (ts2.length) Plotly.newPlot('cSkills', [{ x: ts2.map(x => x[1]), y: ts2.map(x => x[0]), type: 'bar', orientation: 'h', marker: { color: '#4f46e5', opacity: .8 } }], { ...lh, title: { text: 'Top Skills Found', font: { size: 13 } }, yaxis: { autorange: 'reversed', gridcolor: '#f3f4f6' }, xaxis: { gridcolor: '#f3f4f6' } }, PC);
  if (tm.length) Plotly.newPlot('cMissing', [{ x: tm.map(x => x[1]), y: tm.map(x => x[0]), type: 'bar', orientation: 'h', marker: { color: '#dc2626', opacity: .8 } }], { ...lh, title: { text: 'Common Skill Gaps', font: { size: 13 } }, yaxis: { autorange: 'reversed', gridcolor: '#f3f4f6' }, xaxis: { gridcolor: '#f3f4f6' } }, PC);
  filterC(); renderTable();
}

function filterC() {
  const min = +document.getElementById('minS').value, sort = document.getElementById('sortBy').value;
  document.getElementById('sv').textContent = min + '%';
  let data = results.filter(r => r.match >= min);
  if (sort === 'skill') data.sort((a, b) => b.skillMatch - a.skillMatch);
  else if (sort === 'exp') data.sort((a, b) => b.exp - a.exp);
  else data.sort((a, b) => b.match - a.match);
  const el = document.getElementById('candList');
  if (!data.length) { el.innerHTML = '<div class="empty-state"><div class="empty-state-title">No candidates match this filter</div></div>'; return; }
  const cm = { 'Ready': 'gn', 'Potential': 'am', 'Needs Work': 'rd' };
  el.innerHTML = data.map((r, i) => `
  <div class="cand-card">
    <div class="cc-head"><div class="cc-rank">${i + 1}</div><div><div class="cc-name">${r.name.replace('.pdf', '').replace(/_/g, ' ')}</div><div class="cc-src">${r.src}</div></div><span class="badge badge-${cm[r.readiness] || 'pr'}" style="margin-left:auto">${r.readiness}</span></div>
    <div class="cc-bars">
      <div class="bar-row"><span style="min-width:64px">Match</span><div class="bar-track"><div class="bar-fill" style="width:${r.match}%"></div></div><span>${r.match}%</span></div>
      <div class="bar-row"><span style="min-width:64px">Skills</span><div class="bar-track"><div class="bar-fill" style="width:${r.skillMatch}%"></div></div><span>${r.skillMatch}%</span></div>
      <div class="bar-row"><span style="min-width:64px">Strength</span><div class="bar-track"><div class="bar-fill" style="width:${r.strength}%"></div></div><span>${r.strength}%</span></div>
      <div class="bar-row"><span style="min-width:64px">Confidence</span><div class="bar-track"><div class="bar-fill" style="width:${r.conf * 100}%"></div></div><span>${(r.conf * 100).toFixed(0)}%</span></div>
    </div>
    ${r.matched.length ? `<div class="skill-row">${r.matched.map(s => `<span class="skill-tag">${s}</span>`).join('')}</div>` : ''}
    ${r.missing.length ? `<div class="skill-row">${r.missing.slice(0, 7).map(s => `<span class="miss-tag">${s}</span>`).join('')}</div>` : ''}
  </div>`).join('');
}

function renderTable() {
  document.getElementById('rTable').innerHTML = `<thead><tr>${['Name', 'Source', 'Match', 'TF-IDF', 'Skills', 'Exp', 'Strength', 'Status'].map(h => `<th>${h}</th>`).join('')}</tr></thead><tbody>${results.map(r => `<tr><td>${r.name.replace('.pdf', '')}</td><td>${r.src}</td><td>${r.match}%</td><td>${(r.tfidf * 100).toFixed(1)}%</td><td>${r.skillMatch}%</td><td>${r.exp}y</td><td>${r.strength}%</td><td>${r.readiness}</td></tr>`).join('')}</tbody>`;
}

function doSearch() {
  const q = document.getElementById('srchInput').value.trim(), out = document.getElementById('srchResults');
  if (!q || !results.length) { out.innerHTML = ''; return; }
  const sims = tfidf(q, results.map(r => r.text)), ranked = [...results].map((r, i) => ({ ...r, sim: sims[i] })).sort((a, b) => b.sim - a.sim).slice(0, 5);
  out.innerHTML = ranked.map((r, i) => `<div class="cand-card"><div class="cc-head"><div class="cc-rank">${i + 1}</div><div><div class="cc-name">${r.name.replace('.pdf', '').replace(/_/g, ' ')}</div><div class="cc-src">Relevance ${(r.sim * 100).toFixed(1)}% &middot; Match ${r.match}%</div></div></div><p class="muted" style="font-size:.78rem;line-height:1.6;margin-top:6px">${r.text.slice(0, 200).replace(/\n/g, ' ')}...</p></div>`).join('');
}

function exportCSV() {
  const rows = [['Name', 'Source', 'Match%', 'TF-IDF%', 'Skills%', 'Exp', 'Strength%', 'Status'], ...results.map(r => [r.name, r.src, r.match, (r.tfidf * 100).toFixed(1), r.skillMatch, r.exp, r.strength, r.readiness])];
  const a = document.createElement('a'); a.href = 'data:text/csv;charset=utf-8,' + encodeURIComponent(rows.map(r => r.join(',')).join('\n')); a.download = 'recruitai_results.csv'; a.click();
}

// ── History ──
function saveHistory(jd, r) {
  const h = JSON.parse(localStorage.getItem('rai_history') || '[]');
  h.unshift({ jd: jd.slice(0, 120), count: r.length, top: r[0]?.match || 0, date: new Date().toLocaleDateString(), readiness: r[0]?.readiness || '' });
  localStorage.setItem('rai_history', JSON.stringify(h.slice(0, 20)));
}
async function saveToAPI(jd, r) {
  if (!authToken || authToken === 'local') return;
  try { await fetch(API + '/recruiter/screening', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + authToken }, body: JSON.stringify({ job_description: jd, candidate_count: r.length, top_score: r[0]?.match || 0, top_candidate: r[0]?.name || '' }) }); } catch (e) { /* silent */ }
}
function renderHistory() {
  const h = JSON.parse(localStorage.getItem('rai_history') || '[]'), el = document.getElementById('histList');
  if (!h.length) { el.innerHTML = '<div class="empty-state"><div class="empty-state-title">No screenings yet</div><p>Run your first screening to see results here</p></div>'; return; }
  const cm = { 'Ready': 'gn', 'Potential': 'am', 'Needs Work': 'rd' };
  el.innerHTML = h.map(x => `<div class="hist-card"><div class="hist-score">${x.top}%</div><div style="flex:1"><div class="hist-title">${x.jd}...</div><div class="hist-meta">${x.count} candidates &middot; ${x.date}</div></div><span class="badge badge-${cm[x.readiness] || 'pr'}">${x.readiness || '-'}</span></div>`).join('');
}
function clearHistory() { localStorage.removeItem('rai_history'); renderHistory(); updateStats(); toast('History cleared', 'ok'); }

// ── Utils ──
function progress(p, l) { document.getElementById('progWrap').style.display = 'block'; document.getElementById('progLbl').textContent = l; document.getElementById('progPct').textContent = p + '%'; document.getElementById('progFill').style.width = p + '%'; }
function hideProgress() { document.getElementById('progWrap').style.display = 'none'; }
function toast(m, t = 'ok') { const el = document.getElementById('toast'); el.textContent = m; el.className = 'toast ' + t + ' show'; setTimeout(() => el.classList.remove('show'), 3500); }
