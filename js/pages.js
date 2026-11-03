/* ============================================================
   ResumeAI: pages and event binding
   ============================================================ */

const ICONS = {
  menu: `<svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="M3 5.5h14M3 10h14M3 14.5h14" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>`,
  upload: `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 15V4m0 0L7.5 8.5M12 4l4.5 4.5M5 15v3.5A1.5 1.5 0 0 0 6.5 20h11a1.5 1.5 0 0 0 1.5-1.5V15" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  apple: `<svg width="16" height="16" viewBox="0 0 814 1000" aria-hidden="true"><path fill="currentColor" d="M788 341c-6 4-108 62-108 190 0 148 130 200 134 202-1 3-21 72-69 142-43 62-88 124-157 124s-87-40-166-40c-77 0-104 41-167 41s-107-57-157-128C40 789 0 670 0 557 0 375 118 279 235 279c62 0 114 41 153 41 37 0 95-43 166-43 27 0 124 2 188 64zM554 171c29-35 50-83 50-131 0-7-1-13-2-19-48 2-104 32-138 72-27 30-52 79-52 128 0 7 1 15 2 17 3 1 8 1 13 1 43 0 97-29 127-68z"/></svg>`
};

const Pages = {
  current: null,  // report shown on the result page
  _seq: 0,

  async render(page) {
    const root = document.getElementById('app');
    if (!root) return;
    const map = {
      home: 'home', about: 'about', features: 'features',
      contact: 'contact', login: 'login', signup: 'signup',
      dashboard: 'dashboard', analyzer: 'analyzer',
      result: 'result', profile: 'profile',
      privacy: 'privacy', terms: 'terms'
    };
    const name = map[page] || 'notFound';
    const seq = ++this._seq;
    let html;
    try {
      html = await this[name]();
    } catch (err) {
      html = this.errorPage(err);
    }
    if (seq !== this._seq) return; // a newer navigation finished first
    root.innerHTML = html;
    document.title = this.titles[name] ? `${this.titles[name]} | ResumeAI` : 'ResumeAI | Resume analysis with Google Gemini';
    this.bind(page);
  },

  titles: {
    about: 'About', features: 'Features', contact: 'Contact', login: 'Sign in',
    signup: 'Create account', dashboard: 'Dashboard', analyzer: 'Analyze resume',
    result: 'Analysis result', profile: 'Profile', privacy: 'Privacy Policy',
    terms: 'Terms and Conditions', notFound: 'Page not found'
  },

  errorPage(err) {
    const inApp = !!App.user;
    const body = `
      <div class="empty">
        <p class="empty-text">${UI.esc(err?.message || 'Something went wrong.')}</p>
        <button class="btn btn-primary" style="margin-top:14px" onclick="App.route()">Try again</button>
      </div>`;
    return inApp
      ? `<div class="app">${this.sidebar('')}<div class="main">${this.topbar('Error')}<div class="body">${body}</div></div></div>`
      : `${this.pubNav()}<main style="padding-top:60px"><section class="section">${body}</section></main>`;
  },

  // ── Shared: Public Nav ──────────────────────────────────
  pubNav() {
    const right = App.user
      ? `<a class="btn btn-primary btn-sm" href="#dashboard">Dashboard</a>`
      : `<a class="btn btn-ghost btn-sm" href="#login">Log in</a>
         <a class="btn btn-primary btn-sm" href="#signup">Sign up</a>`;
    return `
    <nav class="pub-nav">
      <a class="logo" href="#home">
        <span class="logo-dot"></span>
        <span class="logo-name">ResumeAI</span>
      </a>
      <div class="pub-nav-links">
        <a href="#home">Home</a>
        <a href="#about">About</a>
        <a href="#features">Features</a>
        <a href="#contact">Contact</a>
      </div>
      <div class="pub-nav-cta">${right}</div>
    </nav>`;
  },

  // ── Shared: Sidebar ─────────────────────────────────────
  sidebar(active) {
    const u = App.user;
    const items = [
      { id: 'dashboard', label: 'Dashboard' },
      { id: 'analyzer',  label: 'Analyze Resume' },
      { id: 'profile',   label: 'Profile' },
    ];
    const pubItems = [
      { id: 'home',     label: 'Home' },
      { id: 'features', label: 'Features' },
      { id: 'contact',  label: 'Contact' },
    ];
    return `
    <div class="overlay" onclick="UI.closeSidebar()"></div>
    <aside class="sidebar">
      <div class="sidebar-top">
        <a class="logo" href="#home" onclick="UI.closeSidebar()">
          <span class="logo-dot"></span>
          <span class="logo-name">ResumeAI</span>
        </a>
      </div>
      <nav class="sidebar-nav">
        <div class="nav-label">Menu</div>
        ${items.map(x => `
          <a class="nav-item ${active===x.id?'active':''}" href="#${x.id}" onclick="UI.closeSidebar()">
            <span class="nav-dot"></span>${x.label}
          </a>`).join('')}
        <div class="nav-label" style="margin-top:8px">Pages</div>
        ${pubItems.map(x => `
          <a class="nav-item" href="#${x.id}" onclick="UI.closeSidebar()">
            <span class="nav-dot"></span>${x.label}
          </a>`).join('')}
      </nav>
      <div class="sidebar-bottom">
        <div class="user-row">
          <div class="avatar">${UI.esc(u?.initials||'?')}</div>
          <div style="min-width:0">
            <div class="user-name-sm">${UI.esc(u?.name||'Add your name')}</div>
            <div class="user-email-sm">${UI.esc(u?.email||'')}</div>
          </div>
        </div>
        <button class="btn-logout" onclick="Auth.logout()">Sign out</button>
      </div>
    </aside>`;
  },

  topbar(title) {
    return `
    <header class="topbar">
      <div style="display:flex;align-items:center;gap:12px">
        <button class="hamburger" onclick="UI.toggleSidebar()" aria-label="Open menu">${ICONS.menu}</button>
        <span class="topbar-title">${title}</span>
      </div>
    </header>`;
  },

  footer() {
    const year = new Date().getFullYear();
    return `
    <footer class="footer">
      <div class="footer-inner">
        <div>
          <a class="logo" href="#home">
            <span class="logo-dot"></span>
            <span class="logo-name">ResumeAI</span>
          </a>
          <p class="footer-text">&copy; ${year} ${UI.esc(SITE.owner || SITE.name)}</p>
        </div>
        <div class="footer-links">
          <a href="#about">About</a>
          <a href="#features">Features</a>
          <a href="#contact">Contact</a>
          <a href="#privacy">Privacy Policy</a>
          <a href="#terms">Terms and Conditions</a>
        </div>
      </div>
    </footer>`;
  },

  // ── HOME ────────────────────────────────────────────────
  home() {
    return `
    ${this.pubNav()}
    <main style="padding-top:60px">
      <section class="hero">
        <p class="hero-badge">Uses Google Gemini</p>
        <h1 class="hero-title">Find out what your<br>resume is missing</h1>
        <p class="hero-sub">
          Upload a PDF resume and get an estimated ATS score with a list of the exact changes that would raise it.
        </p>
        <div class="hero-btns">
          <a class="btn btn-primary btn-lg" href="#${App.user?'analyzer':'signup'}">Analyze my resume</a>
          <a class="btn btn-ghost btn-lg" href="#features">How it works</a>
        </div>

        <div class="hero-facts">
          ${[['Free','No payment needed'],['Resumes only','Other documents get no score'],['File not kept','Only your results are saved']].map(([v,l])=>`
          <div class="hero-fact">
            <div class="hero-fact-v">${v}</div>
            <div class="hero-fact-l">${l}</div>
          </div>`).join('')}
        </div>
      </section>

      <section class="section">
        <p class="section-eyebrow">What you get</p>
        <h2 class="section-title">A score, and how to raise it</h2>
        <p class="section-sub">Each report is written for the resume you upload, so the suggestions point at your actual content.</p>
        <div class="feat-grid">
          ${[
            ['Estimated ATS score','A score out of 100 built from four parts: keywords, formatting, experience and skills.'],
            ['Changes to make','A ranked list of edits, starting with the ones that would raise your score the most.'],
            ['Skills found and missing','The skills your resume mentions, and skills that are commonly expected in your field but absent.'],
            ['Resume check','If the file is not a resume, you are told so and no score is made up.'],
            ['History','Every analysis is saved to your account so you can compare versions as you edit.'],
            ['Sign in with a code','No password to remember. We email you a one-time code.'],
          ].map(([title,desc])=>`
          <div class="feat-card">
            <h3 class="feat-title">${title}</h3>
            <p class="feat-desc">${desc}</p>
          </div>`).join('')}
        </div>
      </section>

      <section class="section" style="padding-top:0">
        <div class="cta-box">
          <h2 class="cta-title">Ready to check your resume?</h2>
          <p class="cta-sub">All you need is your resume as a PDF with selectable text.</p>
          <a class="btn btn-primary btn-lg" href="#${App.user?'analyzer':'signup'}">Get started</a>
        </div>
      </section>

      ${this.footer()}
    </main>`;
  },

  // ── ABOUT ───────────────────────────────────────────────
  about() {
    return `
    ${this.pubNav()}
    <main style="padding-top:60px">
      <section class="section">
        <p class="section-eyebrow">About</p>
        <h1 class="section-title">A small tool for checking resumes</h1>
        <p class="prose-lead">
          ResumeAI reads your resume with Google Gemini and tells you what to fix. You get a score out of 100, the skills it found, the skills that are commonly expected for your field, and a ranked list of edits. The score is an estimate produced by an AI model. It is not taken from any employer's applicant tracking system.
        </p>

        <h2 class="section-title" style="font-size:1.6rem;margin-top:12px">How it works</h2>
        <div class="steps">
          ${[
            ['1','Read','Our server reads the text from your PDF. The file is processed in memory and is not saved.'],
            ['2','Check','If the text does not look like a resume, it stops there and no score is given.'],
            ['3','Analyze','The text is sent to Google\'s Gemini API, and the result is saved to your account.'],
          ].map(([n,t,d])=>`
          <div class="card">
            <div class="step-n">${n}</div>
            <h3 class="card-title">${t}</h3>
            <p class="card-text">${d}</p>
          </div>`).join('')}
        </div>
      </section>
      ${this.footer()}
    </main>`;
  },

  // ── FEATURES ────────────────────────────────────────────
  features() {
    return `
    ${this.pubNav()}
    <main style="padding-top:60px">
      <section class="section">
        <p class="section-eyebrow">Features</p>
        <h1 class="section-title">What ResumeAI does</h1>
        <p class="section-sub">Everything below works today. There are no paid tiers.</p>
        <div class="feat-grid">
          ${[
            ['Gemini analysis','Your resume text is analyzed by Google\'s Gemini model, not a keyword counter.'],
            ['Score breakdown','Keywords 30%, formatting 20%, experience 25%, skills 25%. You see each part.'],
            ['Ranked improvements','Every change is marked high, medium or low impact, with the exact fix to make.'],
            ['Field-specific gaps','The model works out your field from the resume and lists relevant skills you have not mentioned.'],
            ['Resume check','Invoices, letters, notes and other files are rejected. They never get a score.'],
            ['History','Past analyses are saved to your account. View or delete any of them.'],
            ['Download report','Save any analysis as a plain text file.'],
            ['Sign in your way','Use a one-time email code, or Google or Apple where available.'],
          ].map(([t,d])=>`
          <div class="feat-card">
            <h3 class="feat-title">${t}</h3>
            <p class="feat-desc">${d}</p>
          </div>`).join('')}
        </div>
      </section>
      ${this.footer()}
    </main>`;
  },

  // ── CONTACT ─────────────────────────────────────────────
  contact() {
    const emailCard = SITE.email ? `
      <div class="card" style="padding:16px 18px">
        <div class="meta-label">Email</div>
        <a class="text-link" href="mailto:${UI.esc(SITE.email)}">${UI.esc(SITE.email)}</a>
      </div>` : '';
    return `
    ${this.pubNav()}
    <main style="padding-top:60px">
      <section class="section">
        <p class="section-eyebrow">Contact</p>
        <h1 class="section-title">Get in touch</h1>
        <p class="section-sub">Questions, bug reports or feedback are all welcome.</p>

        <div class="contact-grid">
          <div style="display:flex;flex-direction:column;gap:12px">
            ${emailCard}
            <div class="card" style="padding:16px 18px">
              <div class="meta-label">Based in</div>
              <div style="font-size:0.875rem;font-weight:500">India</div>
            </div>
          </div>
          <div class="card">
            <h3 class="card-title">Send a message</h3>
            <div class="field">
              <label class="label" for="c-name">Name</label>
              <input class="input" id="c-name" placeholder="Your name">
            </div>
            <div class="field">
              <label class="label" for="c-msg">Message</label>
              <textarea class="input" id="c-msg" placeholder="What would you like to tell us?"></textarea>
            </div>
            <button class="btn btn-primary btn-full" id="c-send">Open in my email app</button>
            <p class="hint">This opens your email app with the message filled in. Nothing is sent until you press send there.</p>
          </div>
        </div>
      </section>
      ${this.footer()}
    </main>`;
  },

  // ── LEGAL ───────────────────────────────────────────────
  contactLine() {
    return SITE.email
      ? `email <a class="text-link" href="mailto:${UI.esc(SITE.email)}">${UI.esc(SITE.email)}</a>`
      : `use our <a class="text-link" href="#contact">Contact page</a>`;
  },

  privacy() {
    const who = SITE.owner ? `${UI.esc(SITE.name)} is operated by ${UI.esc(SITE.owner)} ("we", "us").` : `${UI.esc(SITE.name)} ("we", "us") is an independent project.`;
    return `
    ${this.pubNav()}
    <main style="padding-top:60px">
      <article class="section legal">
        <p class="section-eyebrow">Legal</p>
        <h1 class="section-title">Privacy Policy</h1>
        <p class="legal-date">Last updated: ${SITE.updated}</p>

        <p>${who} This policy explains what information we collect when you use the website${SITE.domain ? ` at ${UI.esc(SITE.domain)}` : ''}, why, and what you can do about it.</p>

        <h2>1. Information we collect</h2>
        <ul>
          <li><strong>Account details:</strong> your email address and the name you give us. If you sign in with Google or Apple, we also store the account ID that service gives us, so we can recognise you next time. We do not receive or store a Google or Apple password.</li>
          <li><strong>Analysis results:</strong> for each resume you analyze, we store the file name, the score and its breakdown, the summary, the skills found and missing, the strengths and the suggested changes.</li>
          <li><strong>Sign-in codes:</strong> when you ask for an email code, we store a scrambled version of it (not the code itself) for up to one day so we can check it.</li>
          <li><strong>Technical data:</strong> like any website, our hosting providers receive your IP address and browser details when you visit, and may keep these in request logs.</li>
        </ul>

        <h2>2. Your resume file</h2>
        <p>When you upload a resume, our server reads the text from the PDF in memory. We do not save the file or its full text. If the text looks like a resume, up to the first 12,000 characters are sent to Google's Gemini API to produce the analysis. Only the results listed above are saved to your account.</p>

        <h2>3. Google Gemini</h2>
        <p>Google processes the resume text under its own terms:</p>
        <ul>
          <li><a class="text-link" href="https://ai.google.dev/gemini-api/terms" target="_blank" rel="noopener">Gemini API Additional Terms of Service</a></li>
          <li><a class="text-link" href="https://policies.google.com/privacy" target="_blank" rel="noopener">Google Privacy Policy</a></li>
        </ul>
        <p>Under those terms, content sent through unpaid Gemini API services may be used by Google to improve its products, and may be reviewed by people. Do not upload a resume that contains information you are not comfortable sharing, such as ID numbers or bank details.</p>

        <h2>4. Why we use your information</h2>
        <p>We use your email to sign you in and to send you sign-in codes. We use your results to show you your history. We do not sell your information, show you ads, or send marketing emails.</p>

        <h2>5. Services we rely on</h2>
        <ul>
          <li>Google (Gemini API, and Sign in with Google if you choose it)</li>
          <li>Apple (Sign in with Apple, if you choose it)</li>
          <li>An email delivery service, to send sign-in codes</li>
          <li>Hosting providers for the website, the server and the database</li>
          <li>Google Fonts, which provides the typefaces</li>
        </ul>

        <h2>6. Cookies and browser storage</h2>
        <p>ResumeAI does not use cookies for tracking, analytics or advertising. Your browser stores a sign-in token so you stay signed in. Signing out removes it.</p>

        <h2>7. How long we keep it, and deleting it</h2>
        <p>We keep your account and results until you delete them. You can delete any report from your dashboard, and delete your whole account from the Profile page. Deleting your account removes your account details, reports and linked Google or Apple sign-ins from our database straight away. Copies in backups and logs are removed as those expire.</p>

        <h2>8. Your rights</h2>
        <p>You can ask us to access, correct or delete your information, or ask any question about how it is handled, by contacting us using the details below.</p>

        <h2>9. Age</h2>
        <p>ResumeAI is intended for people aged 18 and over.</p>

        <h2>10. Changes to this policy</h2>
        <p>If we change how ResumeAI handles information, we will update this page and the date at the top.</p>

        <h2>11. Contact</h2>
        <p>For questions about this policy, ${this.contactLine()}.</p>
      </article>
      ${this.footer()}
    </main>`;
  },

  terms() {
    const who = SITE.owner ? `${UI.esc(SITE.name)}, operated by ${UI.esc(SITE.owner)}` : UI.esc(SITE.name);
    return `
    ${this.pubNav()}
    <main style="padding-top:60px">
      <article class="section legal">
        <p class="section-eyebrow">Legal</p>
        <h1 class="section-title">Terms and Conditions</h1>
        <p class="legal-date">Last updated: ${SITE.updated}</p>

        <p>These terms apply to your use of ${who} ("ResumeAI", "we", "us"). By creating an account or running an analysis, you agree to them. If you do not agree, please do not use the service.</p>

        <h2>1. The service</h2>
        <p>ResumeAI is a free tool that sends the text of your resume to Google's Gemini API and shows you the response: an estimated score, a list of skills, and suggested changes. How we handle your information is described in our <a class="text-link" href="#privacy">Privacy Policy</a>.</p>

        <h2>2. Your account</h2>
        <p>You sign in with a one-time code sent to your email, or with Google or Apple. Keep access to your email account secure, because anyone who can read your email can sign in to your ResumeAI account. An account is for one person.</p>

        <h2>3. Your content</h2>
        <p>You keep all rights to the resumes you upload. You confirm that you have the right to submit any resume you upload, and that if it contains another person's information, you have their permission.</p>

        <h2>4. Fair use</h2>
        <p>To keep the service free, each account can run a limited number of analyses per day. Do not use ResumeAI to break the law, to process other people's personal data without permission, to interfere with the website or server, or to get around these limits.</p>

        <h2>5. AI output</h2>
        <p>Scores and suggestions are generated by an AI model and can be wrong, incomplete or inconsistent between runs. The score is an estimate. It is not produced by, and does not predict the result of, any employer's applicant tracking system. ResumeAI does not guarantee interviews, job offers or any other outcome. Use the feedback as one input and apply your own judgment.</p>

        <h2>6. Availability</h2>
        <p>The service is provided as it is and as available. We may change, limit or stop it at any time. Keep your own copy of anything important, for example by downloading reports.</p>

        <h2>7. Ending your account</h2>
        <p>You can delete your account at any time from the Profile page. We may suspend accounts that break these terms.</p>

        <h2>8. Limitation of liability</h2>
        <p>To the extent permitted by law, we are not liable for any indirect or consequential loss arising from your use of ResumeAI, including loss of data or of employment opportunities. Nothing in these terms limits any rights you have that cannot be limited by law.</p>

        <h2>9. Governing law</h2>
        <p>These terms are governed by the laws of ${UI.esc(SITE.law)}.</p>

        <h2>10. Changes</h2>
        <p>We may update these terms. The date at the top shows when they last changed. Continuing to use ResumeAI after a change means you accept the updated terms.</p>

        <h2>11. Contact</h2>
        <p>For questions about these terms, ${this.contactLine()}.</p>
      </article>
      ${this.footer()}
    </main>`;
  },

  // ── LOGIN / SIGNUP ──────────────────────────────────────
  login()  { return this.authPage('login'); },
  signup() { return this.authPage('signup'); },

  async authPage(mode) {
    const cfg = await App.loadConfig();
    const isSignup = mode === 'signup';
    const social = (cfg.google_client_id || cfg.apple_client_id) ? `
        <div class="social">
          ${cfg.google_client_id ? `<div id="g-btn" class="g-btn"></div>` : ''}
          ${cfg.apple_client_id ? `<button class="btn btn-apple btn-full" id="apple-btn">${ICONS.apple}<span>Continue with Apple</span></button>` : ''}
        </div>
        <div class="or"><span>or use your email</span></div>` : '';
    const offline = cfg.offline ? `<p class="err-msg" style="display:block;margin:0 0 16px">The server is not reachable right now, so signing in will not work. Please try again later.</p>` : '';

    return `
    <div class="auth-wrap">
      <div class="auth-box">
        <div class="auth-logo">
          <a class="logo" style="justify-content:center" href="#home">
            <span class="logo-dot"></span>
            <span class="logo-name">ResumeAI</span>
          </a>
        </div>
        <h2 class="auth-title">${isSignup ? 'Create your account' : 'Welcome back'}</h2>
        <p class="auth-sub">${isSignup ? 'No password needed. We email you a code.' : 'Sign in with a code sent to your email'}</p>
        ${offline}
        ${social}

        <div id="step-email">
          ${isSignup ? `
          <div class="field">
            <label class="label" for="o-name">Full name</label>
            <input class="input" id="o-name" autocomplete="name" placeholder="Your name">
          </div>` : ''}
          <div class="field">
            <label class="label" for="o-email">Email</label>
            <input class="input" id="o-email" type="email" autocomplete="email" placeholder="you@example.com">
          </div>
          <button class="btn btn-primary btn-full" id="o-send">Email me a code</button>
        </div>

        <div id="step-code" style="display:none">
          <p class="card-text" style="margin-bottom:14px">We sent a 6-digit code to <strong id="o-sent-to"></strong>. It expires in 10 minutes. Check your spam folder if you do not see it.</p>
          <div class="field">
            <label class="label" for="o-code">Code</label>
            <input class="input code-input" id="o-code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" placeholder="123456">
          </div>
          <button class="btn btn-primary btn-full" id="o-verify">${isSignup ? 'Verify and create account' : 'Verify and sign in'}</button>
          <div class="code-actions">
            <button class="link-btn" id="o-resend" disabled>Resend code</button>
            <button class="link-btn" id="o-back">Use a different email</button>
          </div>
        </div>

        <div class="err-msg" id="o-err"></div>
        <p class="hint" style="text-align:center">By continuing, you agree to our <a class="text-link" href="#terms">Terms and Conditions</a> and <a class="text-link" href="#privacy">Privacy Policy</a>.</p>
        <p class="auth-switch">${isSignup ? 'Have an account? <a href="#login">Sign in</a>' : 'New here? <a href="#signup">Create an account</a>'}</p>
        <p class="auth-switch" style="margin-top:8px"><a href="#home" class="muted-link">Back to home</a></p>
      </div>
    </div>`;
  },

  // ── DASHBOARD ───────────────────────────────────────────
  async dashboard() {
    const u = App.user;
    const reports = await Reports.all();
    const avg = reports.length ? Math.round(reports.reduce((s,r)=>s+r.score,0)/reports.length) : 0;

    const historyHTML = reports.length === 0
      ? `<div class="empty"><p class="empty-text">No analyses yet. Upload your first resume.</p>
         <a class="btn btn-primary" style="margin-top:14px" href="#analyzer">Analyze resume</a></div>`
      : `<div class="history-list">
          ${reports.slice(0,8).map(r=>`
          <div class="h-card">
            <div class="h-score ${UI.esc(r.level)}">${Number(r.score)}</div>
            <div class="h-info">
              <div class="h-name">${UI.esc(r.filename)}</div>
              <div class="h-date">${UI.date(r.created_at)}</div>
              <div class="h-bar"><div class="h-bar-fill ${UI.esc(r.level)}" style="width:${Number(r.score)}%"></div></div>
            </div>
            <div style="display:flex;gap:6px;flex-shrink:0">
              <button class="btn btn-ghost btn-sm" onclick="window.__rid=${Number(r.id)};App.go('result')">View</button>
              <button class="btn btn-sm btn-danger" onclick="deleteReport(${Number(r.id)}, this)">Delete</button>
            </div>
          </div>`).join('')}
        </div>`;

    return `
    <div class="app">
      ${this.sidebar('dashboard')}
      <div class="main">
        ${this.topbar('Dashboard')}
        <div class="body">
          <div style="margin-bottom:24px">
            <h1 class="page-h1">Good to see you${u?.name ? ', ' + UI.esc(u.name.split(' ')[0]) : ''}</h1>
            <p class="page-sub">Here is an overview of your resume analyses.</p>
          </div>

          <div class="stats">
            ${[
              [reports.length,'Analyses'],
              [reports.length ? avg : 'None yet','Average score'],
              [reports.length ? reports[0].score : 'None yet','Latest score'],
              [reports.filter(r=>r.level==='excellent').length,'Rated excellent'],
            ].map(([v,l])=>`
            <div class="stat">
              <div class="stat-val">${v}</div>
              <div class="stat-lbl">${l}</div>
            </div>`).join('')}
          </div>

          <div style="display:flex;gap:10px;margin-bottom:24px;flex-wrap:wrap">
            <a class="btn btn-primary" href="#analyzer">New analysis</a>
            <a class="btn btn-ghost" href="#profile">Edit profile</a>
          </div>

          <div class="card">
            <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:16px">
              <h3 class="card-title" style="margin-bottom:0">Recent analyses</h3>
              ${reports.length ? `<span class="tag tag-gray">${reports.length} total</span>` : ''}
            </div>
            ${historyHTML}
          </div>
        </div>
      </div>
    </div>`;
  },

  // ── ANALYZER ────────────────────────────────────────────
  analyzer() {
    return `
    <div class="app">
      ${this.sidebar('analyzer')}
      <div class="main">
        ${this.topbar('Analyze Resume')}
        <div class="body">
          <div style="max-width:620px">
            <h1 class="page-h1">Upload your resume</h1>
            <p class="page-sub" style="margin-bottom:24px">
              PDF only, with selectable text. Scanned images cannot be read. Files that are not resumes are rejected and get no score.
            </p>

            <div class="card" style="margin-bottom:16px">
              <div class="upload-area" id="drop-zone">
                <input type="file" id="resume-file" accept=".pdf,application/pdf" onchange="handleFile(event)" aria-label="Choose a PDF resume">
                <div class="upload-icon">${ICONS.upload}</div>
                <div class="upload-title">Drop a PDF here or click to browse</div>
                <div class="upload-sub">PDF resumes only, up to 10 MB</div>
              </div>
              <div class="file-pill" id="file-pill">
                <span id="file-name" style="flex:1;font-size:0.84rem;font-weight:500;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap"></span>
                <span id="file-size" style="font-size:0.75rem;color:var(--ink-3)"></span>
              </div>
            </div>

            <div class="card" style="margin-bottom:16px">
              <h3 class="card-title" style="font-size:0.95rem;margin-bottom:10px">What the analysis looks at</h3>
              <p class="card-text">
                Role keywords, ATS-friendly formatting, how clearly your experience and results are described, and how complete your skills are for your field. You get a ranked list of changes to make.
              </p>
            </div>

            <div class="err-msg" id="a-err" style="margin-bottom:12px;font-size:0.875rem"></div>

            <button class="btn btn-primary btn-full btn-lg" id="a-btn">Run analysis</button>

            <div class="loading-wrap" id="a-load" role="status">
              <div class="spinner"></div>
              <p class="loading-text">Reading and analyzing your resume. This can take up to a minute.</p>
            </div>
          </div>
        </div>
      </div>
    </div>`;
  },

  // ── RESULT ──────────────────────────────────────────────
  async result() {
    let id = window.__rid;
    window.__rid = null;
    if (!id) {
      const list = await Reports.all();
      id = list[0]?.id;
    }
    const r = id ? await Reports.get(id).catch(e => { if (e.status === 404) return null; throw e; }) : null;
    this.current = r;

    if (!r) return `
    <div class="app">
      ${this.sidebar('')}
      <div class="main">
        ${this.topbar('Result')}
        <div class="body">
          <div class="empty">
            <h1 class="page-h1">No result yet</h1>
            <p class="empty-text">Analyze a resume to see your score and what to improve.</p>
            <a class="btn btn-primary" style="margin-top:14px" href="#analyzer">Analyze a resume</a>
          </div>
        </div>
      </div>
    </div>`;

    const score = Number(r.score) || 0;
    const level = ['excellent','good','poor'].includes(r.level) ? r.level : 'poor';
    const circ = 377;
    const offset = circ - (score / 100) * circ;
    const scoreColor = level==='excellent' ? 'var(--green)' : level==='good' ? 'var(--amber)' : 'var(--red)';
    const scoreWord  = level==='excellent' ? 'Excellent' : level==='good' ? 'Good' : 'Needs work';
    const list = a => Array.isArray(a) ? a : [];
    const parts = [['keywords','Keywords','30%'],['formatting','Formatting','20%'],['experience','Experience','25%'],['skills','Skills','25%']];
    const improvements = list(r.improvements);

    return `
    <div class="app">
      ${this.sidebar('')}
      <div class="main">
        ${this.topbar('Analysis Result')}
        <div class="body">

          <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:22px;flex-wrap:wrap;gap:10px">
            <div style="min-width:0">
              <h1 class="page-h1">Resume analysis</h1>
              <p style="font-size:0.8rem;color:var(--ink-3);overflow-wrap:anywhere">${UI.esc(r.filename)} · ${UI.date(r.created_at)}</p>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              <a class="btn btn-ghost btn-sm" href="#dashboard">Dashboard</a>
              <a class="btn btn-ghost btn-sm" href="#analyzer">New analysis</a>
              <button class="btn btn-primary btn-sm" id="dl-btn">Download</button>
            </div>
          </div>

          <div class="result-grid" style="margin-bottom:18px">
            <div class="card" style="text-align:center;padding:24px 16px">
              <div class="ring-wrap">
                <svg width="140" height="140" viewBox="0 0 140 140" aria-hidden="true">
                  <circle class="ring-bg" cx="70" cy="70" r="60"/>
                  <circle class="ring-fill ${level}" cx="70" cy="70" r="60" style="stroke-dashoffset:${offset}"/>
                </svg>
                <div class="ring-center">
                  <div class="ring-score" style="color:${scoreColor}">${score}</div>
                  <div class="ring-label">Est. ATS score</div>
                </div>
              </div>
              <div style="margin-top:10px;font-size:0.8rem;font-weight:600;color:${scoreColor}">${scoreWord}</div>
            </div>

            <div class="card">
              <h3 class="card-title">Summary</h3>
              <p class="card-text" style="margin-bottom:16px">${UI.esc(r.summary||'Analysis complete.')}</p>
              <div class="bars">
                ${parts.map(([k,label,w])=>{
                  const v = Number(r.breakdown?.[k]) || 0;
                  const cls = v >= 75 ? 'excellent' : v >= 45 ? 'good' : 'poor';
                  return `
                  <div class="bar-row">
                    <div class="bar-head"><span>${label} <span class="bar-w">${w} of score</span></span><span>${v}</span></div>
                    <div class="h-bar"><div class="h-bar-fill ${cls}" style="width:${v}%"></div></div>
                  </div>`;
                }).join('')}
              </div>
            </div>
          </div>

          <div class="card improve-card" style="margin-bottom:18px">
            <h3 class="card-title" style="margin-bottom:4px">How to raise your ATS score</h3>
            <p class="page-sub" style="margin-bottom:14px">Make these changes in order. The first ones should make the biggest difference.</p>
            ${improvements.length ? `
            <ol class="improve-list">
              ${improvements.map(i => `
              <li class="improve">
                <div class="improve-top">
                  <span class="prio prio-${UI.esc(i.priority)}">${UI.esc(i.priority)} impact</span>
                  <span class="improve-area">${UI.esc(i.area)}</span>
                </div>
                <p class="improve-issue">${UI.esc(i.issue)}</p>
                <p class="improve-fix"><span>Do this:</span> ${UI.esc(i.fix)}</p>
              </li>`).join('')}
            </ol>` : '<p class="card-text">No changes were suggested for this resume.</p>'}
          </div>

          <div class="result-cols" style="margin-bottom:18px">
            <div class="card">
              <h3 class="card-title" style="font-size:0.95rem">Skills found</h3>
              <div class="chips">
                ${list(r.found_skills).length
                  ? list(r.found_skills).map(s=>`<span class="chip chip-found">${UI.esc(s)}</span>`).join('')
                  : '<span style="font-size:0.82rem;color:var(--ink-3)">None detected</span>'}
              </div>
            </div>
            <div class="card">
              <h3 class="card-title" style="font-size:0.95rem">Skills to consider adding</h3>
              <div class="chips">
                ${list(r.missing_skills).length
                  ? list(r.missing_skills).map(s=>`<span class="chip chip-missing">${UI.esc(s)}</span>`).join('')
                  : '<span style="font-size:0.82rem;color:var(--ink-3)">No major gaps found</span>'}
              </div>
              <p class="hint">Only add skills you actually have.</p>
            </div>
          </div>

          ${list(r.strengths).length ? `
          <div class="card" style="margin-bottom:18px">
            <h3 class="card-title" style="font-size:0.95rem">Strengths</h3>
            <ul class="suggestions">
              ${list(r.strengths).map(s=>`<li class="suggestion"><span class="suggestion-mark ok"></span><span>${UI.esc(s)}</span></li>`).join('')}
            </ul>
          </div>` : ''}

          <p class="hint">This score is an AI estimate. It is not produced by any employer's applicant tracking system and results can vary between runs.</p>

        </div>
      </div>
    </div>`;
  },

  // ── PROFILE ─────────────────────────────────────────────
  async profile() {
    const u = App.user;
    const reports = await Reports.all();
    const providers = (u?.providers || []).map(p => p === 'google' ? 'Google' : p === 'apple' ? 'Apple' : p);
    return `
    <div class="app">
      ${this.sidebar('profile')}
      <div class="main">
        ${this.topbar('Profile')}
        <div class="body" style="max-width:580px">
          <div class="profile-header">
            <div class="avatar-lg">${UI.esc(u?.initials||'?')}</div>
            <div style="min-width:0">
              <h1 class="profile-name">${UI.esc(u?.name || 'Add your name')}</h1>
              <div class="profile-email">${UI.esc(u?.email)}</div>
            </div>
          </div>

          <div class="card" style="margin-bottom:16px">
            <h3 class="card-title">Edit profile</h3>
            <div class="field">
              <label class="label" for="p-name">Full name</label>
              <input class="input" id="p-name" value="${UI.esc(u?.name||'')}" placeholder="Your name">
            </div>
            <div class="field">
              <label class="label" for="p-email">Email</label>
              <input class="input" id="p-email" type="email" value="${UI.esc(u?.email||'')}" disabled>
              <p class="hint">Your email is how you sign in, so it cannot be changed here.</p>
            </div>
            <div class="err-msg" id="p-err"></div>
            <button class="btn btn-primary" id="p-save">Save changes</button>
          </div>

          <div class="card">
            <h3 class="card-title">Account</h3>
            <div style="display:flex;flex-direction:column;gap:10px">
              ${[
                ['Member since', UI.date(u?.joined||new Date().toISOString())],
                ['Analyses run', reports.length],
                ['Sign-in methods', ['Email code', ...providers].join(', ')],
              ].map(([l,v])=>`
              <div class="kv">
                <span style="color:var(--ink-3)">${l}</span>
                <span>${UI.esc(v)}</span>
              </div>`).join('')}
            </div>
            <div class="divider"></div>
            <div style="display:flex;gap:10px;flex-wrap:wrap">
              <button class="btn-logout" onclick="Auth.logout()" style="width:auto;padding:9px 16px">Sign out</button>
              <button class="btn btn-sm btn-danger" id="p-delete">Delete account and reports</button>
            </div>
          </div>
        </div>
      </div>
    </div>`;
  },

  notFound() {
    return `
    ${this.pubNav()}
    <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:100vh;text-align:center;padding:20px">
      <div style="font-family:var(--f-serif);font-size:5rem;color:var(--ink-3);margin-bottom:12px" aria-hidden="true">404</div>
      <h1 class="page-h1" style="margin-bottom:20px">Page not found</h1>
      <a class="btn btn-primary" href="#home">Go home</a>
    </div>`;
  },

  // ── Event Binding ────────────────────────────────────────
  bind(page) {
    if (page === 'login' || page === 'signup') this.bindAuth(page);
    if (page === 'contact')  this.bindContact();
    if (page === 'analyzer') this.bindAnalyzer();
    if (page === 'profile')  this.bindProfile();
    if (page === 'result')   this.bindResult();
  },

  bindAuth(mode) {
    const $ = id => document.getElementById(id);
    if (!$('o-send')) return;
    let email = '';
    let timer = null;

    const startCooldown = (secs) => {
      const btn = $('o-resend');
      clearInterval(timer);
      let left = secs;
      btn.disabled = true;
      btn.textContent = `Resend code in ${left}s`;
      timer = setInterval(() => {
        left -= 1;
        if (!document.body.contains(btn)) { clearInterval(timer); return; }
        if (left <= 0) { clearInterval(timer); btn.disabled = false; btn.textContent = 'Resend code'; }
        else btn.textContent = `Resend code in ${left}s`;
      }, 1000);
    };

    const send = async (btn) => {
      UI.showErr('o-err', '');
      if (mode === 'signup' && !$('o-name').value.trim()) { UI.showErr('o-err', 'Please enter your name.'); return; }
      const value = $('o-email').value.trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) { UI.showErr('o-err', 'Enter a valid email address.'); return; }
      UI.busy(btn, true, 'Sending');
      try {
        await Auth.requestCode(value);
        email = value;
        $('o-sent-to').textContent = email;
        $('step-email').style.display = 'none';
        $('step-code').style.display = 'block';
        $('o-code').value = '';
        $('o-code').focus();
        startCooldown(60);
      } catch (e) {
        UI.showErr('o-err', e.message);
      } finally {
        UI.busy(btn, false);
      }
    };

    const verify = async () => {
      UI.showErr('o-err', '');
      const code = $('o-code').value.replace(/\D/g, '');
      if (code.length !== 6) { UI.showErr('o-err', 'Enter the 6-digit code from the email.'); return; }
      UI.busy($('o-verify'), true, 'Checking');
      try {
        await Auth.verifyCode(email, code, mode === 'signup' ? $('o-name').value.trim() : '');
      } catch (e) {
        UI.showErr('o-err', e.message);
        UI.busy($('o-verify'), false);
      }
    };

    $('o-send').addEventListener('click', e => send(e.currentTarget));
    $('o-email').addEventListener('keydown', e => e.key === 'Enter' && send($('o-send')));
    $('o-verify').addEventListener('click', verify);
    $('o-code').addEventListener('keydown', e => e.key === 'Enter' && verify());
    $('o-code').addEventListener('input', e => {
      e.target.value = e.target.value.replace(/\D/g, '').slice(0, 6);
      if (e.target.value.length === 6) verify();
    });
    $('o-resend').addEventListener('click', async () => {
      UI.showErr('o-err', '');
      try { await Auth.requestCode(email); UI.toast('A new code is on its way.', 'ok'); startCooldown(60); }
      catch (e) { UI.showErr('o-err', e.message); }
    });
    $('o-back').addEventListener('click', () => {
      clearInterval(timer);
      $('step-code').style.display = 'none';
      $('step-email').style.display = 'block';
      UI.showErr('o-err', '');
    });

    this.bindSocial();
  },

  async bindSocial() {
    const cfg = App.config || {};
    const gBox = document.getElementById('g-btn');
    if (cfg.google_client_id && gBox) {
      try {
        await Scripts.load('https://accounts.google.com/gsi/client');
        google.accounts.id.initialize({
          client_id: cfg.google_client_id,
          callback: async (resp) => {
            UI.showErr('o-err', '');
            try { await Auth.google(resp.credential); }
            catch (e) { UI.showErr('o-err', e.message); }
          }
        });
        google.accounts.id.renderButton(gBox, {
          theme: 'filled_black', size: 'large', text: 'continue_with', shape: 'rectangular',
          width: Math.min(348, gBox.clientWidth || 348)
        });
      } catch {
        gBox.innerHTML = '<p class="hint">Google sign-in could not load. Use your email instead.</p>';
      }
    }

    const aBtn = document.getElementById('apple-btn');
    if (cfg.apple_client_id && aBtn) {
      aBtn.addEventListener('click', async () => {
        UI.showErr('o-err', '');
        try {
          await Scripts.load('https://appleid.cdn-apple.com/appleauth/static/jsapi/appleid/1/en_US/appleid.auth.js');
          AppleID.auth.init({
            clientId: cfg.apple_client_id,
            scope: 'name email',
            redirectURI: cfg.apple_redirect_uri || location.origin,
            usePopup: true
          });
          const data = await AppleID.auth.signIn();
          const n = data.user?.name;
          const name = n ? [n.firstName, n.lastName].filter(Boolean).join(' ') : '';
          await Auth.apple(data.authorization.id_token, name);
        } catch (e) {
          if (e?.error === 'popup_closed_by_user' || e?.error === 'user_cancelled_authorize') return;
          UI.showErr('o-err', e?.message || 'Apple sign-in did not complete. Please try again.');
        }
      });
    }
  },

  bindContact() {
    document.getElementById('c-send')?.addEventListener('click', () => {
      const n = document.getElementById('c-name').value.trim();
      const m = document.getElementById('c-msg').value.trim();
      if (!n||!m) { UI.toast('Add your name and a message.','err'); return; }
      if (!SITE.email) { UI.toast('A contact address has not been set up yet.','err'); return; }
      const subject = encodeURIComponent(`ResumeAI message from ${n}`);
      const body = encodeURIComponent(m);
      window.location.href = `mailto:${SITE.email}?subject=${subject}&body=${body}`;
    });
  },

  bindAnalyzer() {
    window._file = null;
    const zone = document.getElementById('drop-zone');
    if (!zone) return;
    zone.addEventListener('dragover', e => { e.preventDefault(); zone.classList.add('over'); });
    zone.addEventListener('dragleave', () => zone.classList.remove('over'));
    zone.addEventListener('drop', e => {
      e.preventDefault(); zone.classList.remove('over');
      const f = e.dataTransfer.files[0];
      if (f) { window._file = f; showFilePill(f); }
    });
    document.getElementById('a-btn')?.addEventListener('click', runAnalysis);
  },

  bindProfile() {
    const save = document.getElementById('p-save');
    save?.addEventListener('click', async () => {
      const name = document.getElementById('p-name').value.trim();
      UI.showErr('p-err', '');
      if (!name) { UI.showErr('p-err', 'Name is required.'); return; }
      UI.busy(save, true, 'Saving');
      try {
        await Auth.updateName(name);
        UI.toast('Profile updated.','ok');
        App.go('profile');
      } catch (e) {
        UI.showErr('p-err', e.message);
        UI.busy(save, false);
      }
    });

    const del = document.getElementById('p-delete');
    del?.addEventListener('click', async () => {
      if (del.dataset.confirm !== '1') {
        del.dataset.confirm = '1';
        del.textContent = 'Click again to permanently delete';
        return;
      }
      UI.busy(del, true, 'Deleting');
      try {
        await Auth.deleteAccount();
        UI.toast('Your account and reports were deleted.','ok',4000);
      } catch (e) {
        UI.busy(del, false);
        UI.toast(e.message, 'err');
      }
    });
  },

  bindResult() {
    document.getElementById('dl-btn')?.addEventListener('click', downloadReport);
  }
};

// ── Global handlers ──────────────────────────────────────
function handleFile(e) {
  const f = e.target.files[0];
  if (f) { window._file = f; showFilePill(f); }
}

function showFilePill(f) {
  const pill = document.getElementById('file-pill');
  const name = document.getElementById('file-name');
  const size = document.getElementById('file-size');
  if (pill && name && size) {
    name.textContent = f.name;
    size.textContent = (f.size/1024).toFixed(1)+' KB';
    pill.classList.add('show');
  }
}

async function deleteReport(id, btn) {
  UI.busy(btn, true, 'Deleting');
  try {
    await Reports.del(id);
    App.go('dashboard');
  } catch (e) {
    UI.busy(btn, false);
    UI.toast(e.message, 'err');
  }
}

async function runAnalysis() {
  const file = window._file;
  const btn  = document.getElementById('a-btn');
  const load = document.getElementById('a-load');

  UI.showErr('a-err', '');

  if (!file) return UI.showErr('a-err', 'Please select a PDF resume first.');
  if (!file.name.toLowerCase().endsWith('.pdf')) return UI.showErr('a-err', 'Only PDF files are supported.');
  if (file.size > 10 * 1024 * 1024) return UI.showErr('a-err', 'File too large. The limit is 10 MB.');

  btn.style.display = 'none';
  load.classList.add('show');

  try {
    const report = await Reports.analyze(file);
    window._file = null;
    window.__rid = report.id;
    UI.toast(`Analysis complete. Score: ${report.score}`, 'ok');
    App.go('result');
  } catch (err) {
    btn.style.display = 'flex';
    load.classList.remove('show');
    UI.showErr('a-err', err.status === 429
      ? 'You have reached today\'s analysis limit. Please try again tomorrow.'
      : err.message);
  }
}

function downloadReport() {
  const r = Pages.current;
  if (!r) return;
  const lines = (a) => Array.isArray(a) && a.length ? a.map((s,i)=>`${i+1}. ${s}`).join('\n') : 'None';
  const b = r.breakdown || {};
  const improvements = Array.isArray(r.improvements) && r.improvements.length
    ? r.improvements.map((i,n)=>`${n+1}. [${String(i.priority).toUpperCase()} IMPACT, ${i.area}]\n   Issue: ${i.issue}\n   Do this: ${i.fix}`).join('\n\n')
    : 'None';
  const text = `
RESUME ANALYSIS REPORT
======================
File: ${r.filename}
Date: ${UI.date(r.created_at)}
Estimated ATS score: ${r.score} / 100 (${String(r.level).toUpperCase()})

SCORE BREAKDOWN
Keywords (30%):   ${b.keywords ?? 0}
Formatting (20%): ${b.formatting ?? 0}
Experience (25%): ${b.experience ?? 0}
Skills (25%):     ${b.skills ?? 0}

SUMMARY
${r.summary}

HOW TO RAISE YOUR ATS SCORE
${improvements}

SKILLS FOUND (${r.found_skills?.length||0})
${r.found_skills?.join(', ')||'None'}

SKILLS TO CONSIDER ADDING (${r.missing_skills?.length||0})
${r.missing_skills?.join(', ')||'None'}

STRENGTHS
${lines(r.strengths)}

This score is an AI estimate and is not produced by any employer's applicant tracking system.
  `.trim();
  const blob = new Blob([text], { type:'text/plain' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  const base = String(r.filename || 'resume').replace(/\.pdf$/i, '').replace(/[^\w.-]+/g, '-');
  a.href = url; a.download = `${base}-analysis.txt`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  UI.toast('Report downloaded.','ok');
}
