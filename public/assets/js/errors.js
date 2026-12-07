/* Python Quest — тетрадь ошибок и очередь повторения */
(function () {
  const { $, esc, toast, fmt } = window.UI;
  const PQ = window.PQ;
  let tab = 'ege';
  let data = null;

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    await PQ.loadUser();
    window.UI.renderShell('errors', {});
    if (!PQ.user) {
      $('#errors-root').innerHTML = `<div class="card"><div class="empty-state">
        <div class="ico">🔐</div><div class="empty-title">Войди в аккаунт</div>
        <p>Тетрадь ошибок хранится в профиле: ошибки, интервалы повторения и статистика по номерам.</p>
        <a class="btn btn-coral" href="login.html?next=${encodeURIComponent('errors.html')}">Войти</a>
      </div></div>`;
      return;
    }
    wire();
    await load();
  }

  function wire() {
    document.addEventListener('click', e => {
      const t = e.target.closest('[data-tab]');
      if (t) { tab = t.dataset.tab; paint(); return; }
      if (e.target.closest('#review-all')) {
        location.href = 'practice.html?mode=review';
      }
      if (e.target.closest('#refresh-errors')) load();
    });
  }

  async function load() {
    try {
      data = await PQ.get('/api/errors?limit=60');
      paint();
    } catch (e) {
      $('#errors-root').innerHTML = `<div class="card"><div class="empty-state">
        <div class="ico">💀</div><div class="empty-title">Не удалось загрузить</div>
        <p>${esc(e.message)}</p>
        <button class="btn" id="refresh-errors">Повторить</button>
      </div></div>`;
    }
  }

  function paint() {
    const root = $('#errors-root');
    if (!root || !data) return;
    const ov = data.overview || {};
    const stats = data.stats || {};
    const ege = data.ege || [];
    const lessons = data.lessons || [];
    const trend = ov.trend || [];
    const maxDay = Math.max(1, ...trend.map(t => t.total || 0));
    const reviewPct = stats.total ? Math.round((stats.learned || 0) / stats.total * 100) : 0;

    root.innerHTML = `
      <div class="study-grid">
        <div class="study-stat coral"><b>${fmt(stats.due || 0)}</b><span>пора повторить</span></div>
        <div class="study-stat yellow"><b>${fmt(stats.total || 0)}</b><span>всего в очереди</span></div>
        <div class="study-stat mint"><b>${Math.round((ov.accuracy || 0) * 100)}%</b><span>точность решений</span></div>
      </div>

      <section class="card" style="margin-top:18px">
        <div class="row between" style="flex-wrap:wrap;gap:12px">
          <div>
            <div class="tiny muted">Интервальное повторение</div>
            <h2 style="margin:4px 0 0;padding:0;border:none;font-size:20px">Освоено ${stats.learned || 0} из ${stats.total || 0}</h2>
          </div>
          <button class="btn btn-coral" id="review-all">📕 Повторить сейчас</button>
        </div>
        <div class="progress" style="margin-top:14px"><i style="width:${reviewPct}%"></i></div>
        <div class="row between tiny muted" style="margin-top:8px"><span>${reviewPct}% карточек уверенно</span><span>на неделе: ${stats.soon || 0}</span></div>
        <div class="trend-bars" title="Решено заданий за 14 дней">
          ${trend.map(t => `<i class="${t.total ? '' : 'miss'}" style="height:${Math.max(5, Math.round((t.total || 0) / maxDay * 100))}%" title="${t.day}: ${t.total || 0} попыток, ${t.correct || 0} верно"></i>`).join('')}
        </div>
      </section>

      <div class="mode-tabs" style="margin-top:18px" id="errors-tabs">
        <button type="button" data-tab="ege" class="${tab === 'ege' ? 'active' : ''}">🧠 ЕГЭ · ${ege.length}</button>
        <button type="button" data-tab="lessons" class="${tab === 'lessons' ? 'active' : ''}">📚 Уроки · ${lessons.length}</button>
      </div>

      <div id="errors-list" style="margin-top:14px">
        ${tab === 'ege' ? renderEge(ege) : renderLessons(lessons)}
      </div>`;
  }

  function renderEge(items) {
    if (!items.length) {
      return `<div class="card"><div class="empty-state"><div class="ico">🌱</div>
        <div class="empty-title">Пока чисто</div>
        <p>Ошибок в тренажёре нет. Реши несколько заданий — сюда попадут только те, где ответ не сошёлся.</p>
        <a class="btn btn-coral" href="practice.html">Перейти в тренажёр</a>
      </div></div>`;
    }
    return `<div class="card" style="display:flex;flex-direction:column;gap:12px">
      ${items.map(it => {
        const due = it.overdue ? '<span class="tag coral">пора</span>'
          : `<span class="tag soft">до ${esc(it.dueAt || '—')}</span>`;
        return `<article class="track-item ${it.overdue ? '' : 'done'}" style="align-items:flex-start">
          <div class="ti-ico">№${it.ege}</div>
          <div class="ti-body">
            <div class="row between" style="gap:8px;flex-wrap:wrap">
              <b>${esc(it.title)}</b>
              <div class="row" style="gap:6px;flex-wrap:wrap">${due}
                <span class="tag yellow">повторов: ${it.reps || 0}</span>
                <span class="tag soft">ошибок: ${it.lapses || 0}</span>
              </div>
            </div>
            <div class="tiny muted" style="margin-top:6px;line-height:1.55">${esc(stripHtml(it.prompt).slice(0, 220))}${stripHtml(it.prompt).length > 220 ? '…' : ''}</div>
            <div class="tiny muted" style="margin-top:6px">Твой ответ: <code>${esc(it.yourAnswer || '—')}</code> · ${esc(it.topic || 'ЕГЭ')}</div>
            <div class="row" style="gap:8px;margin-top:10px;flex-wrap:wrap">
              <a class="btn btn-sm btn-coral" href="practice.html?number=${it.ege}">Решить похожее</a>
              <a class="btn btn-sm" href="practice.html?mode=review">В очередь повторения</a>
            </div>
          </div>
        </article>`;
      }).join('')}
    </div>`;
  }

  function renderLessons(items) {
    if (!items.length) {
      return `<div class="card"><div class="empty-state"><div class="ico">✅</div>
        <div class="empty-title">Ошибок в уроках нет</div>
        <p>Все задания, где был неверный ответ, уже исправлены более поздними попытками.</p>
        <a class="btn btn-coral" href="courses.html">К курсам</a>
      </div></div>`;
    }
    return `<div class="card" style="display:flex;flex-direction:column;gap:12px">
      ${items.map(it => `<article class="track-item" style="align-items:flex-start">
        <div class="ti-ico">${esc(it.lessonIcon || '📘')}</div>
        <div class="ti-body">
          <div class="row between" style="gap:8px;flex-wrap:wrap">
            <b>${esc(it.lessonTitle)}</b>
            <span class="tag soft">${esc(it.kind || 'задание')}</span>
          </div>
          <div class="tiny muted" style="margin-top:6px;line-height:1.55">${esc(it.question || 'Задание урока')}</div>
          <div class="row" style="gap:8px;margin-top:10px;flex-wrap:wrap">
            <a class="btn btn-sm btn-coral" href="lesson.html?id=${it.lessonId}">Открыть урок</a>
          </div>
        </div>
      </article>`).join('')}
    </div>`;
  }

  function stripHtml(s) {
    return String(s || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
  }
})();
