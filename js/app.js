/* ============================================================
   ResumeAI: core (config, API client, auth, router, utils)
   ============================================================ */

// ── Site details ──────────────────────────────────────────
// Fill these in before launch. They appear on the Contact,
// Privacy Policy and Terms pages. Leave a value empty and the
// pages will leave that line out instead of showing a placeholder.
const SITE = {
  name:      'ResumeAI',
  owner:     '',          // Your full legal name or company name
  email:     '',          // Public contact address, e.g. on your custom domain
  domain:    '',          // e.g. 'resumeai.in' once connected in Vercel
  apiBase:   '',          // Backend address in production, e.g. 'https://api.resumeai.in'
  updated:   '3 November 2026',
  law:       'India'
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
      App.go('login');
    }
    if (!res.ok) {
      const msg = data?.error || data?.detail || `Something went wrong (error ${res.status}).`;
      throw Object.assign(new Error(msg), { code: data?.code || String(res.status), status: res.status });
    }
    return data;
  },

  get(p)        { return this.request('GET', p); },
  post(p, body) { return this.request('POST', p, body ?? {}); },
  patch(p, body){ return this.request('PATCH', p, body); },
  del(p)        { return this.request('DELETE', p); }
};

// ── App ───────────────────────────────────────────────────
const App = {
  user: null,
  config: null,

  async init() {
    // Accounts used to live only in the browser. They are not used any more.
    try { ['ru_user', 'ru_users', 'ru_reports'].forEach(k => localStorage.removeItem(k)); } catch {}

    if (API.token()) {
      try { this.user = await API.get('/api/me'); }
      catch { this.user = null; }
    }
    window.addEventListener('hashchange', () => this.route());
    this.route();
  },

  async loadConfig() {
    if (this.config) return this.config;
    try { this.config = await API.get('/api/auth/config'); }
    catch { this.config = { email_otp: true, google_client_id: null, apple_client_id: null, offline: true }; }
    return this.config;
  },

  route() {
    const hash = window.location.hash.slice(1) || 'home';
    const protected_ = ['dashboard','analyzer','result','profile'];
    const authOnly   = ['login','signup'];

    if (protected_.includes(hash) && !this.user) { location.hash = 'login'; return; }
    if (authOnly.includes(hash)   && this.user)  { location.hash = 'dashboard'; return; }

    Pages.render(hash);
    window.scrollTo(0,0);
  },

  go(page) {
    if (location.hash.slice(1) === page) this.route();
    else location.hash = page;
  }
};

// ── Auth ──────────────────────────────────────────────────
const Auth = {
  signedIn(data) {
    API.setToken(data.token);
    App.user = data.user;
    UI.toast(data.created ? 'Account created.' : 'Signed in.', 'ok');
    App.go(data.created && !data.user.name ? 'profile' : 'dashboard');
  },

  requestCode(email)            { return API.post('/api/auth/otp/request', { email }); },
  async verifyCode(email, code, name) { this.signedIn(await API.post('/api/auth/otp/verify', { email, code, name })); },
  async google(credential)      { this.signedIn(await API.post('/api/auth/google', { credential })); },
  async apple(id_token, name)   { this.signedIn(await API.post('/api/auth/apple', { id_token, name })); },

  async logout() {
    try { await API.post('/api/auth/logout'); } catch {}
    API.setToken(null);
    App.user = null;
    App.go('home');
  },

  async updateName(name) {
    App.user = await API.patch('/api/me', { name });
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
  analyze(file) {
    const fd = new FormData();
    fd.append('file', file);
    return API.post('/api/analyze', fd);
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

// ── UI Utils ──────────────────────────────────────────────
const UI = {
  // Escape text before it goes into innerHTML (file names, AI output, profile fields).
  esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, c => ({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;' }[c]));
  },

  toast(msg, type = 'default', ms = 3200) {
    let el = document.getElementById('toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'toast';
      el.className = 'toast';
      el.setAttribute('role', 'status');
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.className = `toast ${type === 'ok' ? 'ok' : type === 'err' ? 'err' : ''}`;
    el.classList.add('show');
    clearTimeout(el._t);
    el._t = setTimeout(() => el.classList.remove('show'), ms);
  },

  date(iso) {
    return new Date(iso).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  },

  showErr(id, msg) {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = msg;
    el.style.display = msg ? 'block' : 'none';
  },

  busy(btn, on, label) {
    if (!btn) return;
    if (on) { btn.dataset.label = btn.textContent; btn.textContent = label || 'Please wait'; btn.disabled = true; }
    else    { btn.textContent = btn.dataset.label || btn.textContent; btn.disabled = false; }
  },

  toggleSidebar() {
    document.querySelector('.sidebar')?.classList.toggle('open');
    document.querySelector('.overlay')?.classList.toggle('show');
  },

  closeSidebar() {
    document.querySelector('.sidebar')?.classList.remove('open');
    document.querySelector('.overlay')?.classList.remove('show');
  }
};

// ── Boot ──────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => App.init());
