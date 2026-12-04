/* ResumeAI: sign in, create account, reset password */

Object.assign(Pages, {

  authShell(body) {
    return `
    ${this.notice()}
    <div class="auth">
      <main class="auth-main" id="main" tabindex="-1">
        <a class="logo" href="#home">${ICON.logo}<span>ResumeAI</span></a>
        <div class="auth-form">${body}</div>
        <p class="tiny muted"><a class="link" href="#privacy" style="color:inherit">Privacy</a> · <a class="link" href="#terms" style="color:inherit">Terms</a> · <a class="link" href="#contact" style="color:inherit">Contact</a></p>
      </main>
      <aside class="auth-aside" aria-hidden="true">
        ${this.samplePaper()}
        <p class="caption">Every report points at specific lines in your resume and says what to change, starting with the changes that matter most.</p>
      </aside>
    </div>`;
  },

  offlineNote() {
    return App.config?.offline
      ? `<div class="alert alert-err show">The server can’t be reached right now, so signing in won’t work. Please try again in a few minutes.</div>`
      : '';
  },

  socialBlock() {
    const cfg = App.config || {};
    const buttons = [];
    if (cfg.google_client_id) buttons.push(`<div id="g-btn" class="g-btn"></div>`);
    if (cfg.apple_client_id) buttons.push(`<button type="button" class="btn btn-apple" id="apple-btn">${ICON.apple}<span>Continue with Apple</span></button>`);
    const missing = [!cfg.google_client_id && 'GOOGLE_CLIENT_ID', !cfg.apple_client_id && 'APPLE_CLIENT_ID'].filter(Boolean);
    const dev = cfg.debug && missing.length
      ? `<p class="dev-note">Only shown while <code>DEBUG</code> is on: the ${missing.length === 2 ? 'Google and Apple buttons appear' : missing[0].startsWith('G') ? 'Google button appears' : 'Apple button appears'} once ${missing.map(m => `<code>${m}</code>`).join(' and ')} ${missing.length === 2 ? 'are' : 'is'} set in <code>backend/.env</code>. See the README.</p>`
      : '';
    if (!buttons.length) return dev ? dev + '<div style="height:18px"></div>' : '';
    return `<div class="social">${buttons.join('')}</div>${dev}<div class="divider">or with your email</div>`;
  },

  // ── Sign in ─────────────────────────────────────────────
  login() {
    return this.authShell(`
      <h1>Sign in</h1>
      <p class="sub">Good to see you again.</p>
      ${this.offlineNote()}
      ${this.socialBlock()}
      <div class="alert" id="a-msg"></div>

      <form id="pw-form" novalidate>
        <div class="field">
          <label class="label" for="l-email">Email</label>
          <input class="input" id="l-email" type="email" autocomplete="email" inputmode="email" required>
        </div>
        <div class="field">
          <div class="row-between" style="margin-bottom:6px">
            <label class="label" for="l-pass" style="margin:0">Password</label>
            <a class="text-btn" href="#forgot" id="to-forgot">Forgot password?</a>
          </div>
          <div class="pw">
            <input class="input" id="l-pass" type="password" autocomplete="current-password" required>
            <button type="button" class="pw-toggle" onclick="UI.pwToggle(this)" aria-label="Show password">Show</button>
          </div>
        </div>
        <button class="btn btn-ink btn-block" type="submit" id="l-go">Sign in</button>
      </form>

      <form id="code-form" novalidate hidden>
        <div id="c-step1">
          <div class="field">
            <label class="label" for="c-email">Email</label>
            <input class="input" id="c-email" type="email" autocomplete="email" inputmode="email">
            <p class="help">We’ll email you a 6-digit code. No password needed.</p>
          </div>
          <button class="btn btn-ink btn-block" type="submit" id="c-send">Email me a code</button>
        </div>
        <div id="c-step2" hidden>
          <p class="small" style="margin-bottom:14px">We sent a code to <strong id="c-to"></strong>. It works for 10 minutes. Check spam if you don’t see it.</p>
          <div class="field">
            <label class="label" for="c-code">6-digit code</label>
            <input class="input code-input" id="c-code" inputmode="numeric" autocomplete="one-time-code" maxlength="6">
          </div>
          <button class="btn btn-ink btn-block" type="button" id="c-verify">Sign in</button>
          <div class="row-between" style="margin-top:12px">
            <button type="button" class="text-btn" id="c-resend">Send a new code</button>
            <button type="button" class="text-btn" id="c-back">Use a different email</button>
          </div>
        </div>
      </form>

      <p class="auth-alt"><button type="button" class="text-btn" id="mode-switch">Email me a sign-in code instead</button></p>
      <p class="auth-alt">New to ResumeAI? <a class="link" href="#signup">Create an account</a></p>`);
  },

  bind_login() {
    const $ = UI.$;
    let mode = 'password';
    let codeEmail = '';

    $('mode-switch').addEventListener('click', () => {
      mode = mode === 'password' ? 'code' : 'password';
      $('pw-form').hidden = mode !== 'password';
      $('code-form').hidden = mode !== 'code';
      $('mode-switch').textContent = mode === 'password' ? 'Email me a sign-in code instead' : 'Sign in with a password instead';
      UI.msg('a-msg', '');
      const email = (mode === 'code' ? $('l-email') : $('c-email')).value;
      (mode === 'code' ? $('c-email') : $('l-email')).value = email;
      (mode === 'code' ? $('c-email') : $('l-email')).focus();
    });

    $('to-forgot').addEventListener('click', () => {
      try { sessionStorage.setItem('ru_email', $('l-email').value.trim()); } catch {}
    });

    $('pw-form').addEventListener('submit', async e => {
      e.preventDefault();
      UI.msg('a-msg', '');
      const email = $('l-email').value.trim(), password = $('l-pass').value;
      UI.markInvalid(['l-email', 'l-pass'], [!UI.validEmail(email) && 'l-email', !password && 'l-pass'].filter(Boolean));
      if (!UI.validEmail(email)) return UI.msg('a-msg', 'Enter the email address you signed up with.');
      if (!password) return UI.msg('a-msg', 'Enter your password.');
      UI.busy($('l-go'), true, 'Signing in…');
      try { await Auth.login(email, password); }
      catch (err) { UI.msg('a-msg', err.message); UI.busy($('l-go'), false); }
    });

    const send = async () => {
      UI.msg('a-msg', '');
      const email = $('c-email').value.trim();
      if (!UI.validEmail(email)) return UI.msg('a-msg', 'Enter a valid email address.');
      UI.busy($('c-send'), true, 'Sending…');
      try {
        await Auth.requestCode(email);
        codeEmail = email;
        $('c-to').textContent = email;
        $('c-step1').hidden = true; $('c-step2').hidden = false;
        $('c-code').value = ''; $('c-code').focus();
        UI.cooldown($('c-resend'));
      } catch (err) { UI.msg('a-msg', err.message); }
      finally { UI.busy($('c-send'), false); }
    };
    const verify = async () => {
      UI.msg('a-msg', '');
      const code = $('c-code').value.replace(/\D/g, '');
      if (code.length !== 6) return UI.msg('a-msg', 'Enter the 6-digit code from the email.');
      UI.busy($('c-verify'), true, 'Checking…');
      try { await Auth.verifyCode(codeEmail, code); }
      catch (err) { UI.msg('a-msg', err.message); UI.busy($('c-verify'), false); }
    };
    $('code-form').addEventListener('submit', e => { e.preventDefault(); $('c-step2').hidden ? send() : verify(); });
    $('c-verify').addEventListener('click', verify);
    this.codeInput($('c-code'), verify);
    $('c-resend').addEventListener('click', async () => {
      UI.msg('a-msg', '');
      try { await Auth.requestCode(codeEmail); UI.toast('A new code is on its way.'); UI.cooldown($('c-resend')); }
      catch (err) { UI.msg('a-msg', err.message); }
    });
    $('c-back').addEventListener('click', () => { $('c-step2').hidden = true; $('c-step1').hidden = false; UI.msg('a-msg', ''); $('c-email').focus(); });

    this.bindSocial('signin_with');
  },

  // ── Create account ──────────────────────────────────────
  signup() {
    if (App.config && App.config.signups_open === false) {
      return this.authShell(`
        <h1>New accounts are paused</h1>
        <p class="sub">We’re not taking new sign-ups at the moment. Please check back soon.</p>
        <p class="auth-alt">Already have an account? <a class="link" href="#login">Sign in</a></p>`);
    }
    return this.authShell(`
      <div id="s-step1">
        <h1>Create your account</h1>
        <p class="sub">Free. Your first report takes about a minute.</p>
        ${this.offlineNote()}
        ${this.socialBlock()}
        <div class="alert" id="s-msg"></div>
        <form id="s-form" novalidate>
          <div class="field">
            <label class="label" for="s-name">Full name</label>
            <input class="input" id="s-name" autocomplete="name" required>
          </div>
          <div class="field">
            <label class="label" for="s-email">Email</label>
            <input class="input" id="s-email" type="email" autocomplete="email" inputmode="email" required>
          </div>
          <div class="field">
            <label class="label" for="s-pass">Password</label>
            <div class="pw">
              <input class="input" id="s-pass" type="password" autocomplete="new-password" minlength="8" required aria-describedby="s-pass-help">
              <button type="button" class="pw-toggle" onclick="UI.pwToggle(this)" aria-label="Show password">Show</button>
            </div>
            <p class="help" id="s-pass-help">At least 8 characters. Not just numbers, and not a common password.</p>
          </div>
          <button class="btn btn-ink btn-block" type="submit" id="s-go">Create account</button>
        </form>
        <p class="auth-legal">By creating an account you agree to the <a class="link" href="#terms">Terms</a> and <a class="link" href="#privacy">Privacy Policy</a>.</p>
        <p class="auth-alt">Already have an account? <a class="link" href="#login">Sign in</a></p>
      </div>

      <div id="s-step2" hidden>
        <h1>Check your inbox</h1>
        <p class="sub">We sent a 6-digit code to <strong id="s-to"></strong>. Enter it to confirm your email and finish.</p>
        <div class="alert" id="s-msg2"></div>
        <div class="field">
          <label class="label" for="s-code">6-digit code</label>
          <input class="input code-input" id="s-code" inputmode="numeric" autocomplete="one-time-code" maxlength="6">
          <p class="help">The code works for 10 minutes. Check your spam folder if it isn’t there.</p>
        </div>
        <button class="btn btn-ink btn-block" type="button" id="s-verify">Confirm and continue</button>
        <div class="row-between" style="margin-top:12px">
          <button type="button" class="text-btn" id="s-resend">Send a new code</button>
          <button type="button" class="text-btn" id="s-back">Change my details</button>
        </div>
      </div>`);
  },

  bind_signup() {
    const $ = UI.$;
    if (!$('s-form')) return;
    let details = null;

    const submit = async () => {
      UI.msg('s-msg', '');
      const name = $('s-name').value.trim(), email = $('s-email').value.trim(), password = $('s-pass').value;
      const bad = [!name && 's-name', !UI.validEmail(email) && 's-email', password.length < 8 && 's-pass'].filter(Boolean);
      UI.markInvalid(['s-name', 's-email', 's-pass'], bad);
      if (!name) return UI.msg('s-msg', 'Please enter your name.');
      if (!UI.validEmail(email)) return UI.msg('s-msg', 'Enter a valid email address.');
      if (password.length < 8) return UI.msg('s-msg', 'Your password needs at least 8 characters.');
      UI.busy($('s-go'), true, 'Creating account…');
      try {
        await Auth.register(name, email, password);
        details = { name, email, password };
        $('s-to').textContent = email;
        $('s-step1').hidden = true; $('s-step2').hidden = false;
        $('s-code').focus();
        UI.cooldown($('s-resend'));
      } catch (err) {
        if (err.field === 'password') UI.markInvalid(['s-pass'], ['s-pass']);
        UI.msg('s-msg', err.message);
      } finally { UI.busy($('s-go'), false); }
    };
    const verify = async () => {
      UI.msg('s-msg2', '');
      const code = $('s-code').value.replace(/\D/g, '');
      if (code.length !== 6) return UI.msg('s-msg2', 'Enter the 6-digit code from the email.');
      UI.busy($('s-verify'), true, 'Confirming…');
      try { await Auth.confirmSignup(details.email, code); }
      catch (err) { UI.msg('s-msg2', err.message); UI.busy($('s-verify'), false); }
    };

    $('s-form').addEventListener('submit', e => { e.preventDefault(); submit(); });
    $('s-verify').addEventListener('click', verify);
    this.codeInput($('s-code'), verify);
    $('s-resend').addEventListener('click', async () => {
      UI.msg('s-msg2', '');
      try { await Auth.register(details.name, details.email, details.password); UI.toast('A new code is on its way.'); UI.cooldown($('s-resend')); }
      catch (err) { UI.msg('s-msg2', err.message); }
    });
    $('s-back').addEventListener('click', () => { $('s-step2').hidden = true; $('s-step1').hidden = false; });

    this.bindSocial('signup_with');
  },

  // ── Forgot password ─────────────────────────────────────
  forgot() {
    return this.authShell(`
      <h1>Reset your password</h1>
      <p class="sub" id="f-sub">Enter the email on your account and we’ll send you a code.</p>
      ${this.offlineNote()}
      <div class="alert" id="f-msg"></div>
      <form id="f-form" novalidate>
        <div id="f-step1">
          <div class="field">
            <label class="label" for="f-email">Email</label>
            <input class="input" id="f-email" type="email" autocomplete="email" inputmode="email">
          </div>
          <button class="btn btn-ink btn-block" type="submit" id="f-send">Send reset code</button>
        </div>
        <div id="f-step2" hidden>
          <div class="field">
            <label class="label" for="f-code">6-digit code</label>
            <input class="input code-input" id="f-code" inputmode="numeric" autocomplete="one-time-code" maxlength="6">
          </div>
          <div class="field">
            <label class="label" for="f-pass">New password</label>
            <div class="pw">
              <input class="input" id="f-pass" type="password" autocomplete="new-password" minlength="8">
              <button type="button" class="pw-toggle" onclick="UI.pwToggle(this)" aria-label="Show password">Show</button>
            </div>
            <p class="help">At least 8 characters. Signing in elsewhere will stop working until you use the new password.</p>
          </div>
          <button class="btn btn-ink btn-block" type="submit" id="f-save">Save password and sign in</button>
          <div class="row-between" style="margin-top:12px">
            <button type="button" class="text-btn" id="f-resend">Send a new code</button>
            <button type="button" class="text-btn" id="f-back">Use a different email</button>
          </div>
        </div>
      </form>
      <p class="auth-alt"><a class="link" href="#login">Back to sign in</a></p>`);
  },

  bind_forgot() {
    const $ = UI.$;
    let email = '';
    try { $('f-email').value = sessionStorage.getItem('ru_email') || ''; sessionStorage.removeItem('ru_email'); } catch {}

    const send = async (btn) => {
      UI.msg('f-msg', '');
      const value = $('f-email').value.trim();
      if (!UI.validEmail(value)) return UI.msg('f-msg', 'Enter a valid email address.');
      UI.busy(btn, true, 'Sending…');
      try {
        await Auth.forgot(value);
        email = value;
        $('f-sub').innerHTML = `If <strong>${UI.esc(email)}</strong> has an account, a code is on its way. Enter it with your new password.`;
        $('f-step1').hidden = true; $('f-step2').hidden = false;
        $('f-code').focus();
        UI.cooldown($('f-resend'));
      } catch (err) { UI.msg('f-msg', err.message); }
      finally { UI.busy(btn, false); }
    };
    const save = async () => {
      UI.msg('f-msg', '');
      const code = $('f-code').value.replace(/\D/g, ''), password = $('f-pass').value;
      if (code.length !== 6) return UI.msg('f-msg', 'Enter the 6-digit code from the email.');
      if (password.length < 8) return UI.msg('f-msg', 'Your new password needs at least 8 characters.');
      UI.busy($('f-save'), true, 'Saving…');
      try { await Auth.reset(email, code, password); }
      catch (err) { UI.msg('f-msg', err.message); UI.busy($('f-save'), false); }
    };

    $('f-form').addEventListener('submit', e => { e.preventDefault(); $('f-step2').hidden ? send($('f-send')) : save(); });
    $('f-code').addEventListener('input', e => { e.target.value = e.target.value.replace(/\D/g, '').slice(0, 6); });
    $('f-resend').addEventListener('click', async () => {
      try { await Auth.forgot(email); UI.toast('A new code is on its way.'); UI.cooldown($('f-resend')); }
      catch (err) { UI.msg('f-msg', err.message); }
    });
    $('f-back').addEventListener('click', () => { $('f-step2').hidden = true; $('f-step1').hidden = false; $('f-sub').textContent = 'Enter the email on your account and we’ll send you a code.'; });
  },

  // ── Shared ──────────────────────────────────────────────
  codeInput(input, onComplete) {
    input.addEventListener('input', e => {
      e.target.value = e.target.value.replace(/\D/g, '').slice(0, 6);
      if (e.target.value.length === 6) onComplete();
    });
    input.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); onComplete(); } });
  },

  async bindSocial(text) {
    const cfg = App.config || {};
    const errBox = UI.$('a-msg') ? 'a-msg' : 's-msg';
    const gBox = UI.$('g-btn');
    if (cfg.google_client_id && gBox) {
      try {
        await Scripts.load('https://accounts.google.com/gsi/client');
        if (!window.__gsiReady) {
          google.accounts.id.initialize({
            client_id: cfg.google_client_id,
            callback: async (resp) => {
              const box = UI.$('a-msg') ? 'a-msg' : 's-msg';
              UI.msg(box, '');
              try { await Auth.google(resp.credential); }
              catch (err) { UI.msg(box, err.message); }
            }
          });
          window.__gsiReady = true;
        }
        const dark = matchMedia('(prefers-color-scheme: dark)').matches;
        google.accounts.id.renderButton(gBox, {
          theme: dark ? 'filled_black' : 'outline', size: 'large', text, shape: 'rectangular',
          logo_alignment: 'left', width: Math.max(200, Math.min(400, gBox.clientWidth || 400))
        });
      } catch {
        gBox.innerHTML = `<p class="help">Google sign-in could not load. Check your connection, or use your email below.</p>`;
      }
    }

    const aBtn = UI.$('apple-btn');
    if (cfg.apple_client_id && aBtn) {
      aBtn.addEventListener('click', async () => {
        UI.msg(errBox, '');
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
          UI.msg(errBox, e?.message || 'Apple sign-in did not finish. Please try again.');
        }
      });
    }
  }
});
