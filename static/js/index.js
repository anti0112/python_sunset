/* Python Quest — кабинет: дашборд, курсы, задания, инвентарь, магазин, рейтинг */
(function () {
  const { $, $$, esc, fmt, toast, loading, errorBox, diffTag, confirm: confirmDialog } = window.UI;
  const PQ = window.PQ;

  const PAGES = ['dashboard', 'quests', 'inventory', 'shop', 'leaderboard'];
  const PAGE_META = {
    dashboard: ['Кабинет', 'Обзор дня'],
    quests: ['Задания', 'Ежедневные цели'],
    inventory: ['Инвентарь', 'Снаряжение героя'],
    shop: ['Магазин', 'Усилители и награды'],
    leaderboard: ['Рейтинг', 'Лучшие ученики'],
  };
  const loaders = {};
  const loaded = {};
  let currentPage = 'dashboard';
  let user = null;
  let coursesCache = null;
  let shopFilter = 'all';
  let invTab = 'gear';

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    user = await PQ.requireAuth();
    if (!user) return;
    window.UI.renderShell('dashboard', { spa: true });
    window.UI.startPing();

    PQ.onUser(u => {
      user = u;
      const title = $('#dashboard-content .js-hero-name');
      if (title) title.textContent = u.nick;
    });

    $$('.nav-btn[data-page], [data-tab-page]').forEach(btn => {
      btn.addEventListener('click', e => {
        e.preventDefault();
        go(btn.dataset.page || btn.dataset.tabPage);
      });
    });

    window.addEventListener('hashchange', () => {
      const page = location.hash.replace('#', '');
      if (PAGES.includes(page) && page !== currentPage) go(page, false);
    });

    const initial = location.hash.replace('#', '');
    go(PAGES.includes(initial) ? initial : 'dashboard', false);
  }

  function go(page, updateHash = true) {
    if (!PAGES.includes(page)) page = 'dashboard';
    currentPage = page;
    $$('.page').forEach(p => p.classList.toggle('active', p.id === 'page-' + page));
    $$('.nav-btn[data-page]').forEach(b => b.classList.toggle('active', b.dataset.page === page));
    $$('[data-tab-page]').forEach(b => b.classList.toggle('active', b.dataset.tabPage === page));
    if (updateHash) history.replaceState(null, '', '#' + page);
    const meta = PAGE_META[page] || PAGE_META.dashboard;
    window.UI.setAppbarTitle(meta[0], meta[1]);
    document.title = meta[0] + ' — Python Quest';
    window.scrollTo({ top: 0, behavior: 'smooth' });
    if (!loaded[page]) {
      loaded[page] = true;
      loaders[page]();
    }
  }

  /* ============================================================ helpers */
  const bar = (val, max, cls = 'bar-xp') => {
    const pct = Math.max(0, Math.min(100, (Number(val || 0) / (Number(max) || 1)) * 100));
    return `<div class="bar ${cls}"><div class="bar-fill" style="width:${pct}%"></div></div>`;
  };
  const pctOf = (val, max) => Math.max(0, Math.min(100, (Number(val || 0) / (Number(max) || 1)) * 100));
  const ring = (pct, label, sub) => `
    <div class="ring" style="--p:${Math.round(pct)}">
      <div class="ring-in"><b>${label}</b>${sub ? `<span>${sub}</span>` : ''}</div>
    </div>`;
  const greeting = () => {
    const h = new Date().getHours();
    return h < 6 ? 'Доброй ночи' : h < 12 ? 'Доброе утро' : h < 18 ? 'Добрый день' : 'Добрый вечер';
  };
  const plural = (n, one, few, many) => {
    const a = Math.abs(Number(n) || 0) % 100, b = a % 10;
    return a > 10 && a < 20 ? many : b === 1 ? one : b >= 2 && b <= 4 ? few : many;
  };
  const rarityLabel = { common: 'Обычный', rare: 'Редкий', epic: 'Эпический', legendary: 'Легендарный' };
  const rarityClass = r => 'rarity-' + (r || 'common');
  const CAT_NAMES = { weapon: '⚔️ Оружие', armor: '🛡️ Броня', consumable: '☕ Расходник', pet: '🐾 Питомец', cosmetic: '🎨 Косметика', booster: '⚡ Бустер' };
  const metricIcon = { quizzes: '📝', monsters: '⚔️', xp: '⭐', lessons: '📖', runs: '💻' };

  function minsLeft(ts) {
    return Math.max(1, Math.ceil((Number(ts) * 1000 - Date.now()) / 60000));
  }

  function effectText(eff) {
    if (!eff) return '';
    const out = [];
    if (eff.damage) out.push(`+${Math.round(eff.damage * 100)}% к практике`);
    if (eff.defense) out.push(`−${Math.round(eff.defense * 100)}% штрафа за ошибку`);
    if (eff.xpBonus) out.push(`+${Math.round(eff.xpBonus * 100)}% XP`);
    if (eff.goldBonus) out.push(`+${Math.round(eff.goldBonus * 100)}% золота`);
    if (eff.gemPerLesson) out.push(`+${eff.gemPerLesson} гем за урок`);
    if (eff.heal) out.push(`${eff.heal > 0 ? '+' : ''}${eff.heal} здоровья`);
    if (eff.mana) out.push(`+${eff.mana} энергии`);
    if (eff.boost) out.push(`бустер «${eff.boost}»${eff.seconds ? ' на ' + Math.round(eff.seconds / 60) + ' мин' : ''}`);
    if (eff.freeHint) out.push('бесплатная подсказка');
    if (eff.hatch) out.push('из яйца вылупится питомец');
    if (eff.avatar) out.push('новый аватар');
    if (eff.shield) out.push('защита серии');
    if (eff.pet) out.push('помощник в отряде');
    return out.join(' · ');
  }

  function effectChips(eff) {
    if (!eff) return [];
    const out = [];
    if (eff.xpBonus) out.push(`+${Math.round(eff.xpBonus * 100)}% XP`);
    if (eff.goldBonus) out.push(`+${Math.round(eff.goldBonus * 100)}% золото`);
    if (eff.damage) out.push(`+${Math.round(eff.damage * 100)}% урон`);
    if (eff.defense) out.push(`−${Math.round(eff.defense * 100)}% штраф`);
    if (eff.gemPerLesson) out.push(`+${eff.gemPerLesson} гем/урок`);
    if (eff.boost) out.push(`×2 ${eff.boost === 'xp' ? 'XP' : 'золото'}${eff.seconds ? ' · ' + Math.round(eff.seconds / 60) + ' мин' : ''}`);
    if (eff.heal) out.push(`${eff.heal > 0 ? '+' : ''}${eff.heal} HP`);
    if (eff.mana) out.push(`+${eff.mana} энергии`);
    if (eff.freeHint) out.push('бесплатная подсказка');
    if (eff.hatch) out.push('питомец из яйца');
    if (eff.avatar) out.push('новый аватар');
    if (eff.shield) out.push('щит серии');
    if (eff.pet) out.push('в отряд');
    return out;
  }

  function bonusChips(bonuses, boosters) {
    const chips = [];
    const b = bonuses || {};
    if (b.xpBonus) chips.push(`<span class="bonus-chip bonus-xp">⭐ +${Math.round(b.xpBonus * 100)}% XP</span>`);
    if (b.damage) chips.push(`<span class="bonus-chip bonus-dmg">⚔️ +${Math.round(b.damage * 100)}% урон</span>`);
    if (b.defense) chips.push(`<span class="bonus-chip bonus-def">🛡️ −${Math.round(b.defense * 100)}% штраф</span>`);
    Object.entries(boosters || {}).forEach(([kind, ts]) => {
      if (Number(ts) * 1000 > Date.now()) {
        const name = { xp: 'XP ×2', gold: 'Золото ×2', damage: 'Урон +50%' }[kind] || kind;
        chips.push(`<span class="bonus-chip bonus-live">⚡ ${name} · ${minsLeft(ts)} мин</span>`);
      }
    });
    return chips.length ? chips.join('') : '<span class="muted small">Пока без усилений — экипируй предмет или активируй бустер.</span>';
  }

  function rewardChips(reward) {
    const r = reward || {};
    return [
      r.xp ? `<span class="reward">+${r.xp} XP</span>` : '',
      r.gold ? `<span class="reward reward-gold">+${r.gold} 💰</span>` : '',
      r.gems ? `<span class="reward reward-gem">+${r.gems} 💎</span>` : '',
    ].filter(Boolean).join('');
  }

  /* ============================================================ DASHBOARD */
  loaders.dashboard = async function () {
    const box = $('#dashboard-content');
    loading(box, 'Загрузка кабинета...');
    try {
      const d = await PQ.get('/api/dashboard');
      renderDashboard(d);
    } catch (e) {
      errorBox(box, e, loaders.dashboard);
    }
  };

  function renderDashboard(d) {
    const u = d.user;
    const box = $('#dashboard-content');
    const cont = d.continue;
    const dailies = d.dailies || [];
    const dailyDone = dailies.filter(x => x.done).length;
    const dailyPct = dailies.length ? Math.round(dailyDone / dailies.length * 100) : 0;
    const chest = d.dailyChest || { total: dailies.length, claimed: 0, ready: false, claimedToday: false, reward: { xp: 150, gold: 100, gems: 2 } };
    const planDone = (d.weekPlan || []).filter(p => p.done).length;

    box.innerHTML = `
      <section class="dash-hero">
        <div class="dash-hero-main">
          <div class="dash-eyebrow">${greeting()} · ${new Date().toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' })}</div>
          <h1 class="dash-title">Привет, <span class="js-hero-name">${esc(u.nick)}</span>!</h1>
          <p class="dash-sub">${cont
            ? `Продолжи «${esc(cont.courseTitle)}» — урок ${cont.position} из ${cont.total}.`
            : 'Самое время начать первый урок и собрать первую серию.'}</p>
          <div class="dash-hero-actions">
            ${cont ? `<a class="btn btn-yellow btn-lg" href="lesson.html?id=${cont.lessonId}">▶ Продолжить урок</a>` : '<a class="btn btn-yellow btn-lg" href="courses.html">📚 Выбрать курс</a>'}
          </div>
          ${cont ? `
          <div class="dash-continue">
            <div class="dash-continue-top"><span>${esc(cont.lessonIcon)} ${esc(cont.lessonTitle)}</span><b>${cont.pct}%</b></div>
            <div class="dash-continue-bar"><i style="width:${cont.pct}%"></i></div>
            <div class="dash-continue-note">${cont.done} из ${cont.totalBlocks} заданий урока</div>
          </div>` : ''}
        </div>
        <div class="dash-hero-side">
          <div class="dash-ring-card">
            ${ring(dailyPct, dailyDone + '/' + dailies.length, 'заданий дня')}
            <div class="dash-ring-copy">
              <b>${dailyDone === dailies.length && dailies.length ? 'День закрыт!' : 'До цели дня'}</b>
              <span>${dailyDone === dailies.length && dailies.length ? 'Все задания выполнены' : `Осталось ${Math.max(0, dailies.length - dailyDone)} ${plural(dailies.length - dailyDone, 'задание', 'задания', 'заданий')}`}</span>
            </div>
          </div>
          <div class="dash-hero-stats">
            <span>⭐ <b>${fmt(d.today.xp)}</b> XP</span>
            <span>🔥 <b>${u.streak}</b> дн.</span>
            <span>🏅 <b>${u.level}</b> ур.</span>
          </div>
        </div>
      </section>

      <div class="hud-grid">
        <div class="hud-stat hud-xp"><span class="hud-ico">⭐</span><div><b>${fmt(d.today.xp)}</b><span>XP сегодня</span></div></div>
        <div class="hud-stat hud-time"><span class="hud-ico">⏱</span><div><b>${fmt(d.today.minutes)}</b><span>минут в игре</span></div></div>
        <div class="hud-stat hud-tasks"><span class="hud-ico">✅</span><div><b>${fmt(d.today.tasks)}</b><span>задач решено</span></div></div>
        <div class="hud-stat hud-level"><span class="hud-ico">🎯</span><div><b>${u.level}</b><span>уровень</span><small>${fmt(u.toNext)} XP до ${u.level + 1}</small></div></div>
      </div>

      ${studyStrip(d.study)}

      <div class="dash-grid">
        <section class="card quest-board">
          <div class="card-head">
            <div><span class="tiny muted">Ежедневный штаб</span><h2>✅ Задания дня</h2></div>
            <span class="tag yellow">${dailyDone} / ${dailies.length}</span>
          </div>
          ${chestStrip(chest)}
          <div class="quest-list">${dailies.map(q => dailyRow(q)).join('')}</div>
        </section>

        <div class="dash-side">
          <section class="card streak-card">
            <div class="card-head"><h2>🔥 Серия</h2><span class="tag soft">лучшая: ${u.counters?.best_streak || u.streak}</span></div>
            <div class="streak-big">${u.streak}<small>дней подряд</small></div>
            <div class="streak-calendar">${(d.streak || []).map(s =>
              `<div class="streak-day ${s.active ? 'active' : ''} ${s.today ? 'today' : ''}" title="${s.day}: ${s.xp} XP"><b>${s.label}</b><span>${s.xp ? s.xp : '·'}</span></div>`).join('')}</div>
            <div class="streak-hint">${u.streak > 0 ? 'Не прерывай серию — заходи каждый день.' : 'Зайди завтра, чтобы начать серию.'}</div>
          </section>

          <section class="card plan-card">
            <div class="card-head"><h2>📅 План недели</h2><span class="tag soft">${planDone} / ${(d.weekPlan || []).length}</span></div>
            ${(d.weekPlan || []).map(p => `
              <div class="plan-row ${p.done ? 'done' : ''}">
                <div class="plan-check">${p.done ? '✓' : ''}</div>
                <div class="plan-body"><div class="plan-top"><span>${esc(p.title)}</span><b>${p.progress}/${p.target}</b></div>
                  <div class="plan-bar"><i style="width:${pctOf(p.progress, p.target)}%"></i></div></div>
              </div>`).join('')}
          </section>
        </div>
      </div>

      <section class="bonus-strip">
        <div class="bonus-strip-head"><span>⚡ Твои бонусы</span><a href="#inventory" data-goto="inventory">Настроить →</a></div>
        <div class="bonus-chips">${bonusChips(d.bonuses, u.boosters)}</div>
      </section>

      <div class="dash-grid dash-grid-bottom">
        <section class="card leaderboard-card">
          <div class="card-head"><h2>🏆 Рейтинг</h2><a class="btn btn-small btn-ghost" href="#leaderboard" data-goto="leaderboard">Весь рейтинг →</a></div>
          <div class="leaderboard-list mt">${(d.top || []).map((r, i) => leaderRow(r, i + 1)).join('')}</div>
        </section>

        <section class="card quick-card">
          <div class="card-head"><h2>🚀 Быстрый старт</h2><span class="tag soft">выбери режим</span></div>
          <div class="quick-grid">
            <a class="quick-tile qt-coral" href="courses.html"><span>📚</span><b>Курсы</b><small>Пошаговые уроки</small></a>
            <a class="quick-tile qt-mint" href="playground.html"><span>💻</span><b>Песочница</b><small>Свой код</small></a>
            <a class="quick-tile qt-coral" href="tracks.html"><span>🗺️</span><b>Треки</b><small>Цель и маршрут</small></a>
            <a class="quick-tile qt-mint" href="classes.html"><span>🏫</span><b>Классы</b><small>Учитель и ученики</small></a>
            <a class="quick-tile qt-mint" href="projects.html"><span>🧩</span><b>Проекты</b><small>В портфолио</small></a>
            <a class="quick-tile qt-coral" href="errors.html"><span>📕</span><b>Ошибки</b><small>Повторение</small></a>
          </div>
        </section>
      </div>`;

    $$('[data-goto]', box).forEach(b => b.addEventListener('click', e => { e.preventDefault(); go(b.dataset.goto); }));
    bindQuestActions(box, loaders.dashboard);
  }

  function studyStrip(st) {
    if (!st) return '';
    const rev = st.review || {};
    const weak = st.weakNumbers || [];
    const trend = st.trend || [];
    const max = Math.max(1, ...trend.map(t => t.total || 0));
    return `<section class="card" style="margin-bottom:22px">
      <div class="card-head">
        <div><span class="tiny muted">Аналитика обучения</span><h2>🎯 Учёба без слепых зон</h2></div>
        <a class="btn btn-small btn-ghost" href="errors.html">Тетрадь ошибок →</a>
      </div>
      <div class="study-grid">
        <div class="study-stat coral"><b>${Math.round((st.accuracy || 0) * 100)}%</b><span>точность в тренажёре</span></div>
        <div class="study-stat yellow"><b>${fmt(rev.due || 0)}</b><span>пора повторить</span></div>
        <div class="study-stat mint"><b>${fmt(st.solvedUnique || 0)}</b><span>уникальных заданий</span></div>
      </div>
      <div class="row between" style="margin-top:16px;flex-wrap:wrap;gap:14px;align-items:flex-end">
        <div style="flex:1;min-width:220px">
          ${weak.length ? `<div class="tiny muted" style="margin-bottom:6px">Слабые номера</div>
            <div class="weak-list">${weak.map(w =>
              `<a class="weak-chip" href="practice.html?number=${w.ege}"><b>№${w.ege}</b><span>${Math.round((w.accuracy || 0) * 100)}%</span></a>`).join('')}</div>`
            : `<div class="tiny muted">Слабых номеров пока нет — реши больше заданий, и аналитика найдёт пробелы.</div>`}
        </div>
        <div style="flex:1;min-width:180px">
          <div class="tiny muted">Попытки за неделю</div>
          <div class="trend-bars">
            ${trend.map(t => `<i class="${t.total ? '' : 'miss'}" style="height:${Math.max(5, Math.round((t.total || 0) / max * 100))}%" title="${t.day}: ${t.total || 0} попыток"></i>`).join('')}
          </div>
        </div>
      </div>
      <div class="row" style="gap:10px;margin-top:16px;flex-wrap:wrap">
        <a class="btn btn-sm btn-coral" href="practice.html?mode=review">📕 Повторить (${rev.due || 0})</a>
        <a class="btn btn-sm" href="practice.html?mode=adaptive">🧠 Адаптивная тренировка</a>
        <a class="btn btn-sm" href="tracks.html">🗺️ Мой трек</a>
      </div>
    </section>`;
  }

  function dailyRow(q) {
    const canClaim = q.done && !q.claimed;
    const pct = pctOf(q.progress, q.target);
    return `<div class="quest-row ${q.claimed ? 'is-done' : q.done ? 'is-ready' : ''}">
      <div class="quest-mark">${q.claimed ? '✓' : q.done ? '!' : ''}</div>
      <div class="quest-body">
        <div class="quest-top"><b>${esc(q.title)}</b><span class="quest-count">${q.progress}/${q.target}</span></div>
        <div class="quest-bar"><i style="width:${pct}%"></i></div>
        <div class="quest-bottom">
          <div class="quest-rewards">${rewardChips(q.reward)}</div>
          ${canClaim
            ? `<button class="btn btn-small btn-yellow quest-claim" data-claim-daily="${esc(q.code)}">Забрать</button>`
            : q.claimed ? '<span class="quest-status">Получено</span>' : '<span class="quest-status">В процессе</span>'}
        </div>
      </div>
    </div>`;
  }

  function chestStrip(chest) {
    const c = chest || {};
    const total = c.total || 0;
    const claimed = c.claimed || 0;
    const pct = pctOf(claimed, total);
    const ready = c.ready && !c.claimedToday;
    return `<div class="chest-strip ${c.claimedToday ? 'is-open' : ready ? 'is-ready' : ''}">
      <div class="chest-ico">${c.claimedToday ? '✅' : '🎁'}</div>
      <div class="chest-copy">
        <b>Сундук дня</b>
        <span>${c.claimedToday ? 'Открыт сегодня — возвращайся завтра' : `Собери награды за все задания: ${claimed}/${total}`}</span>
        <div class="chest-bar"><i style="width:${pct}%"></i></div>
      </div>
      ${c.claimedToday
        ? '<span class="chest-tag">+150 XP</span>'
        : ready
          ? '<button class="btn btn-small btn-yellow" data-claim-chest>Открыть 🎁</button>'
          : `<span class="chest-tag">${(c.reward && c.reward.xp) || 150} XP · ${(c.reward && c.reward.gold) || 100} 💰 · ${(c.reward && c.reward.gems) || 2} 💎</span>`}
    </div>`;
  }

  function bindQuestActions(root, reload) {
    $$('[data-claim-daily]', root).forEach(btn => {
      btn.addEventListener('click', async () => {
        btn.disabled = true;
        try {
          const res = await PQ.post('/api/quests/claim', { code: btn.dataset.claimDaily, kind: 'daily' });
          window.UI.rewardToast(res.rewards, '🎁 ');
          if (res.unlocked?.length) toast(`🏅 ДОСТИЖЕНИЕ: ${res.unlocked.map(a => a.name).join(', ')}`, 'gold');
          loaded.dashboard = false; loaded.quests = false;
          reload();
          if (currentPage === 'quests' && reload !== loaders.quests) loaders.quests();
        } catch (e) { toast(e.message, 'error'); btn.disabled = false; }
      });
    });
    $$('[data-claim-chest]', root).forEach(btn => {
      btn.addEventListener('click', async () => {
        btn.disabled = true;
        try {
          const res = await PQ.post('/api/quests/chest');
          window.UI.rewardToast(res.rewards, '🎁 Сундук дня: ');
          if (res.unlocked?.length) toast(`🏅 ДОСТИЖЕНИЕ: ${res.unlocked.map(a => a.name).join(', ')}`, 'gold');
          loaded.dashboard = false; loaded.quests = false;
          reload();
          if (currentPage === 'quests' && reload !== loaders.quests) loaders.quests();
        } catch (e) { toast(e.message, 'error'); btn.disabled = false; }
      });
    });
  }

  function leaderRow(r, rank) {
    const medal = rank === 1 ? '🥇' : rank === 2 ? '🥈' : rank === 3 ? '🥉' : rank;
    return `<div class="leader-row ${r.me ? 'me' : ''}">
      <div class="leader-rank">${medal}</div>
      <div class="leader-avatar">${r.avatar || '🧙'}</div>
      <div class="leader-info">
        <div class="leader-name">${esc(r.nick)}${r.me ? ' <span class="me-tag">ты</span>' : ''}</div>
        <div class="leader-meta">Уровень ${r.level}${r.streak ? ` · 🔥 ${r.streak}` : ''}</div>
      </div>
      <div class="leader-xp">⭐ ${fmt(r.xp)} XP</div>
    </div>`;
  }

  /* ============================================================ LESSONS */
  loaders.lessons = async function () {
    const box = $('#lessons-content');
    loading(box, 'Загрузка курсов...');
    try {
      const d = await PQ.get('/api/courses');
      coursesCache = d.courses;
      renderCourses(d.courses);
    } catch (e) {
      errorBox(box, e, loaders.lessons);
    }
  };

  function renderCourses(courses) {
    const box = $('#lessons-content');
    if (!courses.length) {
      box.innerHTML = `${pageTitle('📚 ДОСТУПНЫЕ КУРСЫ')}<div class="card"><div class="empty-state"><span class="ico">📚</span><div class="pixel mb">КУРСОВ ПОКА НЕТ</div><p>Администратор ещё не добавил курсы.</p></div></div>`;
      return;
    }
    box.innerHTML = `
      ${pageTitle('📚 ДОСТУПНЫЕ КУРСЫ', 'Выберите курс по теме и уровню.')}
      <div class="dungeon-grid">${courses.map(c => `
        <div class="dungeon ${c.locked ? 'locked' : ''}" data-course="${c.id}">
          <div class="dungeon-banner">${c.icon}${c.pct >= 100 ? '<span class="done-flag">🏁</span>' : ''}</div>
          <div class="dungeon-body">
            <div class="dungeon-title">${esc(c.difficulty)} · УР. ${c.requiredLevel}+</div>
            <div class="dungeon-desc">${esc(c.title)}</div>
            <div class="dungeon-text">${esc(c.description || 'Нет описания')}</div>
            <div class="dungeon-meta">
              <span>📖 ${c.lessonsCount} уроков</span>
              ${c.locked ? '<span>🔒 ЗАКРЫТ</span>' : `<span>✅ ${c.completedCount}/${c.lessonsCount}</span>`}
            </div>
            <div class="dungeon-progress"><div style="width:${c.pct}%"></div></div>
            <button class="btn ${c.locked ? 'btn-ghost' : ''}">${c.locked ? '🔒 НУЖЕН УРОВЕНЬ ' + c.requiredLevel : '▶ ОТКРЫТЬ КУРС'}</button>
          </div>
        </div>`).join('')}</div>`;
    $$('[data-course]', box).forEach(card => {
      card.addEventListener('click', () => {
        const c = courses.find(x => x.id === +card.dataset.course);
        if (c?.locked) { toast(`Курс откроется на ${c.requiredLevel} уровне`, 'error'); return; }
        openCourse(c);
      });
    });
  }

  async function openCourse(course) {
    const box = $('#lessons-content');
    loading(box, `Открываем «${course.title}»...`);
    try {
      const d = await PQ.get('/api/courses/' + course.id);
      box.innerHTML = `
        <div class="flex-between mb">
          <h1 class="page-title" style="margin:0">${d.course.icon} ${esc(d.course.title)}</h1>
          <button class="btn btn-blue" id="back-to-courses">◀ К КУРСАМ</button>
        </div>
        <div class="card">
          <p>${esc(d.course.description || '')}</p>
          <div class="dungeon-meta mt">${diffTag(d.course.difficulty)}<span>Ур. ${d.course.requiredLevel}+</span><span>📖 ${d.lessons.length} уроков</span><span>✅ ${d.course.completedCount}/${d.course.lessonsCount}</span></div>
          <div class="mt">${bar(d.course.pct, 100, 'bar-xp')}</div>
        </div>
        <div class="dungeon-grid">${d.lessons.map((l, i) => `
          <div class="dungeon ${l.progress?.completed ? 'completed' : ''}" data-lesson="${l.id}">
            <div class="dungeon-banner">${l.icon}${l.progress?.completed ? '<span class="done-flag">✅</span>' : ''}</div>
            <div class="dungeon-body">
              <div class="dungeon-title">УРОК ${i + 1} · ${esc(l.difficulty)}</div>
              <div class="dungeon-desc">${esc(l.title)}</div>
              <div class="dungeon-text">${esc(l.description || '')}</div>
              <div class="dungeon-meta"><span>🧠 ${l.quizCount}</span><span>💻 ${l.monsterCount}</span><span>🏆 +${l.xpTotal} XP</span></div>
              <div class="dungeon-progress"><div style="width:${l.progress?.pct || 0}%"></div></div>
              <button class="btn">${l.progress?.completed ? '↺ ПОВТОРИТЬ' : '▶ НАЧАТЬ УРОК'}</button>
            </div>
          </div>`).join('')}</div>`;
      $('#back-to-courses').onclick = () => { loaded.lessons = false; loaders.lessons(); };
      $$('[data-lesson]', box).forEach(card => {
        card.addEventListener('click', () => location.href = 'lesson.html?id=' + card.dataset.lesson);
      });
    } catch (e) {
      errorBox(box, e, () => openCourse(course));
    }
  }

  function pageTitle(text, sub) {
    return `<h1 class="page-title">${text}</h1>${sub ? `<p class="lead">${sub}</p>` : ''}`;
  }

  /* ============================================================ QUESTS */
  loaders.quests = async function () {
    const box = $('#quests-content');
    loading(box, 'Загрузка заданий...');
    try {
      const d = await PQ.get('/api/quests');
      renderQuests(d);
    } catch (e) {
      errorBox(box, e, loaders.quests);
    }
  };

  function renderQuests(d) {
    const box = $('#quests-content');
    const dailies = d.dailies || [];
    const dailyDone = dailies.filter(x => x.done).length;
    const dailyPct = dailies.length ? Math.round(dailyDone / dailies.length * 100) : 0;
    box.innerHTML = `
      <section class="quest-hero">
        <div class="quest-hero-copy">
          <div class="tiny">Ежедневный штаб</div>
          <h1>Задания дня</h1>
          <p>Выполняй цели, забирай награды и открывай сундук дня. Все задания обновляются каждый день.</p>
          <div class="quest-hero-tags">
            <span class="tag yellow">${dailyDone} / ${dailies.length} выполнено</span>
            <span class="tag mint">🔥 ${d.user?.streak || 0} ${plural(d.user?.streak || 0, 'день', 'дня', 'дней')} серии</span>
          </div>
        </div>
        <div class="quest-hero-ring">${ring(dailyPct, dailyPct + '%', 'прогресс дня')}</div>
      </section>

      ${chestStrip(d.dailyChest)}

      <div class="daily-grid">${dailies.map(q => dailyTile(q)).join('')}</div>

      <div class="section-head-row">
        <h2 class="section-title">🗺️ Кампания</h2>
        <span class="muted small">Долгие цели с большими наградами</span>
      </div>
      <div class="campaign-grid">${(d.campaign || []).map(q => campaignCard(q)).join('')}</div>`;

    bindQuestActions(box, loaders.quests);
    $$('[data-claim-quest]', box).forEach(btn => {
      btn.addEventListener('click', async () => {
        btn.disabled = true;
        try {
          const res = await PQ.post('/api/quests/claim', { code: btn.dataset.claimQuest, kind: 'campaign' });
          window.UI.rewardToast(res.rewards, '🎁 ');
          if (res.unlocked?.length) toast(`🏅 ДОСТИЖЕНИЕ: ${res.unlocked.map(a => a.name).join(', ')}`, 'gold');
          loaded.quests = false; loaded.dashboard = false; loaders.quests();
        } catch (e) { toast(e.message, 'error'); btn.disabled = false; }
      });
    });
  }

  function dailyTile(q) {
    const canClaim = q.done && !q.claimed;
    const pct = pctOf(q.progress, q.target);
    return `<article class="daily-tile ${q.claimed ? 'is-done' : q.done ? 'is-ready' : ''}">
      <div class="daily-tile-top">
        <span class="daily-tile-ico">${metricIcon[q.metric] || '🎯'}</span>
        <span class="daily-tile-state">${q.claimed ? '✓ получено' : q.done ? 'готово' : `${q.progress}/${q.target}`}</span>
      </div>
      <b class="daily-tile-title">${esc(q.title)}</b>
      <div class="daily-tile-bar"><i style="width:${pct}%"></i></div>
      <div class="daily-tile-foot">
        <div class="quest-rewards">${rewardChips(q.reward)}</div>
        ${canClaim
          ? `<button class="btn btn-small btn-yellow" data-claim-daily="${esc(q.code)}">Забрать</button>`
          : q.claimed ? '<span class="quest-status">Получено</span>' : '<span class="quest-status">В процессе</span>'}
      </div>
    </article>`;
  }

  function campaignCard(q) {
    const pct = pctOf(q.progress, q.target);
    return `<article class="campaign-card ${q.claimed ? 'is-done' : ''}">
      <div class="campaign-top">
        <span class="campaign-ico">${q.icon}</span>
        <span class="difficulty ${q.difficulty === 'HARD' ? 'diff-hard' : q.difficulty === 'MEDIUM' ? 'diff-medium' : 'diff-easy'}">${esc(q.difficulty)}</span>
      </div>
      <b class="campaign-title">${esc(q.title)}</b>
      <p class="campaign-desc">${esc(q.description)}</p>
      <div class="campaign-bar"><i style="width:${pct}%"></i><span>${q.progress}/${q.target}</span></div>
      <div class="campaign-foot">
        <div class="quest-rewards">${rewardChips(q.reward)}</div>
        ${q.claimed ? '<span class="quest-status">✓ Получено</span>'
          : q.done ? `<button class="btn btn-small btn-yellow" data-claim-quest="${esc(q.code)}">🎁 Забрать</button>`
            : '<span class="quest-status">В процессе</span>'}
      </div>
    </article>`;
  }

  /* ============================================================ INVENTORY */
  loaders.inventory = async function () {
    const box = $('#inventory-content');
    loading(box, 'Загрузка инвентаря...');
    try {
      const d = await PQ.get('/api/inventory');
      renderInventory(d);
    } catch (e) { errorBox(box, e, loaders.inventory); }
  };

  function renderInventory(d) {
    const box = $('#inventory-content');
    const items = d.items || [];
    const u = d.user || user || {};
    const bonuses = d.bonuses || {};
    const eq = d.equipped || {};
    const sets = d.sets || [];
    const setsById = Object.fromEntries(sets.map(s => [s.id, s]));
    const pets = items.filter(i => i.category === 'pet' && !i.effect?.hatch);
    const eggs = items.filter(i => i.category === 'pet' && i.effect?.hatch);
    const gear = items.filter(i => ['weapon', 'armor', 'cosmetic', 'booster'].includes(i.category));
    const consumables = items.filter(i => i.category === 'consumable');
    const achievements = d.achievements || [];
    const unlocked = achievements.filter(a => a.unlocked).length;
    const equippedWeapon = items.find(i => i.id === eq.weapon);
    const equippedArmor = items.find(i => i.id === eq.armor);
    const equippedPet = items.find(i => i.id === eq.pet);
    const equippedAvatar = items.find(i => i.category === 'cosmetic' && i.effect?.avatar === u.avatar);
    const activeSets = sets.filter(s => s.tier >= 2).length;

    box.innerHTML = `
      <section class="inv-hero">
        <div class="inv-hero-id">
          <div class="inv-avatar">${u.avatar || '🧙'}</div>
          <div>
            <div class="tiny">Герой</div>
            <h1>${esc(u.nick || 'Герой')}</h1>
            <span>Уровень ${u.level || 1} · ${esc(u.heroClass || 'Путешественник')}</span>
            <div class="inv-meta-line">
              <span>📖 ${d.lessonsDone || 0} уроков</span>
              <span>⚡ ${d.power || 0} силы</span>
            </div>
          </div>
        </div>
        <div class="inv-power">
          ${powerStat('Опыт', bonuses.xpBonus, 'xp')}
          ${powerStat('Золото', bonuses.goldBonus, 'gold')}
          ${powerStat('Урон', bonuses.damage, 'dmg')}
          ${powerStat('Защита', bonuses.defense, 'def')}
        </div>
      </section>

      ${d.pet ? petBanner(d.pet) : ''}

      <section class="build-sets">
        <div class="section-head">
          <div><h2>Сеты снаряжения</h2><p>Оружие, броня и питомец одного сета усиливают друг друга.</p></div>
          <span class="section-note">${activeSets} из ${sets.length} активны</span>
        </div>
        <div class="build-set-grid">${sets.map(s => setMini(s)).join('')}</div>
      </section>

      <div class="loadout">
        ${loadoutSlot('weapon', '⚔️', 'Оружие', equippedWeapon, 'Выбери оружие в магазине', setsById)}
        ${loadoutSlot('armor', '🛡️', 'Броня', equippedArmor, 'Броня снижает штрафы', setsById)}
        ${loadoutSlot('pet', '🐾', 'Питомец', equippedPet, 'Питомец растёт и даёт бонус', setsById)}
        ${loadoutSlot('shield', '✨', 'Щит серии', eq.shield ? { icon: '✨', name: 'Щит активен', effect: { shield: true } } : null, 'Защити серию от сброса')}
        <a class="loadout-slot ${equippedAvatar ? 'filled' : ''}" href="profile.html">
          <span class="slot-ico">${u.avatar || '🎨'}</span>
          <span class="slot-label">Аватар</span>
          <b>${equippedAvatar ? esc(equippedAvatar.name) : 'Текущий образ'}</b>
          <small>Сменить в профиле</small>
        </a>
      </div>

      <div class="inv-tabs">
        <button class="inv-tab ${invTab === 'gear' ? 'active' : ''}" data-inv-tab="gear">⚔️ Снаряжение <span>${gear.length}</span></button>
        <button class="inv-tab ${invTab === 'consumable' ? 'active' : ''}" data-inv-tab="consumable">☕ Расходники <span>${consumables.length}</span></button>
        <button class="inv-tab ${invTab === 'pet' ? 'active' : ''}" data-inv-tab="pet">🐾 Питомцы <span>${pets.length + eggs.length}</span></button>
        <button class="inv-tab ${invTab === 'ach' ? 'active' : ''}" data-inv-tab="ach">🏅 Достижения <span>${unlocked}/${achievements.length}</span></button>
      </div>

      <div class="inv-panel ${invTab === 'gear' ? 'active' : ''}" data-inv-panel="gear">
        ${gear.length ? `<div class="item-grid">${gear.map(i => itemCard(i, setsById)).join('')}</div>` : emptyInv('⚔️', 'Снаряжение пока пусто', 'Купи оружие или броню в магазине, чтобы усилить героя.', 'shop')}
      </div>

      <div class="inv-panel ${invTab === 'consumable' ? 'active' : ''}" data-inv-panel="consumable">
        ${consumables.length ? `<div class="item-grid">${consumables.map(i => itemCard(i, setsById)).join('')}</div>` : emptyInv('☕', 'Расходников нет', 'Кофе, пицца и энергетики помогают не терять темп.', 'shop')}
      </div>

      <div class="inv-panel ${invTab === 'pet' ? 'active' : ''}" data-inv-panel="pet">
        ${pets.length || eggs.length ? `<div class="pet-grid">${pets.map(i => petCard(i, true, setsById)).join('')}${eggs.map(i => petCard(i, false, setsById)).join('')}</div>` : emptyInv('🥚', 'Питомцев пока нет', 'Купи яйцо в магазине — из него вылупится помощник.', 'shop')}
      </div>

      <div class="inv-panel ${invTab === 'ach' ? 'active' : ''}" data-inv-panel="ach">
        <div class="ach-head"><div><b>${unlocked}</b> из ${achievements.length} открыто</div><div class="ach-head-bar"><i style="width:${pctOf(unlocked, achievements.length)}%"></i></div></div>
        <div class="ach-grid">${achievements.map(a => `
          <div class="ach-card ${a.unlocked ? 'is-unlocked' : ''}">
            <span class="ach-ico">${a.icon}</span>
            <div><b>${esc(a.name)}</b><span>${esc(a.description)}</span><small>Цель: ${a.target}${a.unlocked ? ' · ✓ открыто' : ''}</small></div>
          </div>`).join('')}</div>
      </div>`;

    $$('[data-inv-tab]', box).forEach(btn => btn.addEventListener('click', () => {
      invTab = btn.dataset.invTab;
      $$('[data-inv-tab]', box).forEach(b => b.classList.toggle('active', b === btn));
      $$('[data-inv-panel]', box).forEach(p => p.classList.toggle('active', p.dataset.invPanel === invTab));
    }));
    $$('[data-item]', box).forEach(el => {
      el.addEventListener('click', () => useItem(el.dataset.item));
    });
    $$('[data-goto-shop]', box).forEach(el => el.addEventListener('click', e => { e.preventDefault(); go('shop'); }));
  }

  function powerStat(label, value, cls) {
    const pct = Math.min(100, Math.round((Number(value) || 0) * 100));
    return `<div class="power-stat power-${cls}">
      <div class="power-top"><span>${label}</span><b>+${pct}%</b></div>
      <div class="power-bar"><i style="width:${pct}%"></i></div>
    </div>`;
  }

  function petBanner(pet) {
    return `<section class="inv-pet-banner">
      <span class="pet-banner-ico">${pet.icon}</span>
      <div class="pet-banner-main">
        <div class="pet-banner-top"><b>${esc(pet.name)}</b><span>Уровень ${pet.level}</span></div>
        <p>${esc(pet.text)}</p>
        <div class="pet-bar"><i style="width:${pet.pct}%"></i></div>
        <small>${pet.nextAt ? `${pet.xp} / ${pet.nextAt} XP до следующего уровня` : 'Максимальный уровень'}</small>
      </div>
      <span class="pet-banner-tag">${setTag(pet.set)}</span>
    </section>`;
  }

  function setTag(setId) {
    if (!setId) return '';
    return `<span class="set-tag">${SET_NAMES[setId] || setId}</span>`;
  }

  const SET_NAMES = { coder: '⌨️ Кодер', analyst: '📊 Аналитик', architect: '🏗️ Архитектор', algo: '⚡ Алгоритмист' };

  function setDots(count, total = 3) {
    return `<div class="set-dots">${Array.from({ length: total }, (_, i) =>
      `<i class="${i < count ? 'on' : ''}"></i>`).join('')}</div>`;
  }

  function setMini(s) {
    const current = s.tier >= 3 ? s.bonus3 : s.tier >= 2 ? s.bonus2 : 'Собери 2 предмета сета';
    return `<article class="build-set ${s.tier >= 3 ? 'is-max' : s.tier >= 2 ? 'is-on' : ''}">
      <div class="build-set-top">
        <span class="build-set-ico">${s.icon}</span>
        <div><b>${esc(s.name)}</b><small>${esc(s.course)}</small></div>
        <em>${s.count}/3</em>
      </div>
      ${setDots(s.count)}
      <p>${esc(current)}</p>
    </article>`;
  }

  function loadoutSlot(key, ico, label, item, emptyText, setsById) {
    const sid = item?.effect?.set;
    const info = item?.petInfo;
    const desc = info ? `${info.text} · ур. ${info.level}` : item ? effectText(item.effect) : emptyText;
    return `<button class="loadout-slot ${item ? 'filled' : ''}" ${item && item.id ? `data-item="${esc(item.id)}"` : 'disabled'}>
      <span class="slot-ico">${item ? item.icon : ico}</span>
      <span class="slot-label">${label}</span>
      <b>${item ? esc(item.name) : 'Пусто'}</b>
      <small>${esc(desc)}</small>
      ${sid && setsById?.[sid] ? `<span class="slot-set">${esc(setsById[sid].name)}</span>` : ''}
    </button>`;
  }

  function itemCard(i, setsById) {
    const chips = effectChips(i.effect);
    const sid = i.effect?.set;
    const info = i.petInfo;
    const effectLine = info ? info.text : effectText(i.effect);
    const action = i.equipped ? '✓ Экипировано'
      : i.category === 'consumable' ? (i.qty > 1 ? `Использовать ×${i.qty}` : 'Использовать')
        : i.category === 'cosmetic' ? 'Применить'
          : i.category === 'booster' ? 'Активировать' : 'Экипировать';
    return `<button class="item-card ${rarityClass(i.rarity)} ${i.equipped ? 'is-equipped' : ''}" data-item="${esc(i.id)}" title="${esc(effectLine)}">
      <span class="item-rarity">${rarityLabel[i.rarity] || 'Предмет'}</span>
      <span class="item-ico">${i.icon}</span>
      <b class="item-name">${esc(i.name)}</b>
      ${sid && setsById?.[sid] ? `<span class="item-set">${setsById[sid].icon} ${esc(setsById[sid].name)}</span>` : ''}
      <span class="item-chips">${chips.map(c => `<span>${esc(c)}</span>`).join('') || `<span>${esc(effectLine || 'Без эффекта')}</span>`}</span>
      <span class="item-state">${action}</span>
    </button>`;
  }

  function petCard(i, isPet, setsById) {
    if (!isPet) {
      return `<button class="pet-card pet-egg ${i.equipped ? 'is-active' : ''}" data-item="${esc(i.id)}">
        <span class="pet-ico">${i.icon}</span>
        <b>${esc(i.name)}</b>
        <span class="pet-effect">${esc(i.description || 'Из набора вылупится помощник')}</span>
        <span class="pet-state">Открыть набор</span>
        ${i.qty > 1 ? `<span class="pet-qty">×${i.qty}</span>` : ''}
      </button>`;
    }
    const info = i.petInfo;
    const sid = i.effect?.set;
    return `<button class="pet-card ${i.equipped ? 'is-active' : ''}" data-item="${esc(i.id)}">
      <span class="pet-ico">${i.icon}</span>
      <b>${esc(i.name)}</b>
      ${sid && setsById?.[sid] ? `<span class="pet-set">${setsById[sid].icon} ${esc(setsById[sid].name)}</span>` : ''}
      <span class="pet-level">Ур. ${info?.level || 1}</span>
      <span class="pet-effect">${esc(info?.text || effectText(i.effect) || 'Помощник героя')}</span>
      ${info ? `<div class="pet-bar"><i style="width:${info.pct}%"></i></div>
        <span class="pet-xp">${info.nextAt ? `${info.xp} / ${info.nextAt} XP` : 'макс. уровень'}</span>` : ''}
      <span class="pet-state">${i.equipped ? 'В отряде' : 'Взять в отряд'}</span>
      ${i.qty > 1 ? `<span class="pet-qty">×${i.qty}</span>` : ''}
    </button>`;
  }

  function emptyInv(ico, title, text, page) {
    return `<div class="empty-state inv-empty"><span class="ico">${ico}</span><b>${title}</b><p>${text}</p>
      <button class="btn btn-small" data-goto-shop="${page}">В магазин →</button></div>`;
  }

  async function useItem(id) {
    const item = (await PQ.get('/api/inventory')).items.find(i => i.id === id);
    if (!item) return;
    const labels = { weapon: 'Экипировать', armor: 'Экипировать', pet: 'Взять в отряд / отправить отдыхать', cosmetic: 'Применить', consumable: 'Использовать', booster: 'Активировать' };
    const ok = await confirmDialog(item.name, `<b>${esc(item.icon)} ${esc(item.name)}</b><br>${esc(effectText(item.effect))}`, labels[item.category] || 'Использовать', item.category === 'consumable');
    if (!ok) return;
    try {
      const res = await PQ.post('/api/inventory/use', { productId: id });
      if (res.message) toast(res.message, 'gold');
      loaded.inventory = false; loaded.shop = false; loaded.dashboard = false;
      loaders.inventory();
    } catch (e) { toast(e.message, 'error'); }
  }

  /* ============================================================ SHOP */
  loaders.shop = async function () {
    const box = $('#shop-content');
    loading(box, 'Загрузка магазина...');
    try {
      const d = await PQ.get('/api/shop');
      renderShop(d);
    } catch (e) { errorBox(box, e, loaders.shop); }
  };

  function renderShop(d) {
    const box = $('#shop-content');
    const u = d.user || {};
    const products = d.products || [];
    const sets = d.sets || [];
    const setsById = Object.fromEntries(sets.map(s => [s.id, s]));
    const shown = shopFilter === 'all' ? products
      : shopFilter === 'set' ? products.filter(p => p.effect?.set)
        : products.filter(p => p.category === shopFilter);
    const ownedCount = products.filter(p => p.owned > 0).length;
    const activeSets = sets.filter(s => s.tier >= 2).length;
    const next = d.nextUnlock;
    box.innerHTML = `
      <section class="shop-hero">
        <div class="shop-hero-copy">
          <div class="tiny">Магазин героя</div>
          <h1>Снаряжение под твой курс</h1>
          <p>Предметы открываются по мере уроков. Собери оружие, броню и питомца одного сета — бонус станет сильнее.</p>
          <div class="shop-balance">
            <span class="balance-pill gold">💰 <b>${fmt(u.gold)}</b><small>золото</small></span>
            <span class="balance-pill gem">💎 <b>${fmt(u.gems)}</b><small>гемы</small></span>
            <span class="balance-pill soft">📖 <b>${d.lessonsDone || 0}</b><small>уроков</small></span>
          </div>
        </div>
        <div class="shop-hero-build">
          <div class="build-power">
            <span class="tiny">Сила героя</span>
            <b>${d.power || 0}</b>
          </div>
          <div class="build-chips">
            ${d.pet ? `<span>${d.pet.icon} ${esc(d.pet.name)} · ур. ${d.pet.level}</span>` : '<span>🐾 Питомец не выбран</span>'}
            <span>🧩 ${activeSets}/${sets.length} сетов</span>
            <span>📦 ${ownedCount}/${products.length} предметов</span>
          </div>
          ${next ? `<div class="next-unlock-card">
            <span class="tiny">Следующая цель</span>
            <b>${next.icon} ${esc(next.name)}</b>
            <small>Ещё ${next.unlockLeft} ${plural(next.unlockLeft, 'урок', 'урока', 'уроков')} · ${fmt(next.price)} 💰</small>
          </div>` : '<div class="next-unlock-card is-done">🎉 Все предметы открыты</div>'}
        </div>
      </section>

      <section class="set-board">
        <div class="section-head">
          <div><h2>Сеты снаряжения</h2><p>Три части одного сета дают усиленный бонус. Сет привязан к курсу.</p></div>
          <span class="section-note">${activeSets} из ${sets.length} активны</span>
        </div>
        <div class="set-grid">${sets.map(s => setCard(s, products)).join('')}</div>
      </section>

      <div class="shop-layout">
        <div>
          <div class="shop-toolbar">
            <div class="shop-filters">
              ${[['all', 'Все'], ['set', '🧩 Сеты'], ['weapon', '⚔️ Оружие'], ['armor', '🛡️ Броня'], ['pet', '🐾 Питомцы'], ['consumable', '☕ Расходники'], ['booster', '⚡ Бустеры'], ['cosmetic', '🎨 Косметика']].map(([id, label]) =>
                `<button class="filter-btn ${shopFilter === id ? 'active' : ''}" data-filter="${id}">${label}</button>`).join('')}
            </div>
            <span class="shop-count">${shown.length} товаров</span>
          </div>
          <div class="shop-grid">${shown.map(p => productCard(p, setsById)).join('') || '<div class="card"><p class="muted">В этой категории пока пусто.</p></div>'}</div>
        </div>

        <aside class="shop-side">
          <section class="card side-card">
            <div class="card-head"><h2>⚡ Твои бонусы</h2><a href="#inventory" class="tiny" data-goto="inventory">инвентарь →</a></div>
            ${bonusLine('⭐ Опыт', d.bonuses?.xpBonus, 'xp')}
            ${bonusLine('💰 Золото', d.bonuses?.goldBonus, 'gold')}
            ${bonusLine('⚔️ Урон', d.bonuses?.damage, 'dmg')}
            ${bonusLine('🛡️ Защита', d.bonuses?.defense, 'def')}
            <div class="side-boosters">${bonusChips(null, u.boosters)}</div>
          </section>

          <section class="card side-card">
            <div class="card-head"><h2>🧠 Как это работает</h2></div>
            <ul class="how-list">
              <li><b>Сеты</b><span>2 части дают первый бонус, 3 части — усиленный.</span></li>
              <li><b>Питомцы</b><span>Растут от решённых задач и усиливают perk.</span></li>
              <li><b>Расходники</b><span>Срабатывают сразу и тратятся из сумки.</span></li>
              <li><b>Бустеры</b><span>Удваивают XP или золото на время.</span></li>
            </ul>
          </section>

          <section class="card side-card collection-card">
            <div class="tiny muted">Коллекция</div>
            <b>${ownedCount} из ${products.length}</b>
            <div class="collection-bar"><i style="width:${pctOf(ownedCount, products.length)}%"></i></div>
            <p class="muted small">Собери все части сетов, чтобы получить максимальную силу героя.</p>
          </section>
        </aside>
      </div>`;

    $$('[data-filter]', box).forEach(btn => btn.addEventListener('click', () => {
      shopFilter = btn.dataset.filter; renderShop(d);
    }));
    $$('[data-goto]', box).forEach(b => b.addEventListener('click', e => { e.preventDefault(); go(b.dataset.goto); }));
    $$('[data-buy]', box).forEach(btn => btn.addEventListener('click', async () => {
      const p = products.find(x => x.id === btn.dataset.buy);
      if (!p) return;
      const ok = await confirmDialog('КУПИТЬ ' + p.name + '?', `${esc(p.icon)} <b>${esc(p.name)}</b><br>${esc(p.description || effectText(p.effect))}<br><br>Цена: <b>${fmt(p.price)} 💰</b>`, '💰 КУПИТЬ', false);
      if (!ok) return;
      btn.disabled = true;
      try {
        const res = await PQ.post('/api/shop/buy', { productId: p.id });
        toast(`✅ ${p.name} куплен!`, 'gold');
        if (res.unlocked?.length) toast(`🏅 ДОСТИЖЕНИЕ: ${res.unlocked.map(a => a.name).join(', ')}`, 'gold');
        loaded.shop = false; loaded.inventory = false; loaded.dashboard = false;
        loaders.shop();
      } catch (e) { toast(e.message, 'error'); btn.disabled = false; }
    }));
  }

  function setCard(s, products) {
    const list = products.filter(p => p.effect?.set === s.id);
    const unlocks = list.map(p => Number(p.unlockLessons) || 0);
    const from = unlocks.length ? Math.min(...unlocks) : 0;
    const to = unlocks.length ? Math.max(...unlocks) : 0;
    return `<article class="set-card ${s.tier >= 3 ? 'is-max' : s.tier >= 2 ? 'is-on' : ''}">
      <div class="set-head">
        <span class="set-ico">${s.icon}</span>
        <div class="set-meta"><b>${esc(s.name)}</b><small>${esc(s.course)} · уроки ${from}–${to}</small></div>
        <span class="set-tier">${s.count}/3</span>
      </div>
      ${setDots(s.count)}
      <div class="set-items">${list.map(p => `
        <span class="set-item ${p.owned > 0 ? 'is-owned' : ''} ${p.locked ? 'is-locked' : ''}" title="${esc(p.name)}${p.locked ? ` · откроется после ${p.unlockLessons} ${plural(p.unlockLessons, 'урока', 'уроков', 'уроков')}` : ''}">
          <span class="set-item-ico">${p.icon}</span>
          <small>${esc(p.name)}</small>
        </span>`).join('')}</div>
      <ul class="set-bonus-list">
        <li class="${s.tier >= 2 ? 'is-on' : ''}"><span>2/3</span>${esc(s.bonus2)}</li>
        <li class="${s.tier >= 3 ? 'is-on' : ''}"><span>3/3</span>${esc(s.bonus3)}</li>
      </ul>
    </article>`;
  }

  function productCard(p, setsById) {
    const chips = effectChips(p.effect);
    const set = p.effect?.set ? setsById[p.effect.set] : null;
    const ownedUnique = p.unique && p.owned > 0;
    const disabled = p.locked || ownedUnique || !p.affordable;
    const label = p.locked ? `🔒 ${p.unlockLeft} ур.` : ownedUnique ? '✓ Есть' : p.affordable ? 'Купить' : 'Не хватает';
    return `<article class="product-card ${rarityClass(p.rarity)} ${p.owned ? 'owned' : ''} ${p.locked ? 'is-locked' : ''}">
      <span class="product-rarity"></span>
      <div class="product-top">
        <span class="product-cat">${CAT_NAMES[p.category] || esc(p.category)}</span>
        <span class="rarity-tag">${rarityLabel[p.rarity] || 'Предмет'}</span>
      </div>
      ${set ? `<span class="product-set">${set.icon} ${esc(set.name)}</span>` : ''}
      <div class="product-icon">${p.icon}</div>
      <b class="product-name">${esc(p.name)}</b>
      <p class="product-effect">${esc(p.description || effectText(p.effect))}</p>
      <div class="product-chips">${chips.map(c => `<span>${esc(c)}</span>`).join('')}</div>
      ${p.locked ? `<span class="product-lock">Откроется после ${p.unlockLessons} ${plural(p.unlockLessons, 'урока', 'уроков', 'уроков')}</span>` : ''}
      <div class="product-footer">
        <span class="product-price">💰 ${fmt(p.price)}</span>
        <button class="product-buy" data-buy="${esc(p.id)}" ${disabled ? 'disabled' : ''}>${label}</button>
      </div>
      ${p.owned ? `<span class="owned-flag">${ownedUnique ? 'В коллекции' : `В сумке ×${p.owned}`}</span>` : ''}
    </article>`;
  }

  function bonusLine(label, value, cls) {
    const pct = Math.min(100, Math.round((Number(value) || 0) * 100));
    return `<div class="bonus-line bonus-${cls}">
      <div class="bonus-line-top"><span>${label}</span><b>+${pct}%</b></div>
      <div class="bonus-line-bar"><i style="width:${pct}%"></i></div>
    </div>`;
  }

  /* ============================================================ LEADERBOARD */
  loaders.leaderboard = async function () {
    const box = $('#leaderboard-content');
    loading(box, 'Загрузка рейтинга...');
    try {
      const d = await PQ.get('/api/leaderboard?limit=30');
      renderLeaderboard(d);
    } catch (e) { errorBox(box, e, loaders.leaderboard); }
  };

  function renderLeaderboard(d) {
    const box = $('#leaderboard-content');
    const leaders = d.leaders || [];
    const top = leaders.slice(0, 3);
    const rest = leaders.slice(3);
    box.innerHTML = `
      <section class="leader-hero">
        <div>
          <div class="tiny">Рейтинг</div>
          <h1>Таблица лидеров</h1>
          <p>Участников: ${fmt(d.total)}. XP начисляется за уроки, задания и практику.</p>
        </div>
        ${d.me ? `<div class="leader-me-card">
          <span class="tiny">Твоя позиция</span>
          <b>#${d.me.rank}</b>
          <span>${esc(d.me.nick)} · ${fmt(d.me.xp)} XP</span>
        </div>` : ''}
      </section>

      ${top.length ? `<div class="podium">
        ${podiumSlot(top[1], 'second')}
        ${podiumSlot(top[0], 'first')}
        ${podiumSlot(top[2], 'third')}
      </div>` : ''}

      <section class="card leader-list-card">
        <div class="card-head"><h2>Все участники</h2><span class="tag soft">${leaders.length} в списке</span></div>
        <div class="leaderboard-list">${rest.map(r => leaderRow(r, r.rank)).join('') || (top.length <= 3 ? '<p class="muted small">Пока только тройка лидеров.</p>' : '<p class="muted">Пока никого нет.</p>')}</div>
      </section>`;
  }

  function podiumSlot(r, place) {
    const placeLabel = { first: '1', second: '2', third: '3' }[place];
    if (!r) {
      return `<div class="podium-slot ${place} is-empty"><span class="podium-medal">${placeLabel}</span><div class="podium-avatar">—</div><b>Свободно</b><span>—</span></div>`;
    }
    return `<div class="podium-slot ${place} ${r.me ? 'is-me' : ''}">
      <span class="podium-medal">${r.rank === 1 ? '🥇' : r.rank === 2 ? '🥈' : '🥉'}</span>
      <div class="podium-avatar">${r.avatar || '🧙'}</div>
      <b>${esc(r.nick)}${r.me ? ' · ты' : ''}</b>
      <span>Ур. ${r.level} · ⭐ ${fmt(r.xp)} XP</span>
      <div class="podium-base">${r.rank}</div>
    </div>`;
  }
})();
