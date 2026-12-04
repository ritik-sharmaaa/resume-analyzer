/* ResumeAI: signed-in pages */

const PARTS = [
  ['keywords', 'Keywords', '30%'],
  ['experience', 'Experience', '25%'],
  ['skills', 'Skills', '25%'],
  ['formatting', 'Formatting', '20%']
];

Object.assign(Pages, {

  firstName() { return (App.user?.name || '').split(' ')[0]; },

  scoreCell(r) {
    const level = UI.level(r.score);
    return `<span class="score-cell"><span class="score-num ${level}">${Number(r.score)}</span><span class="minibar" aria-hidden="true"><i style="width:${Number(r.score)}%"></i></span></span>`;
  },

  // ── Overview ────────────────────────────────────────────
  async overview() {
    const reports = await Reports.all();
    const u = App.user;
    const name = this.firstName();

    if (!reports.length) {
      return this.appShell('overview', `
        <div class="page-head"><div><h1>${name ? `Welcome, ${UI.esc(name)}` : 'Welcome'}</h1><p>Let’s look at your resume.</p></div></div>
        <div class="overview">
          <section class="panel empty-first">
            <h2>Start with your current resume</h2>
            <p class="muted" style="margin-bottom:22px;max-width:34rem">Upload the version you’re sending out now, even if you plan to change it. Your first score gives you something to measure edits against.</p>
            <a class="btn btn-ink btn-lg" href="#analyze">Upload my resume</a>
          </section>
          <section class="panel">
            <div class="panel-h"><h2>Before you upload</h2></div>
            <ul class="tips">
              <li>Export from Word or Google Docs so the text is selectable.</li>
              <li>Have the job post open. Pasting it gives sharper keyword feedback.</li>
              ${u?.target_role ? '' : '<li><a class="link" href="#profile">Add your target role</a> to your profile so every report is judged against it.</li>'}
            </ul>
          </section>
        </div>`);
    }

    const [latest, previous] = reports;
    const diff = previous ? latest.score - previous.score : null;
    const full = await Reports.get(latest.id).catch(() => null);
    const topFixes = (full?.improvements || []).slice(0, 3);
    const best = Math.max(...reports.map(r => r.score));

    const deltaLine = diff === null ? '<p class="delta muted">Your first report</p>'
      : diff === 0 ? '<p class="delta muted">Same as the one before</p>'
      : `<p class="delta ${diff > 0 ? 'up' : 'down'}">${diff > 0 ? '▲' : '▼'} ${Math.abs(diff)} from the one before</p>`;

    return this.appShell('overview', `
      <div class="page-head">
        <div>
          <h1>${name ? `Hi, ${UI.esc(name)}` : 'Overview'}</h1>
          <p>${reports.length} report${reports.length > 1 ? 's' : ''} so far. Your best score is ${best}.</p>
        </div>
        <a class="btn btn-ink" href="#analyze">New analysis</a>
      </div>

      ${u?.target_role ? '' : `
      <div class="nudge"><span>Add the role you’re applying for, so feedback is judged against it.</span><a class="btn btn-line btn-sm" href="#profile">Add target role</a></div>`}

      <div class="overview">
        <section class="panel" aria-labelledby="latest-h">
          <div class="panel-h">
            <h2 id="latest-h">Latest report</h2>
            <span class="tiny muted">${UI.esc(latest.filename)} · ${UI.ago(latest.created_at)}</span>
          </div>
          <div class="latest">
            <div>
              <div class="big-score">${Number(latest.score)}<small>/100</small></div>
              ${deltaLine}
            </div>
            <div>
              ${topFixes.length ? `
              <p class="small muted" style="margin-bottom:4px">Fix these first</p>
              <ol class="mini-fixes">
                ${topFixes.map((f, i) => `<li><span class="n">${i + 1}</span><span>${UI.esc(f.issue)}</span></li>`).join('')}
              </ol>` : '<p class="muted small">No changes were suggested for this resume.</p>'}
              <a class="btn btn-line btn-sm" href="#report/${Number(latest.id)}" style="margin-top:12px">Open the full report</a>
            </div>
          </div>
        </section>

        <section class="panel" aria-labelledby="trend-h">
          <div class="panel-h"><h2 id="trend-h">Score over time</h2><span class="tiny muted">last ${Math.min(reports.length, 12)}</span></div>
          ${reports.length > 1 ? this.trendChart(reports.slice(0, 12).reverse()) : '<p class="muted small">Run another analysis after you edit your resume, and your scores will be charted here.</p>'}
        </section>
      </div>

      <section class="panel" style="margin-top:20px" aria-labelledby="recent-h">
        <div class="panel-h"><h2 id="recent-h">Recent reports</h2><a class="link small" href="#history">See all</a></div>
        ${this.reportTable(reports.slice(0, 5), false)}
      </section>`);
  },

  trendChart(points) {
    const W = 360, H = 140, L = 26, R = 10, T = 10, B = 22;
    const x = i => L + (points.length === 1 ? 0 : i * (W - L - R) / (points.length - 1));
    const y = v => T + (100 - v) * (H - T - B) / 100;
    const path = points.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.score).toFixed(1)}`).join(' ');
    const label = points.map(p => `${UI.date(p.created_at)}: ${p.score}`).join(', ');
    return `
    <svg class="trend" viewBox="0 0 ${W} ${H}" role="img" aria-label="Scores over time. ${UI.esc(label)}" preserveAspectRatio="none">
      <rect class="band-good" x="${L}" y="${y(100)}" width="${W - L - R}" height="${y(75) - y(100)}"/>
      ${[0, 45, 75, 100].map(v => `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/><text x="${L - 6}" y="${y(v) + 3}" text-anchor="end">${v}</text>`).join('')}
      <path class="line" d="${path}"/>
      ${points.map((p, i) => `<circle class="dot" cx="${x(i).toFixed(1)}" cy="${y(p.score).toFixed(1)}" r="3.5"><title>${UI.esc(UI.date(p.created_at))}: ${p.score}</title></circle>`).join('')}
    </svg>
    <p class="tiny muted">Shaded band: 75 and above.</p>`;
  },

  reportTable(reports, withActions = true) {
    return `
    <table class="table stack">
      <thead><tr><th>File</th><th>Target role</th><th>Score</th><th>Date</th>${withActions ? '<th class="r"><span class="sr-only">Actions</span></th>' : ''}</tr></thead>
      <tbody>
        ${reports.map(r => `
        <tr data-row="${Number(r.id)}" data-search="${UI.esc((r.filename + ' ' + (r.target_role || '')).toLowerCase())}">
          <td><a class="file" href="#report/${Number(r.id)}">${UI.esc(r.filename)}</a>${r.engine === 'basic' ? ' <span class="tag" title="Made with the built-in checks only">Basic</span>' : ''}</td>
          <td data-label="Role" class="muted">${UI.esc(r.target_role || '–')}</td>
          <td data-label="Score">${this.scoreCell(r)}</td>
          <td data-label="Date" class="muted num">${UI.date(r.created_at)}</td>
          ${withActions ? `<td class="r"><button class="btn btn-quiet btn-sm" data-del="${Number(r.id)}">Delete</button></td>` : ''}
        </tr>`).join('')}
      </tbody>
    </table>`;
  },

  // ── New analysis ────────────────────────────────────────
  analyze() {
    const u = App.user || {};
    return this.appShell('analyze', `
      <div class="page-head"><div><h1>New analysis</h1><p>Upload the resume you want feedback on.</p></div></div>
      <div class="analyze">
        <section class="panel">
          <form id="an-form" novalidate>
            <div class="alert" id="an-msg"></div>
            <div class="drop" id="drop">
              <input type="file" id="an-file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" aria-label="Choose your resume (PDF or Word)">
              ${ICON.upload}
              <strong>Choose a file, or drop it here</strong>
              <span>PDF or Word (.docx), up to 10 MB</span>
            </div>
            <div class="picked" id="picked">
              <span class="file-ico" id="picked-type">PDF</span>
              <span class="meta"><strong id="picked-name"></strong><span id="picked-size"></span></span>
              <button type="button" class="btn btn-quiet btn-sm" id="picked-x">Remove</button>
            </div>

            <div class="field" style="margin-top:22px">
              <label class="label" for="an-role">Target role <span class="opt">(recommended)</span></label>
              <input class="input" id="an-role" maxlength="120" placeholder="e.g. Data Analyst, Frontend Developer" value="${UI.esc(u.target_role || '')}">
              <p class="help">Keywords and skills are judged against this role.${u.target_role ? '' : ' <a class="link" href="#profile">Save a default in your profile.</a>'}</p>
            </div>

            <div class="toggle-row">
              <button type="button" class="text-btn" id="jd-toggle" aria-expanded="false" aria-controls="jd-wrap">+ Compare against a job post</button>
            </div>
            <div class="field" id="jd-wrap" hidden>
              <label class="label" for="an-jd">Job post <span class="opt">(optional)</span></label>
              <textarea class="textarea" id="an-jd" rows="7" maxlength="8000" placeholder="Paste the job description: responsibilities, requirements, nice-to-haves."></textarea>
              <p class="help">You’ll see which of its key terms your resume already covers and which are missing.</p>
            </div>

            <button class="btn btn-ink btn-lg btn-block" type="submit" id="an-go">Analyze resume</button>
          </form>
          <div class="working" id="working" role="status" aria-live="polite">
            <p><strong>Reading your resume…</strong></p>
            <div class="track"><i></i></div>
            <p class="small muted" id="working-time">This usually takes 15 to 40 seconds. Please keep this page open.</p>
          </div>
        </section>

        <aside class="panel">
          <div class="panel-h"><h2>Good to know</h2></div>
          <ul class="aside-list">
            <li><strong>Text must be selectable.</strong> A scanned photo of a resume can’t be read. Export from Word or Google Docs instead.</li>
            <li><strong>One column reads best.</strong> Tables, text boxes and icons can scramble the order an ATS reads your resume in.</li>
            <li><strong>Leave out ID numbers.</strong> Aadhaar, PAN, passport and bank details don’t belong on a resume.</li>
            <li><strong>What we keep.</strong> The text from your file, so you can check it again later. Not the file itself. Delete the report and the text goes too.</li>
          </ul>
        </aside>
      </div>`);
  },

  bind_analyze() {
    const $ = UI.$;
    let file = null;

    const pick = f => {
      UI.msg('an-msg', '');
      const name = (f.name || '').toLowerCase();
      if (!name.endsWith('.pdf') && !name.endsWith('.docx')) {
        file = null;
        return UI.msg('an-msg', name.endsWith('.doc') ? 'Old .doc files can’t be read. Save it as .docx or export a PDF.' : 'Choose a PDF or Word (.docx) file.');
      }
      if (f.size > 10 * 1024 * 1024) { file = null; return UI.msg('an-msg', 'This file is larger than 10 MB.'); }
      file = f;
      $('picked-name').textContent = f.name;
      $('picked-size').textContent = UI.kb(f.size);
      $('picked-type').textContent = name.endsWith('.pdf') ? 'PDF' : 'DOCX';
      $('picked').classList.add('show');
      $('drop').hidden = true;
    };

    $('an-file').addEventListener('change', e => e.target.files[0] && pick(e.target.files[0]));
    const drop = $('drop');
    drop.addEventListener('dragover', e => { e.preventDefault(); drop.classList.add('over'); });
    drop.addEventListener('dragleave', () => drop.classList.remove('over'));
    drop.addEventListener('drop', e => { e.preventDefault(); drop.classList.remove('over'); e.dataTransfer.files[0] && pick(e.dataTransfer.files[0]); });
    $('picked-x').addEventListener('click', () => {
      file = null; $('an-file').value = '';
      $('picked').classList.remove('show'); $('drop').hidden = false;
    });
    $('jd-toggle').addEventListener('click', e => {
      const wrap = $('jd-wrap'); wrap.hidden = !wrap.hidden;
      e.currentTarget.setAttribute('aria-expanded', String(!wrap.hidden));
      e.currentTarget.textContent = wrap.hidden ? '+ Compare against a job post' : '– Don’t compare against a job post';
      if (!wrap.hidden) $('an-jd').focus(); else $('an-jd').value = '';
    });

    $('an-form').addEventListener('submit', async e => {
      e.preventDefault();
      UI.msg('an-msg', '');
      if (!file) return UI.msg('an-msg', 'Choose your resume first.');
      $('an-form').hidden = true;
      $('working').classList.add('show');
      const started = Date.now();
      const timer = setInterval(() => {
        const el = $('working-time');
        if (!el) return clearInterval(timer);
        const s = Math.round((Date.now() - started) / 1000);
        el.textContent = s < 45 ? `${s} seconds. This usually takes 15 to 40 seconds.` : `${s} seconds. Still working, thanks for waiting.`;
      }, 1000);
      try {
        const report = await Reports.analyze(file, $('an-role').value.trim(), $('an-jd').value.trim());
        clearInterval(timer);
        UI.toast(`Done. Your score is ${report.score}.`);
        App.go(`report/${report.id}`);
      } catch (err) {
        clearInterval(timer);
        $('working').classList.remove('show');
        $('an-form').hidden = false;
        UI.msg('an-msg', err.message);
        UI.$('an-msg').scrollIntoView({ block: 'center', behavior: 'smooth' });
      }
    });
  },

  // ── Report ──────────────────────────────────────────────
  async report(id) {
    if (!id) {
      const list = await Reports.all();
      if (!list.length) return this.appShell('', `
        <div class="center-msg"><h1>No reports yet</h1><p class="muted">Analyze a resume to see your score and what to change.</p><a class="btn btn-ink" href="#analyze">Analyze a resume</a></div>`);
      id = list[0].id;
    }
    const r = await Reports.get(id).catch(e => { if (e.status === 404) return null; throw e; });
    this.current = r;
    if (!r) return this.appShell('', `
      <div class="center-msg"><h1>Report not found</h1><p class="muted">It may have been deleted.</p><a class="btn btn-ink" href="#history">See all reports</a></div>`);

    const score = Number(r.score) || 0;
    const level = UI.level(score);
    const list = a => Array.isArray(a) ? a : [];
    const fixes = list(r.improvements);
    const checks = list(r.checks);
    const kw = checks.find(c => c.id === 'job_keywords');
    const problems = checks.filter(c => c.status !== 'pass').length;
    const engine = r.engine === 'basic'
      ? 'Built-in checks only. The AI review was unavailable when this ran. Check again for full feedback.'
      : 'Rule-based checks plus an AI review by Google Gemini.';
    const stIcon = { pass: ICON.check, warn: ICON.warn, fail: ICON.cross };
    const stWord = { pass: 'Pass', warn: 'Worth a look', fail: 'Needs fixing' };

    return this.appShell('history', `
      <p class="crumbs"><a href="#history">History</a> / Report</p>
      <div class="page-head">
        <div style="min-width:0">
          <h1 style="overflow-wrap:anywhere">${UI.esc(r.filename)}</h1>
          <p>${UI.date(r.created_at, true)}${r.target_role ? ` · for <strong style="color:var(--ink);font-weight:500">${UI.esc(r.target_role)}</strong>` : ''}${r.job_description ? ' · compared with a job post' : ''}</p>
        </div>
        <div class="actions">
          ${r.resume_id ? '<button class="btn btn-line btn-sm" id="rr-open">Check again</button>' : ''}
          <button class="btn btn-line btn-sm" id="dl-btn">Download</button>
          <button class="btn btn-line btn-sm" onclick="window.print()">Print</button>
          <button class="btn btn-quiet btn-sm" id="del-btn">Delete</button>
        </div>
      </div>

      ${r.resume_id ? `
      <section class="panel rerun no-print" id="rerun">
        <div class="panel-h"><h2>Check this resume again</h2><p>Uses the text already saved from ${UI.esc(r.filename)}. Change the role or paste a different job post.</p></div>
        <div class="alert" id="rr-msg"></div>
        <div class="field"><label class="label" for="rr-role">Target role</label><input class="input" id="rr-role" maxlength="120" value="${UI.esc(r.target_role || App.user?.target_role || '')}"></div>
        <div class="field"><label class="label" for="rr-jd">Job post <span class="opt">(optional)</span></label><textarea class="textarea" id="rr-jd" rows="6" maxlength="8000">${UI.esc(r.job_description || '')}</textarea></div>
        <div class="form-foot"><button class="btn btn-ink" id="rr-go">Run the check</button><button class="btn btn-quiet" id="rr-cancel">Cancel</button></div>
      </section>` : ''}

      <section class="panel" aria-labelledby="score-h">
        <h2 id="score-h" class="sr-only">Score</h2>
        <div class="score-panel">
          <div class="score-main">
            <div class="big-score">${score}<small>/100</small></div>
            <p class="level-word ${level}">${UI.levelWord(level)}</p>
            <div class="meter" aria-hidden="true"><i style="left:${score}%"></i></div>
            <div class="meter-scale" aria-hidden="true"><span style="left:0;transform:none">0</span><span style="left:45%">45</span><span style="left:75%">75</span><span style="right:0;left:auto;transform:none">100</span></div>
            <p class="engine-note">${engine}</p>
          </div>
          <div>
            <p class="summary">${UI.esc(r.summary || 'Analysis complete.')}</p>
            <div class="parts">
              ${PARTS.map(([k, label, w]) => {
                const v = Number(r.breakdown?.[k]) || 0;
                return `
                <div>
                  <div class="part-top"><span>${label}<em>${w}</em></span><span class="num">${v}</span></div>
                  <div class="part-bar" role="img" aria-label="${label}: ${v} out of 100"><i class="${UI.level(v)}" style="width:${v}%"></i></div>
                </div>`;
              }).join('')}
            </div>
          </div>
        </div>
      </section>

      <section class="panel" aria-labelledby="fix-h">
        <div class="panel-h"><h2 id="fix-h">What to change, in order</h2><span class="tiny muted">${fixes.length} change${fixes.length === 1 ? '' : 's'}</span></div>
        ${fixes.length ? `
        <ol class="fixes">
          ${fixes.map(f => {
            const tag = { high: 'tag-bad', medium: 'tag-warn', low: '' }[f.priority] ?? '';
            return `
            <li class="fix">
              <span class="fix-n" aria-hidden="true"></span>
              <div>
                <div class="fix-top"><span class="tag ${tag}">${UI.esc(f.priority)} impact</span><span class="fix-area">${UI.esc(f.area)}</span></div>
                <p class="fix-issue">${UI.esc(f.issue)}</p>
                <p class="fix-do"><b>Change:</b>${UI.esc(f.fix)}</p>
              </div>
            </li>`;
          }).join('')}
        </ol>` : '<p class="muted">No changes were suggested for this resume.</p>'}
      </section>

      ${checks.length ? `
      <section class="panel" aria-labelledby="chk-h">
        <div class="panel-h"><h2 id="chk-h">What an ATS parser sees</h2><span class="tiny muted">${problems ? `${problems} to look at` : 'All clear'}</span></div>
        <ul class="checks">
          ${checks.map(c => `
          <li>
            <span class="st ${UI.esc(c.status)}" role="img" aria-label="${stWord[c.status] || ''}">${stIcon[c.status] || ''}</span>
            <span class="lbl">${UI.esc(c.label)}</span>
            <span class="det">${UI.esc(c.detail)}</span>
          </li>`).join('')}
        </ul>
        ${kw ? `
        <div class="two" style="margin-top:18px">
          <div><p class="small muted" style="margin-bottom:8px">Job post terms you cover</p><div class="chips">${list(kw.matched).map(s => `<span class="chip">${UI.esc(s)}</span>`).join('') || '<span class="muted small">None yet</span>'}</div></div>
          <div><p class="small muted" style="margin-bottom:8px">Job post terms not found</p><div class="chips">${list(kw.missing).map(s => `<span class="chip chip-miss">${UI.esc(s)}</span>`).join('') || '<span class="muted small">None</span>'}</div></div>
        </div>` : ''}
      </section>` : ''}

      <div class="two" style="margin-top:20px">
        <section class="panel" aria-labelledby="sk-h">
          <div class="panel-h"><h2 id="sk-h">Skills</h2></div>
          <p class="small muted" style="margin-bottom:8px">Found in your resume</p>
          <div class="chips" style="margin-bottom:18px">${list(r.found_skills).map(s => `<span class="chip">${UI.esc(s)}</span>`).join('') || '<span class="muted small">None detected</span>'}</div>
          <p class="small muted" style="margin-bottom:8px">Worth adding, if you have them</p>
          <div class="chips">${list(r.missing_skills).map(s => `<span class="chip chip-miss">${UI.esc(s)}</span>`).join('') || '<span class="muted small">No major gaps found</span>'}</div>
        </section>
        <section class="panel" aria-labelledby="st-h">
          <div class="panel-h"><h2 id="st-h">What’s working</h2></div>
          ${list(r.strengths).length ? `<ul class="strengths">${list(r.strengths).map(s => `<li>${UI.esc(s)}</li>`).join('')}</ul>` : '<p class="muted small">Nothing specific was called out.</p>'}
        </section>
      </div>

      <p class="footnote">The score is an estimate. It is not produced by any employer’s applicant tracking system, and results can vary between runs. Only add skills and keywords that are true for you.</p>`);
  },

  bind_report() {
    const $ = UI.$;
    const r = this.current;
    if (!r) return;
    $('dl-btn')?.addEventListener('click', () => downloadReport(r));
    $('del-btn')?.addEventListener('click', async e => {
      const btn = e.currentTarget;
      if (btn.dataset.confirm !== '1') { btn.dataset.confirm = '1'; btn.textContent = 'Click again to delete'; btn.classList.add('btn-danger'); return; }
      UI.busy(btn, true, 'Deleting…');
      try { await Reports.del(r.id); UI.toast('Report deleted.'); App.go('history'); }
      catch (err) { UI.busy(btn, false); UI.toast(err.message); }
    });
    $('rr-open')?.addEventListener('click', () => { $('rerun').classList.add('show'); $('rr-role').focus(); });
    $('rr-cancel')?.addEventListener('click', () => $('rerun').classList.remove('show'));
    $('rr-go')?.addEventListener('click', async e => {
      UI.msg('rr-msg', '');
      UI.busy(e.currentTarget, true, 'Checking… this takes up to a minute');
      try {
        const next = await Reports.rerun(r.resume_id, $('rr-role').value.trim(), $('rr-jd').value.trim());
        UI.toast(`Done. The new score is ${next.score}.`);
        App.go(`report/${next.id}`);
      } catch (err) { UI.msg('rr-msg', err.message); UI.busy(e.currentTarget, false); }
    });
  },

  // ── History ─────────────────────────────────────────────
  async history() {
    const reports = await Reports.all();
    return this.appShell('history', `
      <div class="page-head">
        <div><h1>History</h1><p>${reports.length ? `${reports.length} report${reports.length > 1 ? 's' : ''}, newest first.` : 'Your reports will be listed here.'}</p></div>
        <a class="btn btn-ink" href="#analyze">New analysis</a>
      </div>
      ${reports.length ? `
      <section class="panel">
        <div class="field" style="max-width:320px">
          <label class="sr-only" for="h-search">Search reports</label>
          <input class="input search" id="h-search" type="search" placeholder="Search by file name or role">
        </div>
        ${this.reportTable(reports)}
        <p class="muted small" id="h-none" hidden>No reports match that search.</p>
      </section>` : `
      <section class="panel empty-first"><h2>Nothing here yet</h2><p class="muted" style="margin-bottom:18px">Upload a resume to get your first report.</p><a class="btn btn-ink" href="#analyze">Upload my resume</a></section>`}`);
  },

  bind_history() {
    UI.$('h-search')?.addEventListener('input', e => {
      const q = e.target.value.trim().toLowerCase();
      let shown = 0;
      document.querySelectorAll('tr[data-row]').forEach(tr => {
        const hit = !q || tr.dataset.search.includes(q);
        tr.hidden = !hit; if (hit) shown++;
      });
      UI.$('h-none').hidden = shown > 0;
    });
    document.querySelectorAll('[data-del]').forEach(btn => btn.addEventListener('click', async () => {
      if (btn.dataset.confirm !== '1') { btn.dataset.confirm = '1'; btn.textContent = 'Confirm'; btn.classList.add('btn-danger'); return; }
      UI.busy(btn, true, 'Deleting…');
      try { await Reports.del(btn.dataset.del); UI.toast('Report deleted.'); App.go('history'); }
      catch (err) { UI.busy(btn, false); UI.toast(err.message); }
    }));
  },

  // ── Profile ─────────────────────────────────────────────
  async profile() {
    const u = App.user = await API.get('/api/me');
    const [activity, reports] = await Promise.all([API.get('/api/me/activity').catch(() => []), Reports.all().catch(() => [])]);
    const levels = (App.config?.experience_levels || []);
    const connected = p => (u.providers || []).includes(p);
    const methodRow = (icon, title, status, action = '') => `
      <li><span class="m"><span class="m-ico">${icon}</span><span><strong>${title}</strong><span class="s">${status}</span></span></span>${action}</li>`;

    return this.appShell('profile', `
      <div class="who">
        <span class="avatar avatar-lg">${UI.esc(u.initials)}</span>
        <div><h1>${UI.esc(u.name || 'Your profile')}</h1><p>${UI.esc(u.email)} · member since ${UI.date(u.joined)}</p></div>
      </div>

      <div class="profile">
        <nav class="subnav" aria-label="Profile sections">
          <a href="#profile" data-jump="p-details">Details</a>
          <a href="#profile" data-jump="p-email">Email</a>
          <a href="#profile" data-jump="p-password">Password</a>
          <a href="#profile" data-jump="p-methods">Sign-in methods</a>
          <a href="#profile" data-jump="p-activity">Recent sign-ins</a>
          <a href="#profile" data-jump="p-delete">Delete account</a>
        </nav>

        <div>
          <section class="panel section" id="p-details" aria-labelledby="pd-h">
            <div class="panel-h"><h2 id="pd-h">Details</h2><p>Your target role and experience level are used in every analysis.</p></div>
            <form id="pd-form" novalidate>
              <div class="alert" id="pd-msg"></div>
              <div class="field-row">
                <div class="field"><label class="label" for="pd-name">Full name</label><input class="input" id="pd-name" autocomplete="name" maxlength="120" value="${UI.esc(u.name)}"></div>
                <div class="field"><label class="label" for="pd-headline">Current title <span class="opt">(optional)</span></label><input class="input" id="pd-headline" maxlength="120" placeholder="e.g. Final-year B.Tech student" value="${UI.esc(u.headline)}"></div>
              </div>
              <div class="field-row">
                <div class="field"><label class="label" for="pd-role">Target role</label><input class="input" id="pd-role" maxlength="120" placeholder="e.g. Data Analyst" value="${UI.esc(u.target_role)}"></div>
                <div class="field"><label class="label" for="pd-level">Experience</label>
                  <select class="select" id="pd-level">
                    <option value="">Choose one</option>
                    ${levels.map(([v, l]) => `<option value="${UI.esc(v)}" ${u.experience_level === v ? 'selected' : ''}>${UI.esc(l)}</option>`).join('')}
                  </select>
                </div>
              </div>
              <div class="field-row">
                <div class="field"><label class="label" for="pd-phone">Phone <span class="opt">(optional)</span></label><input class="input" id="pd-phone" type="tel" autocomplete="tel" maxlength="30" placeholder="+91 98765 43210" value="${UI.esc(u.phone)}"></div>
                <div class="field"><label class="label" for="pd-location">City <span class="opt">(optional)</span></label><input class="input" id="pd-location" autocomplete="address-level2" maxlength="120" value="${UI.esc(u.location)}"></div>
              </div>
              <div class="field-row">
                <div class="field"><label class="label" for="pd-linkedin">LinkedIn <span class="opt">(optional)</span></label><input class="input" id="pd-linkedin" inputmode="url" placeholder="linkedin.com/in/yourname" value="${UI.esc(u.linkedin_url)}"></div>
                <div class="field"><label class="label" for="pd-website">Website or portfolio <span class="opt">(optional)</span></label><input class="input" id="pd-website" inputmode="url" placeholder="github.com/yourname" value="${UI.esc(u.website_url)}"></div>
              </div>
              <div class="form-foot"><button class="btn btn-ink" type="submit" id="pd-save">Save details</button><span class="saved" id="pd-saved" hidden>Saved</span></div>
            </form>
          </section>

          <section class="panel section" id="p-email" aria-labelledby="pe-h">
            <div class="panel-h"><h2 id="pe-h">Email</h2><p>Where we send codes, and the address you sign in with.</p></div>
            <p style="margin-bottom:14px"><strong style="font-weight:500">${UI.esc(u.email)}</strong> ${u.email_verified ? '<span class="tag tag-good">Confirmed</span>' : '<span class="tag tag-warn">Not confirmed</span>'}</p>
            <button class="btn btn-line btn-sm" id="pe-open">Change email</button>
            <form id="pe-form" novalidate hidden style="margin-top:16px">
              <div class="alert" id="pe-msg"></div>
              <div id="pe-step1">
                <div class="field"><label class="label" for="pe-new">New email</label><input class="input" id="pe-new" type="email" autocomplete="email"></div>
                ${u.has_password ? `<div class="field"><label class="label" for="pe-pass">Current password</label><div class="pw"><input class="input" id="pe-pass" type="password" autocomplete="current-password"><button type="button" class="pw-toggle" onclick="UI.pwToggle(this)" aria-label="Show password">Show</button></div></div>` : ''}
                <div class="form-foot"><button class="btn btn-ink" type="submit" id="pe-send">Send a code to the new address</button><button type="button" class="btn btn-quiet" id="pe-cancel">Cancel</button></div>
              </div>
              <div id="pe-step2" hidden>
                <div class="field"><label class="label" for="pe-code">Code sent to <span id="pe-to"></span></label><input class="input code-input" id="pe-code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" style="max-width:220px"></div>
                <div class="form-foot"><button class="btn btn-ink" type="submit" id="pe-verify">Confirm new email</button><button type="button" class="text-btn" id="pe-resend">Send a new code</button></div>
              </div>
            </form>
          </section>

          <section class="panel section" id="p-password" aria-labelledby="pp-h">
            <div class="panel-h"><h2 id="pp-h">Password</h2><p>${u.has_password ? 'Changing it signs you out on your other devices.' : 'You don’t have a password yet. Add one to sign in with your email and password, as well as your other methods.'}</p></div>
            <form id="pp-form" novalidate>
              <div class="alert" id="pp-msg"></div>
              ${u.has_password ? `
              <div class="field" style="max-width:420px">
                <div class="row-between" style="margin-bottom:6px"><label class="label" for="pp-current" style="margin:0">Current password</label><button type="button" class="text-btn" id="pp-forgot">Forgot it?</button></div>
                <div class="pw"><input class="input" id="pp-current" type="password" autocomplete="current-password"><button type="button" class="pw-toggle" onclick="UI.pwToggle(this)" aria-label="Show password">Show</button></div>
              </div>` : ''}
              <div id="pp-code-wrap" class="field" hidden style="max-width:420px">
                <label class="label" for="pp-code">Code from the email we just sent</label>
                <input class="input code-input" id="pp-code" inputmode="numeric" autocomplete="one-time-code" maxlength="6">
                <p class="help">Use the code instead of your current password.</p>
              </div>
              <div class="field" style="max-width:420px">
                <label class="label" for="pp-new">New password</label>
                <div class="pw"><input class="input" id="pp-new" type="password" autocomplete="new-password" minlength="8"><button type="button" class="pw-toggle" onclick="UI.pwToggle(this)" aria-label="Show password">Show</button></div>
                <p class="help">At least 8 characters. Not just numbers, and not a common password.</p>
              </div>
              <div class="field" style="max-width:420px">
                <label class="label" for="pp-new2">Type it again</label>
                <input class="input" id="pp-new2" type="password" autocomplete="new-password">
              </div>
              <div class="form-foot"><button class="btn btn-ink" type="submit" id="pp-save">${u.has_password ? 'Change password' : 'Add password'}</button><span class="saved" id="pp-saved" hidden>Saved</span></div>
            </form>
          </section>

          <section class="panel section" id="p-methods" aria-labelledby="pm-h">
            <div class="panel-h"><h2 id="pm-h">Sign-in methods</h2><p>Any of these opens your account.</p></div>
            <ul class="methods">
              ${methodRow(ICON.key, 'Email and password', u.has_password ? 'Set' : 'Not set yet', u.has_password ? '' : '<button class="btn btn-line btn-sm" data-jump="p-password">Add password</button>')}
              ${methodRow(ICON.mail, 'One-time email code', `Always available for ${UI.esc(u.email)}`)}
              ${methodRow(ICON.google, 'Google', connected('google') ? 'Connected' : `Not connected. Choose “Continue with Google” on the sign-in page with ${UI.esc(u.email)} to connect it.`,
                connected('google') ? '<button class="btn btn-quiet btn-sm" data-unlink="google">Disconnect</button>' : '')}
              ${methodRow(ICON.apple, 'Apple', connected('apple') ? 'Connected' : 'Not connected. Choose “Continue with Apple” on the sign-in page to connect it.',
                connected('apple') ? '<button class="btn btn-quiet btn-sm" data-unlink="apple">Disconnect</button>' : '')}
            </ul>
          </section>

          <section class="panel section" id="p-activity" aria-labelledby="pa-h">
            <div class="panel-h"><h2 id="pa-h">Recent sign-ins</h2><p>If you don’t recognise one, change your password.</p></div>
            ${activity.length ? `
            <table class="table stack">
              <thead><tr><th>When</th><th>Method</th><th>Device</th><th>IP address</th></tr></thead>
              <tbody>${activity.map(a => `
                <tr><td class="num">${UI.date(a.created_at, true)}</td><td data-label="Method">${UI.esc(a.method_label)}</td><td data-label="Device">${UI.esc(a.device)}</td><td data-label="IP" class="muted num">${UI.esc(a.ip_address || '–')}</td></tr>`).join('')}
              </tbody>
            </table>` : '<p class="muted small">No sign-ins recorded yet.</p>'}
          </section>

          <section class="panel section danger" id="p-delete" aria-labelledby="px-h">
            <div class="panel-h"><h2 id="px-h">Delete account</h2><p>Removes your account, ${reports.length} report${reports.length === 1 ? '' : 's'}, saved resume text and sign-in history straight away. This can’t be undone.</p></div>
            <label class="check" style="margin-bottom:14px"><input type="checkbox" id="px-ok"> I understand that everything will be deleted permanently.</label>
            <button class="btn btn-danger" id="px-go" disabled>Delete my account</button>
          </section>
        </div>
      </div>`);
  },

  bind_profile() {
    const $ = UI.$;
    document.querySelectorAll('[data-jump]').forEach(a => a.addEventListener('click', e => {
      e.preventDefault();
      $(a.dataset.jump)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }));

    const flash = id => { const el = $(id); el.hidden = false; setTimeout(() => { el.hidden = true; }, 2500); };

    // Details
    $('pd-form').addEventListener('submit', async e => {
      e.preventDefault();
      UI.msg('pd-msg', '');
      const body = {
        name: $('pd-name').value, headline: $('pd-headline').value, target_role: $('pd-role').value,
        experience_level: $('pd-level').value, phone: $('pd-phone').value, location: $('pd-location').value,
        linkedin_url: $('pd-linkedin').value, website_url: $('pd-website').value
      };
      if (!body.name.trim()) { UI.markInvalid(['pd-name'], ['pd-name']); return UI.msg('pd-msg', 'Name is required.'); }
      UI.busy($('pd-save'), true, 'Saving…');
      try {
        App.user = await API.patch('/api/me', body);
        UI.markInvalid(['pd-name', 'pd-phone', 'pd-linkedin', 'pd-website'], []);
        $('pd-linkedin').value = App.user.linkedin_url; $('pd-website').value = App.user.website_url;
        document.querySelector('.who h1').textContent = App.user.name;
        document.querySelectorAll('.avatar').forEach(a => { a.textContent = App.user.initials; });
        const n = document.querySelector('.acct-name'); if (n) n.textContent = App.user.name;
        flash('pd-saved');
      } catch (err) {
        const map = { name: 'pd-name', phone: 'pd-phone', linkedin_url: 'pd-linkedin', website_url: 'pd-website', experience_level: 'pd-level' };
        UI.markInvalid(Object.values(map), Object.keys(err.fields || {}).map(k => map[k]).filter(Boolean));
        UI.msg('pd-msg', err.message);
      } finally { UI.busy($('pd-save'), false); }
    });

    // Email
    let newEmail = '';
    $('pe-open').addEventListener('click', () => { $('pe-form').hidden = false; $('pe-open').hidden = true; $('pe-new').focus(); });
    $('pe-cancel').addEventListener('click', () => { $('pe-form').hidden = true; $('pe-open').hidden = false; UI.msg('pe-msg', ''); });
    const sendEmailCode = async (btn) => {
      UI.msg('pe-msg', '');
      const email = $('pe-new').value.trim();
      if (!UI.validEmail(email)) return UI.msg('pe-msg', 'Enter a valid email address.');
      UI.busy(btn, true, 'Sending…');
      try {
        await API.post('/api/me/email', { email, password: $('pe-pass')?.value || '' });
        newEmail = email;
        $('pe-to').textContent = email;
        $('pe-step1').hidden = true; $('pe-step2').hidden = false; $('pe-code').focus();
        UI.cooldown($('pe-resend'));
      } catch (err) { UI.msg('pe-msg', err.message); }
      finally { UI.busy(btn, false); }
    };
    const confirmEmail = async () => {
      UI.msg('pe-msg', '');
      const code = $('pe-code').value.replace(/\D/g, '');
      if (code.length !== 6) return UI.msg('pe-msg', 'Enter the 6-digit code.');
      UI.busy($('pe-verify'), true, 'Confirming…');
      try {
        App.user = await API.post('/api/me/email/verify', { email: newEmail, code });
        UI.toast('Email changed. A notice went to your old address.');
        App.go('profile');
      } catch (err) { UI.msg('pe-msg', err.message); UI.busy($('pe-verify'), false); }
    };
    $('pe-form').addEventListener('submit', e => { e.preventDefault(); $('pe-step2').hidden ? sendEmailCode($('pe-send')) : confirmEmail(); });
    $('pe-resend').addEventListener('click', async () => {
      try { await API.post('/api/me/email', { email: newEmail, password: $('pe-pass')?.value || '' }); UI.toast('A new code is on its way.'); UI.cooldown($('pe-resend')); }
      catch (err) { UI.msg('pe-msg', err.message); }
    });

    // Password
    let viaCode = false;
    $('pp-forgot')?.addEventListener('click', async e => {
      UI.msg('pp-msg', '');
      UI.busy(e.currentTarget, true, 'Sending…');
      try {
        await API.post('/api/auth/password/forgot', { email: App.user.email });
        viaCode = true;
        $('pp-current').closest('.field').hidden = true;
        $('pp-code-wrap').hidden = false;
        $('pp-code').focus();
        UI.msg('pp-msg', `We emailed a code to ${App.user.email}.`, 'info');
      } catch (err) { UI.msg('pp-msg', err.message); UI.busy(e.currentTarget, false); }
    });
    $('pp-form').addEventListener('submit', async e => {
      e.preventDefault();
      UI.msg('pp-msg', '');
      const next = $('pp-new').value, again = $('pp-new2').value;
      if (next.length < 8) return UI.msg('pp-msg', 'Your new password needs at least 8 characters.');
      if (next !== again) { UI.markInvalid(['pp-new2'], ['pp-new2']); return UI.msg('pp-msg', 'The two new passwords don’t match.'); }
      UI.markInvalid(['pp-new2', 'pp-current'], []);
      UI.busy($('pp-save'), true, 'Saving…');
      try {
        let data;
        if (viaCode) {
          data = await API.post('/api/auth/password/reset', { email: App.user.email, code: $('pp-code').value.replace(/\D/g, ''), password: next });
        } else {
          data = await API.post('/api/me/password', { current_password: $('pp-current')?.value || '', new_password: next });
        }
        API.setToken(data.token);
        App.user = data.user;
        UI.toast(viaCode || data.changed ? 'Password changed. Other devices were signed out.' : 'Password added.');
        App.go('profile');
      } catch (err) {
        if (err.field === 'current_password') UI.markInvalid(['pp-current'], ['pp-current']);
        UI.msg('pp-msg', err.message);
        UI.busy($('pp-save'), false);
      }
    });

    // Disconnect Google or Apple
    document.querySelectorAll('[data-unlink]').forEach(btn => btn.addEventListener('click', async () => {
      const name = btn.dataset.unlink === 'google' ? 'Google' : 'Apple';
      if (btn.dataset.confirm !== '1') { btn.dataset.confirm = '1'; btn.textContent = `Disconnect ${name}?`; return; }
      UI.busy(btn, true, 'Disconnecting…');
      try { App.user = await API.del(`/api/me/social/${btn.dataset.unlink}`); UI.toast(`${name} disconnected.`); App.go('profile'); }
      catch (err) { UI.busy(btn, false); UI.toast(err.message); }
    }));

    // Delete account
    $('px-ok').addEventListener('change', e => { $('px-go').disabled = !e.target.checked; });
    $('px-go').addEventListener('click', async e => {
      UI.busy(e.currentTarget, true, 'Deleting…');
      try { await Auth.deleteAccount(); UI.toast('Your account and everything in it was deleted.', 4500); }
      catch (err) { UI.busy(e.currentTarget, false); UI.toast(err.message); }
    });
  }
});

// ── Download a report as plain text ─────────────────────
function downloadReport(r) {
  const lines = a => Array.isArray(a) && a.length ? a.map((s, i) => `${i + 1}. ${s}`).join('\n') : 'None';
  const b = r.breakdown || {};
  const fixes = Array.isArray(r.improvements) && r.improvements.length
    ? r.improvements.map((i, n) => `${n + 1}. [${String(i.priority).toUpperCase()} IMPACT, ${i.area}]\n   Issue: ${i.issue}\n   Change: ${i.fix}`).join('\n\n')
    : 'None';
  const checks = Array.isArray(r.checks) && r.checks.length
    ? r.checks.map(c => `[${({ pass: 'PASS', warn: 'CHECK', fail: 'FIX' })[c.status] || c.status}] ${c.label}: ${c.detail}`).join('\n')
    : 'Not recorded';
  const text = `
RESUME REPORT, ResumeAI
=======================
File: ${r.filename}
Date: ${UI.date(r.created_at, true)}${r.target_role ? `\nTarget role: ${r.target_role}` : ''}
Estimated ATS score: ${r.score} / 100

SCORE BREAKDOWN
Keywords (30%):   ${b.keywords ?? 0}
Experience (25%): ${b.experience ?? 0}
Skills (25%):     ${b.skills ?? 0}
Formatting (20%): ${b.formatting ?? 0}

SUMMARY
${r.summary}

WHAT TO CHANGE, IN ORDER
${fixes}

PARSER CHECKS
${checks}

SKILLS FOUND
${r.found_skills?.join(', ') || 'None'}

WORTH ADDING, IF YOU HAVE THEM
${r.missing_skills?.join(', ') || 'None'}

WHAT'S WORKING
${lines(r.strengths)}

The score is an estimate and is not produced by any employer's applicant tracking system.
`.trim();
  const blob = new Blob([text], { type: 'text/plain' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  const base = String(r.filename || 'resume').replace(/\.(pdf|docx)$/i, '').replace(/[^\w.-]+/g, '-');
  a.href = url; a.download = `${base}-report.txt`;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  UI.toast('Report downloaded.');
}
