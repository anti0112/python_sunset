/* Python Quest — профиль: статистика, heatmap, достижения, настройки */
(function () {
  const { $, esc, fmt, toast, loading, errorBox, overlay } = window.UI;
  const PQ = window.PQ;
  const BASE_AVATARS = ['🐍', '🤖', '🦊', '🦉', '🐣', '👑'];
  const HERO_CLASSES = ['Новичок', 'Практик', 'Уверенный', 'Продвинутый', 'Эксперт', 'Мастер Python'];

  let profile = null;
  let isMe = false;

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    const user = await PQ.requireAuth();
    if (!user) return;
    window.UI.renderShell('profile');
    window.UI.startPing();

    const qid = PQ.params().get('id');
    const id = qid ? Number(qid) : user.id;
    isMe = id === user.id;
    await load(id);
  }

  async function load(id) {
    const box = $('#profile-content');
    loading(box, 'Загрузка профиля...');
    try {
      profile = await PQ.get('/api/profile/' + id);
      render();
    } catch (e) {
      errorBox(box, e, () => load(id));
    }
  }

  function render() {
    const box = $('#profile-content');
    const u = profile.user;
    const c = profile.counters || {};
    const pct = Math.max(0, Math.min(100, u.pct || 0));
    const ach = profile.achievements || [];
    const lessons = profile.completedLessons || [];

    box.innerHTML = `
      <div class="profile-hero" style="margin-bottom:22px">
        <div class="profile-avatar">${u.avatar}</div>
          <div class="profile-info">
            <div class="profile-nick">${esc(u.nick)}${u.isAdmin ? ' <span class="badge-new">ADMIN</span>' : ''}${u.isGuest ? ' <span class="badge-new" style="background:var(--sun-orange)">ГОСТЬ</span>' : ''}</div>
            <div class="profile-class">◆ ${esc(u.heroClass)} · Уровень ${u.level} ◆</div>
            <div class="lesson-meta" style="margin-bottom:10px">
              <span>⭐ ${fmt(u.xp)} XP</span>
              <span>💰 ${fmt(u.gold)}</span>
              <span>💎 ${fmt(u.gems)}</span>
              <span>🔥 ${u.streak} дн.</span>
            </div>
            <div class="bar bar-xp"><div class="bar-fill" style="width:${pct}%"></div></div>
            <div class="continue-percent" style="color:#fff;text-align:left">ДО УРОВНЯ ${u.level + 1}: ${fmt(u.toNext)} XP</div>
          </div>
          ${isMe ? `<div class="btn-row" style="flex-direction:column;align-items:stretch">
            <button class="btn btn-blue" id="edit-btn">✏️ ИЗМЕНИТЬ ПРОФИЛЬ</button>
            <button class="btn btn-ghost btn-small" id="reset-btn">↺ СБРОСИТЬ ПРОГРЕСС</button>
          </div>` : ''}
      </div>

      <div class="stats-grid">
        <div class="stat-card stat-xp"><div class="stat-icon">📖</div><div class="stat-value">${fmt(lessons.length)}</div><div class="stat-label">УРОКОВ ПРОЙДЕНО</div></div>
        <div class="stat-card stat-tasks"><div class="stat-icon">🧠</div><div class="stat-value">${fmt(c.quizzes || 0)}</div><div class="stat-label">ЗАДАНИЙ</div></div>
        <div class="stat-card stat-time"><div class="stat-icon">💻</div><div class="stat-value">${fmt(c.monsters || 0)}</div><div class="stat-label">ПРАКТИК</div></div>
        <div class="stat-card stat-level"><div class="stat-icon">🔥</div><div class="stat-value">${fmt(c.best_streak || 0)}</div><div class="stat-label">ЛУЧШАЯ СЕРИЯ</div></div>
      </div>

      ${isMe && profile.study ? `<div class="card">
        <h2>🎯 УЧЁБНАЯ АНАЛИТИКА</h2>
        <div class="study-grid">
          <div class="study-stat coral"><b>${Math.round((profile.study.accuracy || 0) * 100)}%</b><span>точность в тренажёре</span></div>
          <div class="study-stat yellow"><b>${fmt(profile.study.solvedUnique || 0)}</b><span>уникальных заданий решено</span></div>
          <div class="study-stat mint"><b>${fmt((profile.study.review && profile.study.review.due) || 0)}</b><span>пора повторить</span></div>
        </div>
        ${(profile.study.weakNumbers || []).length ? `<div class="row" style="gap:6px;flex-wrap:wrap;margin-top:14px">
          <span class="tiny muted" style="font-weight:800;align-self:center">Слабые номера:</span>
          ${profile.study.weakNumbers.map(w => `<a class="weak-chip" href="practice.html?number=${w.ege}"><b>№${w.ege}</b><span>${Math.round((w.accuracy || 0) * 100)}%</span></a>`).join('')}
        </div>` : ''}
        <a class="btn btn-sm btn-coral mt" href="errors.html">📕 Открыть тетрадь ошибок</a>
      </div>` : ''}

      ${(profile.portfolio || []).length ? `<div class="card">
        <h2>🧩 ПОРТФОЛИО <span class="tag mint">${profile.portfolio.length}</span></h2>
        <div class="project-grid">
          ${profile.portfolio.map(p => `<div class="project-card">
            <span class="project-icon">${esc(p.icon || '🧩')}</span>
            <h3>${esc(p.title)}</h3>
            <p>${esc(p.description || '')}</p>
            <div class="track-meta">${(p.skills || []).map(s => `<span class="tag soft">${esc(s)}</span>`).join('')}</div>
            <a class="btn btn-sm" href="projects.html?project=${encodeURIComponent(p.slug)}">Открыть проект →</a>
          </div>`).join('')}
        </div>
      </div>` : ''}

      ${isMe ? `<div class="card">
        <h2>📅 АКТИВНОСТЬ ЗА 12 НЕДЕЛЬ</h2>
        ${renderHeatmap(profile.heatmap || [])}
        <div class="heat-legend">
          <span>Меньше</span><span class="heat-cell"></span><span class="heat-cell heat-1"></span>
          <span class="heat-cell heat-2"></span><span class="heat-cell heat-3"></span><span class="heat-cell heat-4"></span>
          <span>Больше</span>
        </div>
      </div>` : ''}

      <div class="dashboard-grid">
        <div class="card">
          <h2>🏅 ДОСТИЖЕНИЯ <span class="tag">${ach.length}</span></h2>
          ${ach.length ? `<div class="achievements">${ach.map(a => `
            <div class="achievement">
              <div class="ach-icon">${a.icon}</div>
              <div class="ach-info"><div class="ach-name">${esc(a.name)}</div><div class="ach-desc">${esc(a.description)}</div></div>
            </div>`).join('')}</div>` : '<p class="muted">Пока нет достижений. Проходите уроки и решайте задания!</p>'}
        </div>

        <div class="card">
          <h2>📚 ПРОЙДЕННЫЕ УРОКИ</h2>
          ${lessons.length ? `<div class="daily-list">${lessons.map(l => `
            <div class="daily-compact done">
              <div class="daily-check">✓</div>
              <div class="daily-info"><div class="daily-title">${l.icon || '📖'} ${esc(l.title)}</div>
              <div class="daily-meta"><span class="muted">${esc((l.updated_at || '').slice(0, 10))}</span></div></div>
            </div>`).join('')}</div>` : '<p class="muted">Ещё ни один урок не завершён.</p>'}
        </div>
      </div>`;

    if (isMe) {
      $('#edit-btn').onclick = openEditor;
      $('#reset-btn').onclick = resetProgress;
    }
  }

  function renderHeatmap(days) {
    if (!days.length) return '<p class="muted">Нет данных об активности.</p>';
    const max = Math.max(1, ...days.map(d => d.xp || 0));
    const cells = days.map(d => {
      const lvl = d.xp ? Math.min(4, Math.ceil((d.xp / max) * 4)) : 0;
      return `<div class="heat-cell ${lvl ? 'heat-' + lvl : ''}" title="${d.day}: ${d.xp} XP · ${d.tasks} задач"></div>`;
    }).join('');
    return `<div class="heatmap">${cells}</div>`;
  }

  async function openEditor() {
    const u = profile.user;
    let avatars = BASE_AVATARS.slice();
    try {
      const inv = await PQ.get('/api/inventory');
      inv.items.filter(i => i.category === 'cosmetic' && i.effect?.avatar)
        .forEach(i => { if (!avatars.includes(i.effect.avatar)) avatars.push(i.effect.avatar); });
    } catch (e) { /* без косметики */ }

    let selected = u.avatar;
    const m = overlay(`
      <div class="modal-icon">👤</div>
      <h2>ПРОФИЛЬ</h2>
      <div class="form-group" style="text-align:left">
        <label class="form-label">АВАТАР</label>
        <div class="avatar-picker" id="avatar-picker">
          ${avatars.map(a => `<button type="button" class="avatar-opt ${a === selected ? 'active' : ''}" data-avatar="${a}">${a}</button>`).join('')}
        </div>
      </div>
      <div class="form-group" style="text-align:left">
        <label class="form-label" for="hero-class">СТАТУС</label>
        <input class="form-input" id="hero-class" maxlength="24" value="${esc(u.heroClass)}" list="class-list">
        <datalist id="class-list">${HERO_CLASSES.map(c => `<option value="${esc(c)}">`).join('')}</datalist>
      </div>
      <div class="modal-actions">
        <button class="btn btn-ghost" data-cancel>ОТМЕНА</button>
        <button class="btn" data-save>💾 СОХРАНИТЬ</button>
      </div>`, 'modal-wide');

    m.box.querySelectorAll('[data-avatar]').forEach(btn => {
      btn.onclick = () => {
        selected = btn.dataset.avatar;
        m.box.querySelectorAll('[data-avatar]').forEach(x => x.classList.toggle('active', x === btn));
      };
    });
    m.box.querySelector('[data-cancel]').onclick = () => m.close();
    m.box.querySelector('[data-save]').onclick = async () => {
      const heroClass = m.box.querySelector('#hero-class').value.trim() || u.heroClass;
      try {
        await PQ.patch('/api/me', { avatar: selected, heroClass });
        m.close();
        toast('ПРОФИЛЬ ОБНОВЛЁН ✨', 'gold');
        await load(u.id);
      } catch (e) { toast(e.message, 'error'); }
    };
  }

  async function resetProgress() {
    const ok = await window.UI.confirm('СБРОСИТЬ ПРОГРЕСС?', 'Весь XP, золото, инвентарь и достижения будут удалены. Это необратимо.', 'СБРОСИТЬ ВСЁ');
    if (!ok) return;
    try {
      const res = await PQ.post('/api/me/reset');
      PQ.setUser(res.user);
      toast('ПРОГРЕСС СБРОШЕН', 'info');
      await load(profile.user.id);
    } catch (e) { toast(e.message, 'error'); }
  }
})();
