/* ResumeAI: core (settings, API client, router, sign-in state, helpers) */

// ── Site details ──────────────────────────────────────────
// These appear on the Contact, Privacy and Terms pages. Leave a value
// empty and the pages leave that line out instead of showing a placeholder.
const SITE = {
  name:    'ResumeAI',
  owner:   '',          // Your full legal name or company name
  email:   '',          // Public contact address, e.g. on your custom domain
  domain:  'ritiksharma.live',
  apiBase: 'https://api.ritiksharma.live',  // Django backend in production
  updated: '4 December 2026',
  law:     'India'
};

// Local development talks to the Django server on port 8000.
const IS_LOCAL = location.protocol === 'file:' || ['localhost', '127.0.0.1'].includes(location.hostname);
const API_BASE = (IS_LOCAL ? 'http://localhost:8000' : SITE.apiBase).replace(/\/$/, '');

// ── API client ────────────────────────────────────────────
const API = {
  token() {
    try { return localStorage.getItem('ru_token'); } catch { return null; }
  },

  setToken(t) {
    try { t ? localStorage.setItem('ru_token', t) : localStorage.removeItem('ru_token'); } catch {}
  },

  async request(method, path, body) {
    const headers = {};
    const token = this.token();
    if (token) headers['Authorization'] = `Token ${token}`;
    const opts = { method, headers };
    if (body instanceof FormData) {
      opts.body = body;
    } else if (body !== undefined) {
      headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }

    let res;
    try {
      res = await fetch(API_BASE + path, opts);
    } catch {
      throw Object.assign(new Error('Could not reach the server. Check your connection and try again.'), { code: 'NETWORK' });
    }

    let data = null;
    if (res.status !== 204) {
      try { data = await res.json(); } catch { data = null; }
    }

    if (res.status === 401 && token) {
      this.setToken(null);
      App.user = null;
      UI.toast('Your session ended. Please sign in again.');
      App.go('login');
    }
    if (!res.ok) {
      const msg = data?.error || data?.detail || `Something went wrong (error ${res.status}).`;
      throw Object.assign(new Error(msg), { code: data?.code || String(res.status), status: res.status, field: data?.field, fields: data?.fields });
    }
    return data;
  },

  get(p)         { return this.request('GET', p); },
  post(p, body)  { return this.request('POST', p, body ?? {}); },
  patch(p, body) { return this.request('PATCH', p, body); },
  del(p)         { return this.request('DELETE', p); }
};

// ── App and router ────────────────────────────────────────
// Routes look like #home, #login, #report/42.
const PRIVATE = ['overview', 'analyze', 'report', 'history', 'profile'];
const GUEST_ONLY = ['login', 'signup', 'forgot'];
const ALIASES = { dashboard: 'overview', analyzer: 'analyze', result: 'report', features: 'about' };

const App = {
  user: null,
  config: null,

  async init() {
    // Accounts used to live only in the browser. They are not used any more.
    try { ['ru_user', 'ru_users', 'ru_reports'].forEach(k => localStorage.removeItem(k)); } catch {}

    const me = API.token() ? API.get('/api/me').catch(() => null) : Promise.resolve(null);
    const [user] = await Promise.all([me, this.loadConfig()]);
    this.user = user;
    window.addEventListener('hashchange', () => this.route());
    document.addEventListener('click', e => UI.closeMenus(e));
    document.addEventListener('keydown', e => { if (e.key === 'Escape') UI.closeMenus(); });
    this.route();
  },

  async loadConfig() {
    if (this.config && !this.config.offline) return this.config;
    try { this.config = await API.get('/api/auth/config'); }
    catch { this.config = { password: true, email_otp: true, signups_open: true, offline: true, experience_levels: [] }; }
    return this.config;
  },

  parse() {
    const raw = decodeURIComponent(location.hash.slice(1)) || 'home';
    const [name, ...rest] = raw.split('/');
    return { page: ALIASES[name] || name, param: rest.join('/') };
  },

  route() {
    const { page, param } = this.parse();
    if (PRIVATE.includes(page) && !this.user) {
      sessionStorage.setItem('ru_after', location.hash);
      location.hash = 'login';
      return;
    }
    if (GUEST_ONLY.includes(page) && this.user) { location.hash = 'overview'; return; }
    Pages.render(page, param);
  },

  go(page) {
    if (location.hash.slice(1) === page) this.route();
    else location.hash = page;
  }
};

// ── Sign-in state ─────────────────────────────────────────
const Auth = {
  signedIn(data, how) {
    API.setToken(data.token);
    App.user = data.user;
    UI.toast(data.created ? 'Your account is ready.' : how || 'Signed in.');
    let next = 'overview';
    try {
      const saved = sessionStorage.getItem('ru_after');
      sessionStorage.removeItem('ru_after');
      if (saved && !/login|signup|forgot/.test(saved)) next = saved.slice(1);
    } catch {}
    App.go(next);
  },

  async login(email, password)       { this.signedIn(await API.post('/api/auth/login', { email, password })); },
  register(name, email, password)    { return API.post('/api/auth/register', { name, email, password }); },
  async confirmSignup(email, code)   { this.signedIn(await API.post('/api/auth/register/verify', { email, code })); },
  forgot(email)                      { return API.post('/api/auth/password/forgot', { email }); },
  async reset(email, code, password) { this.signedIn(await API.post('/api/auth/password/reset', { email, code, password }), 'Password changed. You are signed in.'); },
  requestCode(email)                 { return API.post('/api/auth/otp/request', { email }); },
  async verifyCode(email, code)      { this.signedIn(await API.post('/api/auth/otp/verify', { email, code })); },
  async google(credential)           { this.signedIn(await API.post('/api/auth/google', { credential })); },
  async apple(id_token, name)        { this.signedIn(await API.post('/api/auth/apple', { id_token, name })); },

  async logout() {
    try { await API.post('/api/auth/logout'); } catch {}
    API.setToken(null);
    App.user = null;
    UI.toast('Signed out.');
    App.go('home');
  },

  async deleteAccount() {
    await API.del('/api/me');
    API.setToken(null);
    App.user = null;
    App.go('home');
  }
};

// ── Reports ───────────────────────────────────────────────
const Reports = {
  all()      { return API.get('/api/reports'); },
  get(id)    { return API.get(`/api/reports/${encodeURIComponent(id)}`); },
  del(id)    { return API.del(`/api/reports/${encodeURIComponent(id)}`); },
  analyze(file, target_role, job_description) {
    const fd = new FormData();
    fd.append('file', file);
    if (target_role) fd.append('target_role', target_role);
    if (job_description) fd.append('job_description', job_description);
    return API.post('/api/analyze', fd);
  },
  rerun(resumeId, target_role, job_description) {
    return API.post(`/api/resumes/${encodeURIComponent(resumeId)}/analyze`, { target_role, job_description });
  }
};

// ── Script loader (Google and Apple sign-in) ──────────────
const Scripts = {
  _p: {},
  load(src) {
    if (!this._p[src]) {
      this._p[src] = new Promise((res, rej) => {
        const s = document.createElement('script');
        s.src = src; s.async = true;
        s.onload = res;
        s.onerror = () => { delete this._p[src]; rej(new Error('load failed')); };
        document.head.appendChild(s);
      });
    }
    return this._p[src];
  }
};

// ── Helpers ───────────────────────────────────────────────
const UI = {
  // Escape text before it goes into innerHTML (file names, AI output, profile fields).
  esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  },

  $(id) { return document.getElementById(id); },

  toast(msg, ms = 3200) {
    let el = document.getElementById('toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'toast';
      el.className = 'toast';
      el.setAttribute('role', 'status');
      el.setAttribute('aria-live', 'polite');
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(el._t);
    el._t = setTimeout(() => el.classList.remove('show'), ms);
  },

  date(iso, withTime = false) {
    const d = new Date(iso);
    const opts = { day: 'numeric', month: 'short', year: 'numeric' };
    if (withTime) Object.assign(opts, { hour: 'numeric', minute: '2-digit' });
    return d.toLocaleString('en-IN', opts);
  },

  ago(iso) {
    const s = Math.round((Date.now() - new Date(iso)) / 1000);
    if (s < 60) return 'just now';
    const m = Math.round(s / 60); if (m < 60) return `${m} min ago`;
    const h = Math.round(m / 60); if (h < 24) return `${h} hour${h > 1 ? 's' : ''} ago`;
    const d = Math.round(h / 24); if (d < 7) return `${d} day${d > 1 ? 's' : ''} ago`;
    return this.date(iso);
  },

  level(score) { return score >= 75 ? 'excellent' : score >= 45 ? 'good' : 'poor'; },
  levelWord(level) { return { excellent: 'Strong', good: 'Getting there', poor: 'Needs work' }[level] || ''; },

  // Show or clear the message box with the given id.
  msg(id, text, kind = 'err') {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = text || '';
    el.className = `alert alert-${kind}${text ? ' show' : ''}`;
    if (text && kind === 'err') el.setAttribute('role', 'alert');
  },

  busy(btn, on, label) {
    if (!btn) return;
    if (on) { btn.dataset.label = btn.innerHTML; btn.textContent = label || 'Please wait…'; btn.disabled = true; }
    else    { if (btn.dataset.label) btn.innerHTML = btn.dataset.label; btn.disabled = false; }
  },

  markInvalid(ids, bad) {
    ids.forEach(id => { const el = document.getElementById(id); if (el) el.setAttribute('aria-invalid', bad.includes(id) ? 'true' : 'false'); });
  },

  closeMenus(e) {
    document.querySelectorAll('.menu.open').forEach(m => {
      if (e && m.parentElement.contains(e.target)) return;
      m.classList.remove('open');
      m.parentElement.querySelector('[aria-expanded]')?.setAttribute('aria-expanded', 'false');
    });
  },

  toggleMenu(btn) {
    const menu = btn.nextElementSibling;
    const open = !menu.classList.contains('open');
    UI.closeMenus();
    menu.classList.toggle('open', open);
    btn.setAttribute('aria-expanded', String(open));
  },

  validEmail(v) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v); },

  kb(bytes) { return bytes > 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`; },

  // Countdown on a "Resend code" button.
  cooldown(btn, secs = 60) {
    if (!btn) return;
    clearInterval(btn._timer);
    let left = secs;
    const tick = () => {
      if (!document.body.contains(btn)) return clearInterval(btn._timer);
      if (left <= 0) { clearInterval(btn._timer); btn.disabled = false; btn.textContent = 'Send a new code'; return; }
      btn.disabled = true; btn.textContent = `Send a new code (${left}s)`; left -= 1;
    };
    tick();
    btn._timer = setInterval(tick, 1000);
  },

  pwToggle(btn) {
    const input = btn.previousElementSibling;
    const show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    btn.textContent = show ? 'Hide' : 'Show';
    btn.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
  }
};

// ── Boot ──────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => App.init());
