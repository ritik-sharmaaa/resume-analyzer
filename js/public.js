/* ResumeAI: public pages */

Object.assign(Pages, {

  // ── Home ────────────────────────────────────────────────
  home() {
    const start = App.user ? 'analyze' : 'signup';
    return this.publicShell('home', `
    <section class="hero">
      <div class="wrap">
        <div>
          <h1>Your resume, read the way <em>hiring software</em> reads it.</h1>
          <p class="lede">Upload a PDF or Word file. In under a minute you get an estimated ATS score, the specific lines worth rewriting, and the keywords a job post expects that your resume doesn’t mention yet.</p>
          <div class="hero-actions">
            <a class="btn btn-ink btn-lg" href="#${start}">Check my resume</a>
            <button class="btn btn-line btn-lg" onclick="document.getElementById('report').scrollIntoView({behavior:'smooth'})">What a report looks like</button>
          </div>
          <div class="hero-meta">
            <span>${ICON.check} Free to use</span>
            <span>${ICON.check} PDF or .docx</span>
            <span>${ICON.check} Delete your data any time</span>
          </div>
        </div>
        ${this.samplePaper()}
      </div>
    </section>

    <section class="band" aria-labelledby="how">
      <div class="wrap">
        <p class="kicker">How it works</p>
        <h2 class="h2" id="how">Three steps, about a minute</h2>
        <ol class="steps">
          <li class="step"><div class="step-n">1</div><h3 class="h3">Upload your resume</h3><p>PDF or Word. Add the job title you are going for, and paste the job post if you have one.</p></li>
          <li class="step"><div class="step-n">2</div><h3 class="h3">We read it twice</h3><p>First with rule-based checks like the ones an ATS parser runs, then with Google’s Gemini model for the judgement calls.</p></li>
          <li class="step"><div class="step-n">3</div><h3 class="h3">Fix the top items</h3><p>Changes are ranked by how much they should help. Upload the new version and compare scores.</p></li>
        </ol>
      </div>
    </section>

    <section class="band" id="report" aria-labelledby="inreport">
      <div class="wrap split">
        <div>
          <p class="kicker">In every report</p>
          <h2 class="h2" id="inreport">Feedback that points at your actual lines</h2>
          <p class="prose">Generic advice like “use action verbs” is easy to find. A report here quotes the part of your resume it is talking about and gives you a rewrite to work from.</p>
        </div>
        <ul class="ruled">
          <li><strong>Estimated ATS score</strong><span>Out of 100, built from keywords, formatting, experience and skills, with each part shown.</span></li>
          <li><strong>Ranked changes</strong><span>Marked high, medium or low impact, each with the exact change to make.</span></li>
          <li><strong>Parser checks</strong><span>Contact details, standard headings, length, numbers in your results, filler phrases, unreadable text.</span></li>
          <li><strong>Job post match</strong><span>Paste a job post and see which of its key terms you already cover and which are missing.</span></li>
          <li><strong>History</strong><span>Every report is saved to your account, so you can see the score move as you edit.</span></li>
        </ul>
      </div>
    </section>

    <section class="band" aria-labelledby="honest">
      <div class="wrap split">
        <div>
          <p class="kicker">About the score</p>
          <h2 class="h2" id="honest">An estimate, and we say so</h2>
          <div class="prose">
            <p>Every company configures its applicant tracking system differently, and none of them publish how they rank people. No website can tell you what a particular employer’s system will do with your resume.</p>
            <p>What we can do is check the things those systems and the recruiters behind them consistently reward, and be clear about how the number is made.</p>
          </div>
        </div>
        <div>
          <table class="weights">
            <tbody>
              <tr><td>Keywords</td><td>Terms for your target role, or from the job post you paste</td><td>30%</td></tr>
              <tr><td>Experience</td><td>Clear roles, strong verbs, results with numbers</td><td>25%</td></tr>
              <tr><td>Skills</td><td>How complete your skills are for the role</td><td>25%</td></tr>
              <tr><td>Formatting</td><td>Standard headings, readable text, sensible length</td><td>20%</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="band" aria-labelledby="faq">
      <div class="wrap">
        <h2 class="h2" id="faq">Questions people ask</h2>
        <div class="faq" style="margin-top:20px">
          <details><summary>Does it cost anything?</summary><p>No. There is a daily limit per account so the service stays free for everyone.</p></details>
          <details><summary>Which files can I upload?</summary><p>PDF and Word (.docx) files up to 10 MB. The text has to be selectable, so a scanned photo of a resume will not work. Export it from Word or Google Docs instead.</p></details>
          <details><summary>Do you keep my resume?</summary><p>We keep the text read from your file, not the file itself, so you can check the same resume against another job later. Deleting a report removes that text once no other report uses it, and deleting your account removes everything.</p></details>
          <details><summary>Can I check my resume against a specific job?</summary><p>Yes. Paste the job post when you upload, or open an old report and check it again against a new post. Keywords and skills are then judged against that post.</p></details>
          <details><summary>Why did my file get no score?</summary><p>If the file is not a resume (a cover letter, a certificate, an invoice), we say so and do not make up a score.</p></details>
          <details><summary>How do I sign in?</summary><p>With Google, Apple, or your email and a password. You can also ask for a one-time code by email instead of typing a password.</p></details>
        </div>
      </div>
    </section>

    <section class="band band-tight">
      <div class="wrap closing">
        <p>Have your resume handy? It takes about a minute.</p>
        <a class="btn btn-ink btn-lg" href="#${start}">Check my resume</a>
      </div>
    </section>`);
  },

  // ── How it works ────────────────────────────────────────
  about() {
    return this.publicShell('about', `
    <div class="wrap">
      <div class="page-hero">
        <h1>How ResumeAI works</h1>
        <p class="lede" style="margin-bottom:0">What happens to your resume after you press upload, in order.</p>
      </div>
      <div class="split" style="padding-bottom:64px">
        <ol class="ruled">
          <li><strong>1. Reading</strong><span>Our server reads the text from your PDF or Word file. The file itself is not saved.</span></li>
          <li><strong>2. Resume check</strong><span>If the text does not look like a resume, it stops here and no score is given.</span></li>
          <li><strong>3. Parser checks</strong><span>Rule-based checks look for contact details, standard headings, length, numbers in your results, action verbs, first person and filler phrases. If you pasted a job post, its key terms are compared with your resume.</span></li>
          <li><strong>4. AI review</strong><span>The text, your target role and the job post go to Google’s Gemini model, which scores four areas and writes the ranked changes.</span></li>
          <li><strong>5. Saved to your account</strong><span>The report and the text of your resume are stored so you can come back to them. You can delete either at any time.</span></li>
        </ol>
        <div class="prose">
          <h2 class="h3" style="color:var(--ink)">If the AI is unavailable</h2>
          <p>Occasionally Gemini is busy or down. Rather than fail, you get a report built from the parser checks alone. It is labelled as such, and you can run the full check again later.</p>
          <h2 class="h3" style="color:var(--ink);margin-top:28px">Who runs it</h2>
          <p>ResumeAI is a small independent project built in India. It is not affiliated with any employer, job board or applicant tracking system vendor.</p>
          <p style="margin-top:24px"><a class="btn btn-ink" href="#${App.user ? 'analyze' : 'signup'}">Check my resume</a></p>
        </div>
      </div>
    </div>`);
  },

  // ── Contact ─────────────────────────────────────────────
  contact() {
    const u = App.user;
    return this.publicShell('contact', `
    <div class="wrap">
      <div class="page-hero">
        <h1>Contact</h1>
        <p class="lede" style="margin-bottom:0">Found a bug, have a question about your data, or an idea? Write to us here.</p>
      </div>
      <div class="contact-grid">
        <dl class="contact-facts">
          ${SITE.email ? `<dt>Email</dt><dd><a class="link" href="mailto:${UI.esc(SITE.email)}">${UI.esc(SITE.email)}</a></dd>` : ''}
          <dt>Based in</dt><dd>India</dd>
          <dt>Replies</dt><dd>Usually within two working days</dd>
          <dt>About your data</dt><dd class="muted" style="font-weight:400">You can delete reports and your whole account yourself from your profile, no message needed.</dd>
        </dl>
        <form class="panel" id="c-form" novalidate>
          <div class="alert" id="c-msg"></div>
          <div class="field">
            <label class="label" for="c-name">Your name</label>
            <input class="input" id="c-name" autocomplete="name" value="${UI.esc(u?.name || '')}">
          </div>
          <div class="field">
            <label class="label" for="c-email">Email for our reply</label>
            <input class="input" id="c-email" type="email" autocomplete="email" value="${UI.esc(u?.email || '')}">
          </div>
          <div class="field">
            <label class="label" for="c-text">Message</label>
            <textarea class="textarea" id="c-text" rows="6" maxlength="5000"></textarea>
          </div>
          <button class="btn btn-ink" type="submit" id="c-send">Send message</button>
        </form>
      </div>
    </div>`);
  },

  bind_contact() {
    UI.$('c-form')?.addEventListener('submit', async e => {
      e.preventDefault();
      const name = UI.$('c-name').value.trim(), email = UI.$('c-email').value.trim(), message = UI.$('c-text').value.trim();
      UI.msg('c-msg', '');
      if (!name) return UI.msg('c-msg', 'Please enter your name.');
      if (!UI.validEmail(email)) return UI.msg('c-msg', 'Enter a valid email address so we can reply.');
      if (message.length < 10) return UI.msg('c-msg', 'Please write a little more in your message.');
      const btn = UI.$('c-send');
      UI.busy(btn, true, 'Sending…');
      try {
        await API.post('/api/contact', { name, email, message });
        UI.$('c-form').innerHTML = `<h2 class="h3">Thanks, ${UI.esc(name.split(' ')[0])}.</h2><p class="muted">Your message reached us. We will reply to ${UI.esc(email)}.</p>`;
      } catch (err) {
        UI.msg('c-msg', err.message);
        UI.busy(btn, false);
      }
    });
  },

  // ── Legal ───────────────────────────────────────────────
  contactLine() {
    return SITE.email
      ? `email <a class="link" href="mailto:${UI.esc(SITE.email)}">${UI.esc(SITE.email)}</a>`
      : `use our <a class="link" href="#contact">Contact page</a>`;
  },

  privacy() {
    const who = SITE.owner ? `${UI.esc(SITE.name)} is operated by ${UI.esc(SITE.owner)} ("we", "us").` : `${UI.esc(SITE.name)} ("we", "us") is an independent project.`;
    return this.publicShell('privacy', `
    <div class="wrap">
      <article class="legal">
        <div class="page-hero" style="padding-bottom:0"><h1>Privacy Policy</h1></div>
        <p class="updated">Last updated ${SITE.updated}</p>

        <p>${who} This policy explains what we collect when you use the website${SITE.domain ? ` at ${UI.esc(SITE.domain)}` : ''}, why, and what you can do about it.</p>

        <h2>1. What we collect</h2>
        <ul>
          <li><strong>Account details:</strong> your email address and name. If you choose to add them on your profile: your current title, phone number, location, target role, experience level, LinkedIn and website addresses.</li>
          <li><strong>Password:</strong> if you set one, we store only a one-way hash of it. Nobody, including us, can read your password.</li>
          <li><strong>Google and Apple sign-in:</strong> the account ID that service gives us, so we recognise you next time. We never receive your Google or Apple password.</li>
          <li><strong>Resume text:</strong> the text read from each file you upload, with the file name, type, size, page and word count. The original file is not saved.</li>
          <li><strong>Reports:</strong> each analysis, including the score, the feedback, the target role and any job post you pasted.</li>
          <li><strong>Sign-in history:</strong> the date, the method you used, your IP address and a short description of your browser, for each sign-in. You can see this on your profile.</li>
          <li><strong>Email codes:</strong> when we email you a code, we store a scrambled version of it (not the code itself) for up to one day.</li>
          <li><strong>Messages:</strong> anything you send through the contact form, with the name and email you give.</li>
        </ul>

        <h2>2. Your resume and Google Gemini</h2>
        <p>When you run an analysis, up to the first 12,000 characters of your resume text, your target role and any job post you pasted are sent to Google’s Gemini API to produce the feedback. Google processes this under its own terms:</p>
        <ul>
          <li><a class="link" href="https://ai.google.dev/gemini-api/terms" target="_blank" rel="noopener">Gemini API Additional Terms of Service</a></li>
          <li><a class="link" href="https://policies.google.com/privacy" target="_blank" rel="noopener">Google Privacy Policy</a></li>
        </ul>
        <p>Under those terms, content sent through unpaid Gemini API services may be used by Google to improve its products and may be reviewed by people. Do not upload a resume containing things you would not want shared, such as ID numbers or bank details.</p>

        <h2>3. Why we use it</h2>
        <p>To sign you in and keep your account secure, to produce and store your reports, to let you check a saved resume again, and to answer your messages. We do not sell your information, show ads, or send marketing email.</p>

        <h2>4. Who can see it</h2>
        <p>You, and the small number of people who run ResumeAI, through a password-protected admin area used for support, abuse prevention and fixing problems.</p>

        <h2>5. Services we rely on</h2>
        <ul>
          <li>Google (Gemini API, and Sign in with Google if you use it)</li>
          <li>Apple (Sign in with Apple, if you use it)</li>
          <li>An email delivery service, to send codes</li>
          <li>Hosting providers for the website, the server and the database</li>
          <li>Google Fonts, which serves the typefaces</li>
        </ul>

        <h2>6. Cookies and browser storage</h2>
        <p>We do not use cookies for tracking, analytics or advertising. Your browser stores a sign-in token so you stay signed in. Signing out removes it.</p>

        <h2>7. Keeping and deleting</h2>
        <p>We keep your information until you delete it. Delete a report from your history and its resume text is removed too, once no other report uses it. Delete your account from your profile and your account, reports, resume text, sign-in history and linked sign-ins are removed from our database straight away. Copies in backups and logs disappear as those expire.</p>

        <h2>8. Your rights</h2>
        <p>You can ask us to access, correct or delete your information, or ask how it is handled, using the details below.</p>

        <h2>9. Age</h2>
        <p>ResumeAI is meant for people aged 18 and over.</p>

        <h2>10. Changes</h2>
        <p>If we change how we handle information, we will update this page and the date at the top.</p>

        <h2>11. Contact</h2>
        <p>For questions about this policy, ${this.contactLine()}.</p>
      </article>
    </div>`);
  },

  terms() {
    const who = SITE.owner ? `${UI.esc(SITE.name)}, operated by ${UI.esc(SITE.owner)}` : UI.esc(SITE.name);
    return this.publicShell('terms', `
    <div class="wrap">
      <article class="legal">
        <div class="page-hero" style="padding-bottom:0"><h1>Terms and Conditions</h1></div>
        <p class="updated">Last updated ${SITE.updated}</p>

        <p>These terms apply to your use of ${who} ("ResumeAI", "we", "us"). By creating an account or running an analysis, you agree to them. If you do not agree, please do not use the service.</p>

        <h2>1. The service</h2>
        <p>ResumeAI is a free tool that checks the text of your resume with rule-based checks and Google’s Gemini API, and shows you an estimated score and suggested changes. How we handle your information is described in our <a class="link" href="#privacy">Privacy Policy</a>.</p>

        <h2>2. Your account</h2>
        <p>You can sign in with your email and a password, a one-time code sent to your email, Google or Apple. Keep your password and your email account secure, because anyone with access to them can sign in to your ResumeAI account. An account is for one person.</p>

        <h2>3. Your content</h2>
        <p>You keep all rights to the resumes you upload. You confirm that you have the right to submit them, and that if a resume contains another person’s information, you have their permission.</p>

        <h2>4. Fair use</h2>
        <p>To keep the service free, each account can run a limited number of analyses per day. Do not use ResumeAI to break the law, to process other people’s personal data without permission, to interfere with the website or server, or to get around these limits.</p>

        <h2>5. AI output</h2>
        <p>Scores and suggestions are generated automatically and can be wrong, incomplete or different between runs. The score is an estimate. It is not produced by, and does not predict the result of, any employer’s applicant tracking system. ResumeAI does not guarantee interviews, job offers or any other outcome. Use the feedback as one input and apply your own judgement.</p>

        <h2>6. Availability</h2>
        <p>The service is provided as it is and as available. We may change, limit or stop it at any time. Keep your own copy of anything important, for example by downloading reports.</p>

        <h2>7. Ending your account</h2>
        <p>You can delete your account at any time from your profile. We may suspend accounts that break these terms.</p>

        <h2>8. Limitation of liability</h2>
        <p>To the extent the law allows, we are not liable for any indirect or consequential loss arising from your use of ResumeAI, including loss of data or of employment opportunities. Nothing in these terms limits rights you have that cannot be limited by law.</p>

        <h2>9. Governing law</h2>
        <p>These terms are governed by the laws of ${UI.esc(SITE.law)}.</p>

        <h2>10. Changes</h2>
        <p>We may update these terms. The date at the top shows when they last changed. Continuing to use ResumeAI after a change means you accept the updated terms.</p>

        <h2>11. Contact</h2>
        <p>For questions about these terms, ${this.contactLine()}.</p>
      </article>
    </div>`);
  },

  notFound() {
    const body = `
      <div class="center-msg">
        <h1>That page doesn’t exist</h1>
        <p class="muted">The link may be old, or there may be a typo in the address.</p>
        <a class="btn btn-ink" href="#${App.user ? 'overview' : 'home'}">Go to ${App.user ? 'my account' : 'the home page'}</a>
      </div>`;
    return App.user ? this.appShell('', body) : this.publicShell('', body);
  }
});
