/* Python Quest — проекты: код, автотесты, ревью и портфолио */
(function () {
  const { $, esc, toast } = window.UI;
  const PQ = window.PQ;
  let projects = [];
  let current = null;

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    await PQ.loadUser();
    window.UI.renderShell('projects', {});
    await load();
  }

  async function load() {
    const root = $('#projects-root');
    try {
      const d = await PQ.get('/api/projects');
      projects = d.projects || [];
      render();
    } catch (e) {
      root.innerHTML = `<div class="card"><div class="empty-state"><div class="ico">💀</div>
        <div class="empty-title">Не удалось загрузить проекты</div><p>${esc(e.message)}</p></div></div>`;
    }
  }

  function statusTag(p) {
    const s = p.submission;
    if (!s) return '<span class="tag soft">не начат</span>';
    if (s.status === 'accepted') return '<span class="tag mint">принят</span>';
    if (s.status === 'review') return '<span class="tag yellow">на ревью</span>';
    if (s.status === 'failed') return '<span class="tag coral">есть ошибки</span>';
    return `<span class="tag soft">${esc(s.status)}</span>`;
  }

  function render() {
    const root = $('#projects-root');
    const slug = PQ.params().get('project');
    if (slug) {
      const p = projects.find(x => x.slug === slug);
      if (p) { current = p; renderDetail(p); return; }
    }
    const done = projects.filter(p => p.accepted).length;
    root.innerHTML = `
      <div class="page-head">
        <div class="tiny" style="color:var(--coral);margin-bottom:10px">Проекты и портфолио</div>
        <h1>Собери то, что не стыдно показать</h1>
        <p class="lead">Каждый проект — это задача из жизни: код проверяют автотесты, затем AI-ревью и рубрика. Принятые работы попадают в портфолио профиля.</p>
      </div>

      <div class="study-grid" style="margin-bottom:18px">
        <div class="study-stat coral"><b>${done}</b><span>принято в портфолио</span></div>
        <div class="study-stat yellow"><b>${projects.length}</b><span>проектов в каталоге</span></div>
        <div class="study-stat mint"><b>${projects.reduce((s, p) => s + (p.submission ? 1 : 0), 0)}</b><span>попыток сдачи</span></div>
      </div>

      <div class="project-grid">
        ${projects.map(p => `
          <a class="project-card" href="projects.html?project=${encodeURIComponent(p.slug)}">
            <div class="row between" style="align-items:flex-start">
              <span class="project-icon">${esc(p.icon || '🧩')}</span>
              ${statusTag(p)}
            </div>
            <div>
              <div class="track-meta">
                <span class="tag ${p.level === 'EASY' ? 'mint' : 'yellow'}">${p.level === 'EASY' ? 'Легко' : 'Средне'}</span>
                <span class="tag soft">${p.testsCount || 0} тестов</span>
                <span class="tag soft">+${(p.reward && p.reward.xp) || 0} XP</span>
              </div>
              <h3>${esc(p.title)}</h3>
              <p>${esc(p.description)}</p>
            </div>
            <div class="track-meta">${(p.skills || []).slice(0, 4).map(s => `<span class="tag soft">${esc(s)}</span>`).join('')}</div>
            <span class="btn btn-sm btn-coral" style="align-self:flex-start">Открыть проект →</span>
          </a>`).join('')}
      </div>`;
  }

  function renderDetail(p) {
    const root = $('#projects-root');
    const sub = p.submission;
    const code = readDraft(p.slug) || p.starter || '';
    const repo = sub ? (sub.repoUrl || '') : '';
    root.innerHTML = `
      <div class="page-head">
        <a href="projects.html" class="tiny" style="color:var(--coral);font-weight:800">← Все проекты</a>
        <h1>${esc(p.icon || '🧩')} ${esc(p.title)}</h1>
        <p class="lead">${esc(p.description)}</p>
      </div>

      <div class="proj-layout">
        <div>
          <section class="card">
            <div class="card-head">
              <h2>Код проекта</h2>
              <span class="tag ${p.accepted ? 'mint' : 'soft'}">${p.accepted ? 'принят' : (sub ? esc(sub.status) : 'черновик')}</span>
            </div>
            <p class="tiny muted" style="margin-top:0">Пиши решение целиком: сервер запустит код в песочнице и прогонит ${p.testsCount || 0} тестов. Сеть и файлы недоступны.</p>
            <textarea class="proj-editor" id="project-code" spellcheck="false">${esc(code)}</textarea>
            <label class="exam-field" style="margin-top:12px;display:block">
              <span class="tiny muted">Ссылка на репозиторий (необязательно)</span>
              <input class="input" id="project-repo" value="${esc(repo)}" placeholder="https://github.com/..." autocomplete="off">
            </label>
            <div class="row" style="gap:10px;margin-top:14px;flex-wrap:wrap">
              <button class="btn btn-coral" id="project-submit">▶ Проверить и сдать</button>
              <button class="btn" id="project-reset">↺ Вернуть стартовый код</button>
            </div>
            <div id="project-result"></div>
          </section>

          <section class="card" style="margin-top:18px" id="project-comments"></section>
        </div>

        <aside>
          <section class="card">
            <div class="card-head"><h2>Этапы</h2><span class="tag soft">${(p.stages || []).length}</span></div>
            <ol class="proj-stages">${(p.stages || []).map(s => `<li>${esc(s)}</li>`).join('')}</ol>
          </section>
          <section class="card" style="margin-top:18px">
            <div class="card-head"><h2>Рубрика</h2><span class="tag soft">проверка</span></div>
            <div class="proj-rubric">${(p.rubric || []).map(r => `<span>${esc(r)}</span>`).join('')}</div>
            <div class="alert info" style="margin:14px 0 0;font-size:13px">
              <div class="ico">🏆</div>
              <div>За первый принятый проект: +${(p.reward && p.reward.xp) || 0} XP и +${(p.reward && p.reward.gold) || 0} золота.</div>
            </div>
          </section>
        </aside>
      </div>`;

    const ta = $('#project-code');
    ta.addEventListener('input', () => saveDraft(p.slug, ta.value));
    $('#project-reset').onclick = () => {
      ta.value = p.starter || '';
      saveDraft(p.slug, ta.value);
      $('#project-result').innerHTML = '';
      toast('Стартовый код восстановлен', 'info');
    };
    $('#project-submit').onclick = () => submit(p, ta);

    if (sub && sub.status) renderResult(p, {
      passed: sub.status === 'accepted', status: sub.status, score: sub.score,
      feedback: sub.feedback, checks: sub.checks || [],
    });

    if (window.PQComments) {
      window.PQComments.mount($('#project-comments'), 'project', p.slug);
    }
  }

  async function submit(p, ta) {
    if (!PQ.user) {
      location.href = 'login.html?next=' + encodeURIComponent('projects.html?project=' + p.slug);
      return;
    }
    const btn = $('#project-submit');
    const code = ta.value;
    if (code.trim().length < 20) { toast('Добавь решение — код слишком короткий', 'error'); return; }
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Проверяем...';
    try {
      const d = await PQ.post(`/api/projects/${encodeURIComponent(p.slug)}/submit`, {
        code, repoUrl: $('#project-repo').value.trim(),
      });
      renderResult(p, d);
      if (d.passed) {
        window.UI.confetti();
        window.UI.sound.play('reward');
        if (d.rewards) window.UI.rewardToast(d.rewards, '🏆 ');
        if (d.user) PQ.setUser(d.user);
      } else {
        window.UI.sound.play('bad');
      }
      window.UI.toast(d.passed ? 'Проект принят! 🏆' : 'Тесты не пройдены — смотри отчёт', d.passed ? 'gold' : 'error');
      saveDraft(p.slug, code);
    } catch (e) {
      toast(e.message, 'error');
    } finally {
      btn.disabled = false;
      btn.textContent = '▶ Проверить и сдать';
    }
  }

  function renderResult(p, d) {
    const box = $('#project-result');
    if (!box) return;
    const checks = d.checks || [];
    box.innerHTML = `
      <div class="alert ${d.passed ? 'ok' : 'warn'}" style="margin-top:16px">
        <div class="ico">${d.passed ? '🏆' : '🧪'}</div>
        <div><b>${d.passed ? 'Тесты пройдены' : 'Пока не всё проходит'}</b>
          <div style="margin-top:6px;line-height:1.65;font-weight:600">${d.feedback || ''}</div>
        </div>
      </div>
      ${checks.length ? `<div class="proj-checks">${checks.map(c =>
        `<div class="proj-check ${c.ok ? 'ok' : 'bad'}"><span>${c.ok ? '✓' : '✗'}</span><span>${esc(c.name || '')}${c.message ? ' — ' + esc(c.message) : ''}</span></div>`).join('')}</div>` : ''}`;
    if (d.passed) p.accepted = true;
    const tag = box.closest('.card')?.querySelector('.card-head .tag');
    if (tag) {
      tag.textContent = d.passed ? 'принят' : 'есть ошибки';
      tag.className = 'tag ' + (d.passed ? 'mint' : 'coral');
    }
  }

  function draftKey(slug) { return 'pq_project_' + slug; }
  function saveDraft(slug, code) {
    try { localStorage.setItem(draftKey(slug), code); } catch (e) { /* ignore */ }
  }
  function readDraft(slug) {
    try { return localStorage.getItem(draftKey(slug)); } catch (e) { return null; }
  }
})();
