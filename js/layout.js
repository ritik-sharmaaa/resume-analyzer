/* ResumeAI: page rendering and the parts every page shares */

const ICON = {
  logo: `<svg viewBox="0 0 18 22" aria-hidden="true"><path d="M1.5 1.5h10l5 5v14h-15z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="M11.5 1.5v5h5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="M5 12.5l2.5 2.5L13 9.5" fill="none" stroke="var(--pen)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  menu: `<svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M3 6h14M3 10h14M3 14h14" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>`,
  upload: `<svg width="30" height="30" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 15V4m0 0L7.5 8.5M12 4l4.5 4.5M5 15v3.5A1.5 1.5 0 0 0 6.5 20h11a1.5 1.5 0 0 0 1.5-1.5V15" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  check: `<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 6.2l2.2 2.2 4.8-5" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  warn: `<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M6 2.5v4.2" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><circle cx="6" cy="9.2" r="1" fill="currentColor"/></svg>`,
  cross: `<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M3.2 3.2l5.6 5.6M8.8 3.2l-5.6 5.6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>`,
  apple: `<svg width="16" height="18" viewBox="0 0 814 1000" aria-hidden="true"><path fill="currentColor" d="M788 341c-6 4-108 62-108 190 0 148 130 200 134 202-1 3-21 72-69 142-43 62-88 124-157 124s-87-40-166-40c-77 0-104 41-167 41s-107-57-157-128C40 789 0 670 0 557 0 375 118 279 235 279c62 0 114 41 153 41 37 0 95-43 166-43 27 0 124 2 188 64zM554 171c29-35 50-83 50-131 0-7-1-13-2-19-48 2-104 32-138 72-27 30-52 79-52 128 0 7 1 15 2 17 3 1 8 1 13 1 43 0 97-29 127-68z"/></svg>`,
  google: `<svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.5 0 6.7 1.2 9.2 3.6l6.9-6.9C35.9 2.4 30.4 0 24 0 14.6 0 6.6 5.4 2.7 13.3l8 6.2C12.6 13.6 17.8 9.5 24 9.5z"/><path fill="#4285F4" d="M46.5 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.7c-.6 3-2.3 5.5-4.8 7.2l7.7 6c4.5-4.2 6.9-10.3 6.9-17.7z"/><path fill="#FBBC05" d="M10.7 28.5c-.5-1.4-.8-2.9-.8-4.5s.3-3.1.8-4.5l-8-6.2C1 16.6 0 20.2 0 24s1 7.4 2.7 10.7l8-6.2z"/><path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.7-6c-2.2 1.5-5 2.3-8.2 2.3-6.2 0-11.4-4.1-13.3-9.7l-8 6.2C6.6 42.6 14.6 48 24 48z"/></svg>`,
  mail: `<svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true"><rect x="1.5" y="3" width="13" height="10" rx="1.5" stroke="currentColor" stroke-width="1.3"/><path d="M2 4l6 4.5L14 4" stroke="currentColor" stroke-width="1.3"/></svg>`,
  key: `<svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true"><circle cx="5" cy="8" r="3" stroke="currentColor" stroke-width="1.3"/><path d="M8 8h6.5M12 8v2.5M14 8v2" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>`
};

const Pages = {
  current: null,
  _seq: 0,

  titles: {
    home: '', about: 'How it works', contact: 'Contact', privacy: 'Privacy Policy', terms: 'Terms',
    login: 'Sign in', signup: 'Create an account', forgot: 'Reset your password',
    overview: 'Overview', analyze: 'New analysis', report: 'Report', history: 'History', profile: 'Profile',
    notFound: 'Page not found'
  },

  async render(page, param) {
    const root = document.getElementById('app');
    const name = typeof this[page] === 'function' && this.titles[page] !== undefined ? page : 'notFound';
    const seq = ++this._seq;
    let html;
    try {
      html = await this[name](param);
    } catch (err) {
      html = this.errorPage(err);
    }
    if (seq !== this._seq) return; // a newer navigation finished first
    root.innerHTML = html;
    const t = this.titles[name];
    document.title = t ? `${t} | ResumeAI` : 'ResumeAI | Check your resume before you apply';
    window.scrollTo(0, 0);
    const bind = this[`bind_${name}`];
    if (bind) bind.call(this, param);
  },

  errorPage(err) {
    const body = `
      <div class="center-msg">
        <h1>Something went wrong</h1>
        <p class="muted">${UI.esc(err?.message || 'Please try again.')}</p>
        <button class="btn btn-ink" onclick="App.route()">Try again</button>
      </div>`;
    return App.user ? this.appShell('', body) : this.publicShell('', body);
  },

  notice() {
    const text = App.config?.announcement;
    return text ? `<div class="notice" role="status">${UI.esc(text)}</div>` : '';
  },

  // ── Public pages ────────────────────────────────────────
  publicShell(active, body) {
    const links = [['about', 'How it works'], ['contact', 'Contact']];
    const nav = links.map(([id, label]) => `<a href="#${id}" ${active === id ? 'aria-current="page"' : ''}>${label}</a>`).join('');
    const cta = App.user
      ? `<a class="btn btn-ink btn-sm" href="#overview">Open my account</a>`
      : `<a class="btn btn-quiet btn-sm" href="#login">Sign in</a>
         <a class="btn btn-ink btn-sm" href="#signup">Check my resume</a>`;
    return `
    ${this.notice()}
    <header class="site-head">
      <div class="wrap">
        <a class="logo" href="#home">${ICON.logo}<span>ResumeAI</span></a>
        <nav class="site-nav" aria-label="Main">${nav}</nav>
        <div class="head-cta">
          ${cta}
          <button class="menu-btn" aria-label="Menu" aria-expanded="false" aria-controls="mnav"
            onclick="const n=document.getElementById('mnav');n.classList.toggle('open');this.setAttribute('aria-expanded',n.classList.contains('open'))">${ICON.menu}</button>
        </div>
      </div>
      <nav class="mobile-nav" id="mnav" aria-label="Main">
        ${links.map(([id, label]) => `<a href="#${id}">${label}</a>`).join('')}
        ${App.user ? '<a href="#overview">My account</a>' : '<a href="#login">Sign in</a><a href="#signup">Create an account</a>'}
      </nav>
    </header>
    <main id="main" tabindex="-1">${body}</main>
    ${this.footer()}`;
  },

  footer() {
    const year = new Date().getFullYear();
    return `
    <footer class="site-foot">
      <div class="wrap">
        <div class="foot-grid">
          <div>
            <a class="logo" href="#home">${ICON.logo}<span>ResumeAI</span></a>
            <p class="muted small" style="margin-top:10px;max-width:22rem">Resume feedback for people applying to jobs. Built and run independently in India.</p>
          </div>
          <div>
            <h4>Product</h4>
            <ul>
              <li><a href="#about">How it works</a></li>
              <li><a href="#${App.user ? 'analyze' : 'signup'}">Check a resume</a></li>
              <li><a href="#contact">Contact</a></li>
            </ul>
          </div>
          <div>
            <h4>Legal</h4>
            <ul>
              <li><a href="#privacy">Privacy Policy</a></li>
              <li><a href="#terms">Terms</a></li>
            </ul>
          </div>
        </div>
        <div class="foot-base">
          <span>&copy; ${year} ${UI.esc(SITE.owner || SITE.name)}</span>
          <span>Scores are estimates, not a promise from any employer.</span>
        </div>
      </div>
    </footer>`;
  },

  // ── Signed-in pages ─────────────────────────────────────
  appShell(active, body) {
    const u = App.user || {};
    const nav = [['overview', 'Overview'], ['analyze', 'New analysis'], ['history', 'History'], ['profile', 'Profile']];
    const admin = u.is_staff ? `<a href="${API_BASE}/admin/" target="_blank" rel="noopener">Admin portal</a>` : '';
    return `
    ${this.notice()}
    <header class="app-head">
      <div class="wrap">
        <a class="logo" href="#overview">${ICON.logo}<span>ResumeAI</span></a>
        <nav class="app-nav" aria-label="Account">
          ${nav.map(([id, label]) => `<a href="#${id}" ${active === id ? 'aria-current="page"' : ''}>${label}</a>`).join('')}
        </nav>
        <div class="acct">
          <button class="acct-btn" aria-haspopup="true" aria-expanded="false" onclick="UI.toggleMenu(this)">
            <span class="avatar">${UI.esc(u.initials || '?')}</span>
            <span class="acct-name">${UI.esc(u.name || u.email || '')}</span>
          </button>
          <div class="menu" role="menu">
            <div class="menu-who"><strong>${UI.esc(u.name || 'Your account')}</strong><span>${UI.esc(u.email || '')}</span></div>
            <a href="#profile" role="menuitem">Profile and settings</a>
            ${admin ? admin.replace('<a ', '<a role="menuitem" ') : ''}
            <a href="#home" role="menuitem">Website home</a>
            <hr>
            <button role="menuitem" onclick="Auth.logout()">Sign out</button>
          </div>
        </div>
      </div>
    </header>
    <main id="main" tabindex="-1" class="page"><div class="wrap">${body}</div></main>`;
  },

  // A sample resume excerpt marked up in red pen. Used on the home and sign-in pages.
  samplePaper(withNotes = true) {
    return `
    <div class="sheet-sample" aria-label="Sample: part of a resume with reviewer notes">
      <span class="sample-tag">Sample</span>
      <div class="sample-paper">
        <div class="sample-name">Priya Nair</div>
        <div class="sample-contact">Bengaluru · priya.nair@example.com · <span class="mark-circle">no LinkedIn</span></div>
        <div class="sample-h">Experience</div>
        <div class="sample-role">Frontend Developer, Lumen Retail <span>2023 to now</span></div>
        <ul>
          <li><span class="mark-line">Responsible for the checkout pages</span> of the web store.</li>
          <li>Rebuilt product search in React; results now load in 0.4s instead of 2.1s.</li>
          <li>Worked with the design team on <span class="mark-line">various</span> improvements.</li>
        </ul>
        <div class="sample-h">Skills</div>
        <div>JavaScript, React, HTML, CSS, Git, Figma</div>
      </div>
      ${withNotes ? `
      <div class="sample-score"><strong>61</strong><span>of 100</span></div>
      <div class="sample-notes">
        <p class="pen-note"><b>1</b>Say what you did, not what you owned. How many orders go through checkout?</p>
        <p class="pen-note"><b>2</b>"Various" hides the result. Name one change and its effect.</p>
        <p class="pen-note"><b>3</b>The job post asks for TypeScript and testing. Neither appears.</p>
      </div>` : ''}
    </div>`;
  }
};
