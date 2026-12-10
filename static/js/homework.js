/* Домашки: сдача учеником и проверка учителем. */
(function () {
  const { $, esc, toast, fmt, confirm } = window.UI;
  const PQ = window.PQ;

  let data = null;
  let filter = 'all';
  let loading = false;
  let classFilter = Number(PQ.params().get('class') || 0) || 0;

  const TAGS = {
    active: 'soft', inwork: 'soft', overdue: 'coral', submitted: 'yellow',
    review: 'yellow', accepted: 'mint', returned: 'coral',
  };
  const FILTERS = [
    ['all', 'Все'], ['active', 'Активные'], ['overdue', 'Просроченные'],
    ['submitted', 'На проверке'], ['accepted', 'Принятые'], ['returned', 'На доработку'],
  ];

  async function init() {
    await PQ.requireAuth();
    document.addEventListener('click', onClick);
    document.addEventListener('submit', onSubmit);
    await load();
  }

  async function load() {
    if (loading) return;
    loading = true;
    const root = $('#homework-root');
    if (root && !data) root.innerHTML = '<div class="loading-box"><span class="ico">⏳</span> Загрузка домашек...</div>';
    try {
      data = await PQ.get('/api/homework');
      render();
    } catch (err) {
      if (root) root.innerHTML = `<div class="empty-state"><div class="ico">⚠️</div>
        <div class="empty-title">Не удалось загрузить</div><p>${esc(err.message)}</p>
        <button class="btn" type="button" id="hw-retry">Повторить</button></div>`;
    } finally {
      loading = false;
    }
  }

  function fmtDate(value) {
    if (!value) return '';
    const iso = String(value).slice(0, 10);
    const d = new Date(iso + 'T00:00:00');
    if (Number.isNaN(d.getTime())) return iso;
    return d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short', year: 'numeric' });
  }

  function dueInfo(item) {
    if (!item.dueAt) return 'без дедлайна';
    const today = new Date().toISOString().slice(0, 10);
    if (item.dueAt < today && item.status !== 'accepted') return 'просрочено · ' + fmtDate(item.dueAt);
    return 'до ' + fmtDate(item.dueAt);
  }

  function countItems() {
    const s = data.stats || {};
    return {
      all: s.total || 0, active: (s.active || 0) + (s.overdue || 0),
      overdue: s.overdue || 0, submitted: (s.submitted || 0) + (s.toReview || 0),
      accepted: s.accepted || 0, returned: s.returned || 0,
    };
  }

  function matches(item) {
    if (classFilter && item.classroomId !== classFilter) return false;
    if (filter === 'all') return true;
    if (filter === 'active') return ['active', 'inwork'].includes(item.status);
    if (filter === 'submitted') return item.status === 'submitted' || item.status === 'review';
    return item.status === filter;
  }

  function render() {
    const root = $('#homework-root');
    const intro = $('#homework-intro');
    if (!root || !data) return;
    if (intro) intro.classList.toggle('hidden', !!data.items.length);
    const st = data.stats || {};
    const filters = FILTERS.filter(([k]) => k !== 'returned' || st.returned).map(([k, label]) => {
      const n = countItems()[k] || 0;
      return `<button type="button" class="chip${filter === k ? ' active' : ''}" data-hw-filter="${k}">${label}${n ? ' · ' + n : ''}</button>`;
    }).join('');

    root.innerHTML = `
      <div class="hw-stats">
        <div class="stat-card"><div class="stat-ico">📝</div><div><b>${fmt(st.total || 0)}</b><span>всего</span></div></div>
        <div class="stat-card"><div class="stat-ico">⏳</div><div><b>${fmt((st.active || 0) + (st.overdue || 0))}</b><span>активных</span></div></div>
        <div class="stat-card"><div class="stat-ico">⚠️</div><div><b>${fmt(st.overdue || 0)}</b><span>просрочено</span></div></div>
        ${data.role === 'teacher'
          ? `<div class="stat-card"><div class="stat-ico">🔎</div><div><b>${fmt(st.toReview || 0)}</b><span>на проверке</span></div></div>`
          : `<div class="stat-card"><div class="stat-ico">✅</div><div><b>${fmt(st.accepted || 0)}</b><span>принято</span></div></div>`}
      </div>

      ${data.role === 'teacher' ? createCard() : ''}

      <div class="hw-toolbar">
        <div class="hw-filters">${filters}</div>
        <div class="row" style="gap:8px;flex-wrap:wrap">
          ${classFilter ? `<span class="tag soft">🏫 ${esc((data.classes || []).find(c => c.id === classFilter)?.name || 'Класс')}
            <button type="button" data-hw-clear-class style="border:0;background:none;cursor:pointer;font-weight:900;color:var(--coral)">×</button></span>` : ''}
          <button class="btn btn-sm btn-ghost" type="button" data-hw-refresh>↻ Обновить</button>
        </div>
      </div>

      <div class="hw-list">${renderItems()}</div>`;

    openDeepLink(root);
  }

  function openDeepLink(root) {
    const params = PQ.params();
    const hwId = params.get('hw');
    const subId = params.get('sub');
    if (!hwId) return;
    const url = new URL(location.href);
    url.searchParams.delete('hw');
    url.searchParams.delete('sub');
    history.replaceState(null, '', url.pathname + url.search);
    const card = root.querySelector(`[data-hw-id="${hwId}"]`);
    if (card) card.scrollIntoView({ behavior: 'smooth', block: 'center' });
    const item = findItem(hwId);
    const sub = item && subId
      ? (item.submissions || []).find(s => String(s.id) === String(subId))
      : null;
    if (item && sub) setTimeout(() => openReview(item, sub), 250);
  }

  function createCard() {
    const classes = data.classes || [];
    if (!classes.length) {
      return `<section class="card"><div class="empty-state"><div class="ico">🏫</div>
        <div class="empty-title">Сначала создай класс</div>
        <p>Домашки выдаются классу. Заведи класс и пригласи учеников по коду.</p>
        <a class="btn btn-coral" href="/classes/">Перейти к классам</a></div></section>`;
    }
    return `<section class="card">
      <div class="card-head"><h2>➕ Новая домашка</h2><span class="tag coral">ученики получат уведомление</span></div>
      <form id="hw-create-form">
        <div class="form-row">
          <div class="field" style="flex:2">
            <label for="hw-class">Класс</label>
            <select class="form-select" id="hw-class">
              ${classes.map(c => `<option value="${c.id}"${classFilter === c.id ? ' selected' : ''}>${esc(c.name)} · ${esc(c.subjectLabel || '')}</option>`).join('')}
            </select>
          </div>
          <div class="field" style="flex:2">
            <label for="hw-title">Название</label>
            <input class="form-input" id="hw-title" maxlength="160" placeholder="Например: циклы и списки" required>
          </div>
          <div class="field">
            <label for="hw-due">Дедлайн</label>
            <input class="form-input" type="date" id="hw-due">
          </div>
          <div class="field">
            <label for="hw-score">Макс. балл</label>
            <input class="form-input" type="number" id="hw-score" min="1" max="1000" value="100">
          </div>
        </div>
        <div class="field">
          <label for="hw-desc">Задание</label>
          <textarea class="form-input" id="hw-desc" rows="3" maxlength="3000" placeholder="Что нужно сделать, как сдать и на что обратить внимание"></textarea>
        </div>
        <button class="btn btn-coral" type="submit">Выдать домашку</button>
      </form>
    </section>`;
  }

  function renderItems() {
    const items = (data.items || []).filter(matches);
    if (!items.length) {
      return `<div class="empty-state"><div class="ico">📝</div>
        <div class="empty-title">${(data.items || []).length ? 'По этому фильтру пусто' : 'Домашек пока нет'}</div>
        <p>${data.role === 'teacher'
          ? 'Создай домашку выше — ученики увидят её в своём кабинете.'
          : 'Когда учитель выдаст домашку, она появится здесь.'}</p></div>`;
    }
    return items.map(itemCard).join('');
  }

  function itemCard(item) {
    const tag = TAGS[item.status] || 'soft';
    const canManage = item.canManage;
    const sub = item.mySubmission || null;
    return `<article class="hw-card" data-hw-id="${item.id}">
      <div class="hw-card-body">
        <div class="hw-card-top">
          <div>
            <div class="row" style="gap:8px;flex-wrap:wrap;align-items:center">
              <a class="tag soft" href="/classes/?id=${item.classroomId}">🏫 ${esc(item.classroomName)}</a>
              <span class="tag ${tag}">${esc(item.statusLabel)}</span>
              ${item.dueAt ? `<span class="tiny muted">${esc(dueInfo(item))}</span>` : '<span class="tiny muted">без дедлайна</span>'}
            </div>
            <h3 style="margin:10px 0 4px">${esc(item.title)}</h3>
            <div class="tiny muted">${esc(item.author.avatar || '🧑‍🏫')} ${esc(item.author.nick)} · ${esc(item.classroomSubject || '')} · макс. ${fmt(item.maxScore)} баллов</div>
          </div>
          ${canManage ? `<button class="btn btn-sm btn-ghost" type="button" data-hw-del="${item.id}" title="Удалить">✕</button>` : ''}
        </div>
        ${item.description ? `<p class="hw-desc">${esc(item.description)}</p>` : ''}

        ${canManage ? teacherBody(item) : studentBody(item, sub)}
      </div>
    </article>`;
  }

  function teacherBody(item) {
    const subs = item.submissions || [];
    const rows = subs.map(s => `
      <div class="hw-sub-row">
        <div class="hw-sub-student">
          <span class="class-avatar">${esc(s.user.avatar || '🧙')}</span>
          <div><b>${esc(s.user.nick)}</b>
            <div class="tiny muted">${esc(s.statusLabel)}${s.status === 'accepted' ? ` · ${s.score} / ${item.maxScore}` : ''}</div>
          </div>
        </div>
        <div class="hw-sub-preview">${esc((s.body || '').slice(0, 120))}${s.link ? ` · <a href="${esc(s.link)}" target="_blank" rel="noopener">ссылка</a>` : ''}</div>
        <button class="btn btn-sm${s.status === 'submitted' ? ' btn-coral' : ''}" type="button"
          data-hw-review="${item.id}" data-sub-id="${s.id}">${s.status === 'submitted' ? 'Проверить' : 'Открыть'}</button>
      </div>`).join('');
    return `<div class="hw-meta">
        <span>Сдали: <b>${item.submissionsCount || 0}</b></span>
        <span>На проверке: <b>${item.pendingCount || 0}</b></span>
        <span>Принято: <b>${item.acceptedCount || 0}</b></span>
        ${item.returnedCount ? `<span>На доработке: <b>${item.returnedCount}</b></span>` : ''}
      </div>
      ${subs.length ? `<div class="hw-subs">${rows}</div>`
        : '<p class="tiny muted" style="margin:10px 0 0">Пока никто не сдал. Как только ученик отправит работу, она появится здесь.</p>'}`;
  }

  function studentBody(item, sub) {
    if (sub && sub.status === 'accepted') {
      return `<div class="hw-result mint">
        <b>✅ Принято · ${sub.score} / ${item.maxScore}</b>
        ${sub.feedback ? `<p>${esc(sub.feedback)}</p>` : ''}
        ${sub.body ? `<p class="tiny muted">Твой ответ: ${esc(sub.body)}</p>` : ''}
      </div>`;
    }
    if (sub && sub.status === 'returned') {
      return `<div class="hw-result coral">
        <b>↩ На доработку</b>
        ${sub.feedback ? `<p>${esc(sub.feedback)}</p>` : '<p class="tiny muted">Учитель просит доработать работу.</p>'}
        <button class="btn btn-coral btn-sm" type="button" data-hw-submit="${item.id}">Исправить и сдать</button>
      </div>`;
    }
    if (sub && sub.status === 'submitted') {
      return `<div class="hw-result yellow">
        <b>⏳ На проверке</b>
        <p class="tiny muted">Работа отправлена. Можно обновить ответ до проверки.</p>
        <button class="btn btn-ghost btn-sm" type="button" data-hw-submit="${item.id}">Изменить ответ</button>
      </div>`;
    }
    return `<div class="row between" style="gap:10px;flex-wrap:wrap;margin-top:12px">
      <span class="tiny muted">${item.status === 'overdue' ? 'Дедлайн прошёл — лучше сдать как можно скорее.' : 'Работа ещё не сдана.'}</span>
      <button class="btn btn-coral btn-sm" type="button" data-hw-submit="${item.id}">Сдать работу</button>
    </div>`;
  }

  function findItem(id) {
    return (data.items || []).find(x => String(x.id) === String(id));
  }

  function onClick(e) {
    if (e.target.closest('#hw-retry')) { load(); return; }
    if (e.target.closest('[data-hw-refresh]')) { load(); return; }
    if (e.target.closest('[data-hw-clear-class]')) {
      classFilter = 0;
      const url = new URL(location.href);
      url.searchParams.delete('class');
      history.replaceState(null, '', url.pathname + url.search);
      render();
      return;
    }
    const f = e.target.closest('[data-hw-filter]');
    if (f) { filter = f.dataset.hwFilter; render(); return; }
    const del = e.target.closest('[data-hw-del]');
    if (del) { removeHomework(del.dataset.hwDel); return; }
    const submit = e.target.closest('[data-hw-submit]');
    if (submit) { openSubmit(findItem(submit.dataset.hwSubmit)); return; }
    const review = e.target.closest('[data-hw-review]');
    if (review) {
      const item = findItem(review.dataset.hwReview);
      const sub = item && (item.submissions || []).find(s => String(s.id) === String(review.dataset.subId));
      if (item && sub) openReview(item, sub);
    }
  }

  async function onSubmit(e) {
    if (e.target.id !== 'hw-create-form') return;
    e.preventDefault();
    const form = e.target;
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      await PQ.post('/api/homework', {
        classroomId: Number($('#hw-class').value),
        title: $('#hw-title').value.trim(),
        description: $('#hw-desc').value.trim(),
        dueAt: $('#hw-due').value,
        maxScore: Number($('#hw-score').value || 100),
      });
      toast('Домашка выдана 📝', 'gold');
      await load();
    } catch (err) {
      toast(err.message, 'error');
      btn.disabled = false;
    }
  }

  function openSubmit(item) {
    if (!item) return;
    const sub = item.mySubmission || {};
    const m = UI.overlay(`
      <h2>Сдать: ${esc(item.title)}</h2>
      <p class="tiny muted">${esc(item.classroomName)} · ${esc(dueInfo(item))} · макс. ${fmt(item.maxScore)} баллов</p>
      <form id="hw-submit-form">
        <div class="field">
          <label for="hw-answer">Ответ</label>
          <textarea class="form-input" id="hw-answer" rows="6" maxlength="4000" placeholder="Код, объяснение или что именно сделал">${esc(sub.body || '')}</textarea>
        </div>
        <div class="field">
          <label for="hw-link">Ссылка <span class="hint">(необязательно)</span></label>
          <input class="form-input" id="hw-link" maxlength="500" placeholder="https://..." value="${esc(sub.link || '')}">
        </div>
        <div class="modal-actions">
          <button class="btn btn-ghost" type="button" data-hw-close>Отмена</button>
          <button class="btn btn-coral" type="submit">Отправить на проверку</button>
        </div>
      </form>`);
    m.box.querySelector('[data-hw-close]').addEventListener('click', m.close);
    m.box.querySelector('#hw-submit-form').addEventListener('submit', async e => {
      e.preventDefault();
      const btn = e.target.querySelector('button[type="submit"]');
      btn.disabled = true;
      try {
        await PQ.post(`/api/homework/${item.id}/submit`, {
          body: $('#hw-answer').value.trim(), link: $('#hw-link').value.trim(),
        });
        m.close();
        toast('Работа отправлена на проверку ✅', 'gold');
        await load();
      } catch (err) {
        toast(err.message, 'error');
        btn.disabled = false;
      }
    });
  }

  function openReview(item, sub) {
    const m = UI.overlay(`
      <h2>${esc(sub.user.nick)} · ${esc(item.title)}</h2>
      <p class="tiny muted">${esc(sub.statusLabel)} · ${esc(item.classroomName)} · макс. ${fmt(item.maxScore)} баллов</p>
      <div class="hw-result soft" style="margin-bottom:14px">
        ${sub.body ? `<p style="white-space:pre-wrap">${esc(sub.body)}</p>` : '<p class="muted">Без текста</p>'}
        ${sub.link ? `<a class="tiny" href="${esc(sub.link)}" target="_blank" rel="noopener">Открыть ссылку ↗</a>` : ''}
      </div>
      <form id="hw-review-form">
        <div class="form-row">
          <div class="field">
            <label for="hw-review-score">Баллы</label>
            <input class="form-input" type="number" id="hw-review-score" min="0" max="${item.maxScore}" value="${sub.score || 0}">
          </div>
        </div>
        <div class="field">
          <label for="hw-review-feedback">Комментарий</label>
          <textarea class="form-input" id="hw-review-feedback" rows="4" maxlength="3000" placeholder="Что получилось, что исправить">${esc(sub.feedback || '')}</textarea>
        </div>
        <div class="modal-actions">
          <button class="btn btn-ghost" type="button" data-hw-close>Отмена</button>
          <button class="btn btn-red" type="submit" data-review-status="returned">На доработку</button>
          <button class="btn btn-coral" type="submit" data-review-status="accepted">Принять</button>
        </div>
      </form>`);
    m.box.querySelector('[data-hw-close]').addEventListener('click', m.close);
    m.box.querySelector('#hw-review-form').addEventListener('submit', async e => {
      e.preventDefault();
      const status = (e.submitter && e.submitter.dataset.reviewStatus) || 'accepted';
      const btn = e.submitter || e.target.querySelector('button[type="submit"]');
      if (btn) btn.disabled = true;
      try {
        await PQ.post(`/api/homework/${item.id}/submissions/${sub.id}/review`, {
          status,
          score: Number($('#hw-review-score').value || 0),
          feedback: $('#hw-review-feedback').value.trim(),
        });
        m.close();
        toast(status === 'accepted' ? 'Работа принята ✅' : 'Работа отправлена на доработку', status === 'accepted' ? 'gold' : 'info');
        await load();
      } catch (err) {
        toast(err.message, 'error');
        if (btn) btn.disabled = false;
      }
    });
  }

  async function removeHomework(id) {
    const item = findItem(id);
    if (!item) return;
    if (!await confirm('Удалить домашку?', `«${item.title}» и все сданные работы исчезнут.`, 'УДАЛИТЬ')) return;
    try {
      await PQ.del('/api/homework/' + id);
      toast('Домашка удалена', 'info');
      await load();
    } catch (err) { toast(err.message, 'error'); }
  }

  init();
})();
