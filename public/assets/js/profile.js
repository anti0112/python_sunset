<<<<<<< HEAD
/* Python Quest — профиль героя: статистика, heatmap, достижения, настройки */
(function () {
  const { $, esc, fmt, toast, loading, errorBox, overlay } = window.UI;
  const PQ = window.PQ;
  const BASE_AVATARS = ['🧙', '🧙‍♀️', '🧝', '🥷', '🤖', '🐣'];
  const HERO_CLASSES = ['Питонист', 'Заклинатель циклов', 'Мастер функций', 'Страж данных', 'Некромант багов', 'Архимаг Python'];
=======
/* Python Quest — профиль: статистика, heatmap, достижения, настройки */
(function () {
  const { $, esc, fmt, toast, loading, errorBox, overlay } = window.UI;
  const PQ = window.PQ;
  const BASE_AVATARS = ['🐍', '🤖', '🦊', '🦉', '🐣', '👑'];
  const HERO_CLASSES = ['Новичок', 'Практик', 'Уверенный', 'Продвинутый', 'Эксперт', 'Мастер Python'];
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4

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
<<<<<<< HEAD
      <div class="lesson-header" style="margin-bottom:22px">
        <div class="profile-hero">
          <div class="profile-avatar">${u.avatar}</div>
=======
      <div class="profile-hero" style="margin-bottom:22px">
        <div class="profile-avatar">${u.avatar}</div>
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
          <div class="profile-info">
            <div class="profile-nick">${esc(u.nick)}${u.isAdmin ? ' <span class="badge-new">ADMIN</span>' : ''}${u.isGuest ? ' <span class="badge-new" style="background:var(--blue)">ГОСТЬ</span>' : ''}</div>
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
<<<<<<< HEAD
          ${isMe ? `<div class="btn-row" style="flex-direction:column">
            <button class="btn btn-blue" id="edit-btn">✏️ ИЗМЕНИТЬ ГЕРОЯ</button>
            <button class="btn btn-ghost btn-small" id="reset-btn">↺ СБРОСИТЬ ПРОГРЕСС</button>
          </div>` : ''}
        </div>
=======
          ${isMe ? `<div class="btn-row" style="flex-direction:column;align-items:stretch">
            <button class="btn btn-blue" id="edit-btn">✏️ ИЗМЕНИТЬ ПРОФИЛЬ</button>
            <button class="btn btn-ghost btn-small" id="reset-btn">↺ СБРОСИТЬ ПРОГРЕСС</button>
          </div>` : ''}
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
      </div>

      <div class="stats-grid">
        <div class="stat-card stat-xp"><div class="stat-icon">📖</div><div class="stat-value">${fmt(lessons.length)}</div><div class="stat-label">УРОКОВ ПРОЙДЕНО</div></div>
<<<<<<< HEAD
        <div class="stat-card stat-tasks"><div class="stat-icon">🧠</div><div class="stat-value">${fmt(c.quizzes || 0)}</div><div class="stat-label">ИСПЫТАНИЙ</div></div>
        <div class="stat-card stat-time"><div class="stat-icon">⚔️</div><div class="stat-value">${fmt(c.monsters || 0)}</div><div class="stat-label">МОНСТРОВ</div></div>
=======
        <div class="stat-card stat-tasks"><div class="stat-icon">🧠</div><div class="stat-value">${fmt(c.quizzes || 0)}</div><div class="stat-label">ЗАДАНИЙ</div></div>
        <div class="stat-card stat-time"><div class="stat-icon">💻</div><div class="stat-value">${fmt(c.monsters || 0)}</div><div class="stat-label">ПРАКТИК</div></div>
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
        <div class="stat-card stat-level"><div class="stat-icon">🔥</div><div class="stat-value">${fmt(c.best_streak || 0)}</div><div class="stat-label">ЛУЧШАЯ СЕРИЯ</div></div>
      </div>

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
<<<<<<< HEAD
            </div>`).join('')}</div>` : '<p class="muted">Пока нет достижений. Проходи уроки и испытания!</p>'}
=======
            </div>`).join('')}</div>` : '<p class="muted">Пока нет достижений. Проходите уроки и решайте задания!</p>'}
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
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
<<<<<<< HEAD
      <div class="modal-icon">🧙</div>
      <h2>ГЕРОЙ</h2>
=======
      <div class="modal-icon">👤</div>
      <h2>ПРОФИЛЬ</h2>
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
      <div class="form-group" style="text-align:left">
        <label class="form-label">АВАТАР</label>
        <div class="avatar-picker" id="avatar-picker">
          ${avatars.map(a => `<button type="button" class="avatar-opt ${a === selected ? 'active' : ''}" data-avatar="${a}">${a}</button>`).join('')}
        </div>
      </div>
      <div class="form-group" style="text-align:left">
<<<<<<< HEAD
        <label class="form-label" for="hero-class">КЛАСС ГЕРОЯ</label>
=======
        <label class="form-label" for="hero-class">СТАТУС</label>
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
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
<<<<<<< HEAD
      toast('ПРОГРЕСС СБРОШЕН. НОВОЕ ПРИКЛЮЧЕНИЕ!', 'info');
=======
      toast('ПРОГРЕСС СБРОШЕН', 'info');
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
      await load(profile.user.id);
    } catch (e) { toast(e.message, 'error'); }
  }
})();
