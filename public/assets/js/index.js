<<<<<<< HEAD
/* Python Quest — главная страница-гильдия: дашборд, курсы, квесты, инвентарь, магазин, рейтинг */
=======
/* Python Quest — кабинет: дашборд, курсы, задания, инвентарь, магазин, рейтинг */
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
(function () {
  const { $, $$, esc, fmt, toast, loading, errorBox, diffTag, confirm: confirmDialog, overlay } = window.UI;
  const PQ = window.PQ;

<<<<<<< HEAD
  const PAGES = ['dashboard', 'lessons', 'quests', 'inventory', 'shop', 'leaderboard'];
=======
  const PAGES = ['dashboard', 'quests', 'inventory', 'shop', 'leaderboard'];
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
  const loaders = {};
  const loaded = {};
  let currentPage = 'dashboard';
  let user = null;
  let coursesCache = null;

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

    $$('.nav-btn[data-page]').forEach(btn => {
      btn.addEventListener('click', e => {
        e.preventDefault();
        go(btn.dataset.page);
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
    if (updateHash) history.replaceState(null, '', '#' + page);
    window.scrollTo({ top: 0, behavior: 'smooth' });
    if (!loaded[page]) {
      loaded[page] = true;
      loaders[page]();
    }
  }

  const bar = (val, max, cls = 'bar-xp') => {
    const pct = Math.max(0, Math.min(100, (Number(val || 0) / (Number(max) || 1)) * 100));
    return `<div class="bar ${cls}"><div class="bar-fill" style="width:${pct}%"></div></div>`;
  };

  function pageTitle(text, sub) {
    return `<h1 class="page-title">${text}</h1>${sub ? `<p class="lead">${sub}</p>` : ''}`;
  }

  /* ============================================================ DASHBOARD */
  loaders.dashboard = async function () {
    const box = $('#dashboard-content');
<<<<<<< HEAD
    loading(box, 'Загрузка гильдии...');
=======
    loading(box, 'Загрузка кабинета...');
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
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
    const dailyDone = (d.dailies || []).filter(x => x.done).length;
    const dailyPct = d.dailies?.length ? Math.round(dailyDone / d.dailies.length * 100) : 0;

    box.innerHTML = `
<<<<<<< HEAD
      ${pageTitle(`🏰 ДОБРО ПОЖАЛОВАТЬ, <span class="js-hero-name">${esc(u.nick)}</span>!`)}
=======
      ${pageTitle(`👋 ПРИВЕТ, <span class="js-hero-name">${esc(u.nick)}</span>!`)}
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
      ${cont ? `
      <div class="card continue-card">
        <div class="continue-header">
          <div>
            <div class="continue-label">🎓 ПРОДОЛЖИТЬ ОБУЧЕНИЕ</div>
            <div class="continue-course">${esc(cont.courseIcon)} ${esc(cont.courseTitle)}</div>
          </div>
          <a class="btn" href="lesson.html?id=${cont.lessonId}">▶ ПРОДОЛЖИТЬ</a>
        </div>
        <div class="continue-info">${esc(cont.lessonIcon)} Урок ${cont.position} из ${cont.total} · ${esc(cont.lessonTitle)}</div>
        <div style="margin-top:10px">${bar(cont.pct, 100, 'bar-xp')}</div>
        <div class="continue-percent">ПРОГРЕСС УРОКА: ${cont.pct}% · ЗАДАНИЙ ${cont.done}/${cont.totalBlocks}</div>
      </div>` : ''}

      <div class="stats-grid">
        <div class="stat-card stat-xp"><div class="stat-icon">⭐</div><div class="stat-value">${fmt(d.today.xp)}</div><div class="stat-label">XP СЕГОДНЯ</div></div>
        <div class="stat-card stat-time"><div class="stat-icon">⏱</div><div class="stat-value">${fmt(d.today.minutes)}</div><div class="stat-label">МИНУТ</div></div>
        <div class="stat-card stat-tasks"><div class="stat-icon">✅</div><div class="stat-value">${fmt(d.today.tasks)}</div><div class="stat-label">ЗАДАЧ СЕГОДНЯ</div></div>
        <div class="stat-card stat-level"><div class="stat-icon">🎯</div><div class="stat-value">${u.level}</div><div class="stat-label">УРОВЕНЬ</div><div class="stat-sub">→ ${u.level + 1} (${fmt(u.toNext)} XP)</div></div>
      </div>

      <div class="dashboard-grid">
        <div class="card daily-card">
          <div class="daily-header">
            <h2 style="margin:0;padding:0;border:none">✅ ЗАДАНИЯ ДНЯ</h2>
            <div class="daily-progress-badge">${dailyDone} / ${d.dailies.length}</div>
          </div>
          ${bar(dailyPct, 100, 'bar-xp')}
          <div class="daily-compact-list mt">
            ${(d.dailies || []).map(q => dailyCompact(q)).join('')}
          </div>
        </div>

        <div class="dashboard-right">
          <div class="card streak-card">
            <h2>🔥 СЕРИЯ</h2>
            <div class="streak-value">${u.streak} <span style="font-size:14px;color:#666">дн. подряд</span></div>
            <div class="streak-calendar">${(d.streak || []).map(s =>
              `<div class="streak-day ${s.active ? 'active' : ''} ${s.today ? 'today' : ''}" title="${s.day}: ${s.xp} XP">${s.label}</div>`).join('')}</div>
            <div class="streak-hint">${u.streak > 0 ? 'Не прерывай серию!' : 'Зайди завтра, чтобы начать серию!'}</div>
          </div>

          <div class="card plan-card">
            <h2>📅 ПЛАН НЕДЕЛИ</h2>
            ${(d.weekPlan || []).map(p => `
              <div class="plan-item ${p.done ? 'done' : ''}">
                <div class="plan-check">${p.done ? '✓' : ''}</div>
                <div class="plan-text">${esc(p.title)}</div>
                <div class="plan-progress">${p.progress}/${p.target}</div>
              </div>`).join('')}
          </div>
        </div>
      </div>

      <div class="dashboard-grid">
        <div class="card leaderboard-card">
<<<<<<< HEAD
          <div class="flex-between"><h2 style="margin:0;padding:0;border:none">🏆 ТОП ГИЛЬДИИ</h2><a class="btn btn-blue btn-small" href="#leaderboard" data-goto="leaderboard">ВЕСЬ РЕЙТИНГ</a></div>
          <div class="leaderboard-list mt">${(d.top || []).map((r, i) => leaderRow(r, i + 1)).join('')}</div>
        </div>
        <div class="card">
          <h2>⚔️ РЕЙД-БОСС</h2>
          <div class="center"><div class="boss-monster" style="font-size:58px">${d.raid.icon}</div>
          <div class="boss-name" style="font-size:12px">${esc(d.raid.name)}</div>
          <div class="boss-hp" style="height:20px"><div class="boss-hp-fill" style="width:${d.raid.pct}%"></div></div>
          <div class="boss-hp-text">HP: ${fmt(d.raid.hp)} / ${fmt(d.raid.hpMax)} · ТВОЙ УРОН: ${fmt(d.raid.myDamage)}</div>
          <a class="btn btn-red mt" href="#quests" data-goto="quests">К КВЕСТАМ</a></div>
=======
          <div class="flex-between"><h2 style="margin:0;padding:0;border:none">🏆 РЕЙТИНГ</h2><a class="btn btn-blue btn-small" href="#leaderboard" data-goto="leaderboard">ВЕСЬ РЕЙТИНГ</a></div>
          <div class="leaderboard-list mt">${(d.top || []).map((r, i) => leaderRow(r, i + 1)).join('')}</div>
        </div>
        <div class="card">
          <h2>🚀 БЫСТРЫЙ СТАРТ</h2>
          <p class="muted" style="margin:6px 0 4px">Продолжите урок, потренируйте задание ЕГЭ или поэкспериментируйте в песочнице.</p>
          <div class="btn-row mt" style="flex-direction:column;align-items:stretch">
            <a class="btn" href="courses.html">📚 Курсы</a>
            <a class="btn btn-purple" href="practice.html">🧠 Тренажёр ЕГЭ</a>
            <a class="btn btn-ghost" href="playground.html">💻 Песочница</a>
          </div>
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
        </div>
      </div>`;

    $$('[data-goto]', box).forEach(b => b.addEventListener('click', e => { e.preventDefault(); go(b.dataset.goto); }));
    bindDailyClaims(box, loaders.dashboard);
  }

  function dailyCompact(q) {
    const canClaim = q.done && !q.claimed;
    return `<div class="daily-compact ${q.claimed ? 'done' : ''}">
      <div class="daily-check">${q.claimed ? '✓' : (q.done ? '!' : '')}</div>
      <div class="daily-info">
        <div class="daily-title">${esc(q.title)}</div>
        <div class="daily-meta">
          <span>${q.progress}/${q.target}</span>
          <span class="reward">+${q.reward.xp} XP</span>
          <span class="reward reward-gold">+${q.reward.gold} 💰</span>
          ${canClaim ? `<button class="btn btn-small" data-claim-daily="${esc(q.code)}">ЗАБРАТЬ</button>` : ''}
        </div>
        <div class="mt" style="margin-top:6px">${bar(q.progress, q.target, 'bar-xp')}</div>
      </div>
    </div>`;
  }

  function bindDailyClaims(root, reload) {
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
  }

  function leaderRow(r, rank) {
    const medal = rank === 1 ? '🥇' : rank === 2 ? '🥈' : rank === 3 ? '🥉' : rank;
    return `<div class="leader-row ${r.me ? 'me' : ''}">
      <div class="leader-rank">${medal}</div>
      <div class="leader-avatar">${r.avatar || '🧙'}</div>
      <div class="leader-info">
        <div class="leader-name">${esc(r.nick)}${r.me ? ' <span style="color:var(--green);font-size:9px">(ТЫ)</span>' : ''}</div>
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
<<<<<<< HEAD
      ${pageTitle('📚 ДОСТУПНЫЕ КУРСЫ', 'Выбери подземелье и начни путешествие в мир Python.')}
=======
      ${pageTitle('📚 ДОСТУПНЫЕ КУРСЫ', 'Выберите курс по теме и уровню.')}
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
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
<<<<<<< HEAD
              <div class="dungeon-meta"><span>🧠 ${l.quizCount}</span><span>⚔️ ${l.monsterCount}</span><span>🏆 +${l.xpTotal} XP</span></div>
=======
              <div class="dungeon-meta"><span>🧠 ${l.quizCount}</span><span>💻 ${l.monsterCount}</span><span>🏆 +${l.xpTotal} XP</span></div>
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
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

  /* ============================================================ QUESTS */
  loaders.quests = async function () {
    const box = $('#quests-content');
<<<<<<< HEAD
    loading(box, 'Загрузка квестов...');
=======
    loading(box, 'Загрузка заданий...');
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    try {
      const d = await PQ.get('/api/quests');
      renderQuests(d);
    } catch (e) {
      errorBox(box, e, loaders.quests);
    }
  };

  function renderQuests(d) {
    const box = $('#quests-content');
    const dailyDone = (d.dailies || []).filter(x => x.done).length;
    box.innerHTML = `
<<<<<<< HEAD
      ${pageTitle('⚔️ КВЕСТЫ И РЕЙДЫ')}
      <div class="card quest-boss">
        <h2>🔥 АКТИВНЫЙ РЕЙД-БОСС</h2>
        <div class="boss-monster">${d.raid.icon}</div>
        <div class="boss-name">${esc(d.raid.name)}</div>
        <p>Решай испытания и побеждай монстров кода, чтобы нанести урон боссу гильдии!</p>
        <div class="boss-hp"><div class="boss-hp-fill" style="width:${d.raid.pct}%"></div></div>
        <div class="boss-hp-text">HP БОССА: ${fmt(d.raid.hp)} / ${fmt(d.raid.hpMax)} · ТВОЙ УРОН: ${fmt(d.raid.myDamage)}</div>
      </div>
=======
      ${pageTitle('🎯 ЗАДАНИЯ')}
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4

      <div class="card">
        <div class="daily-header"><h2 style="margin:0;padding:0;border:none">📜 ЗАДАНИЯ ДНЯ</h2><div class="daily-progress-badge">${dailyDone} / ${d.dailies.length}</div></div>
        <div class="daily-list">${d.dailies.map(q => `
          <div class="daily ${q.claimed ? 'done' : ''}">
            <div class="daily-check">${q.claimed ? '✓' : (q.done ? '!' : '')}</div>
            <div class="daily-info">
              <div class="daily-title">${esc(q.title)}</div>
              <div class="daily-meta"><span>${q.progress}/${q.target}</span>
                <span class="reward">+${q.reward.xp} XP</span><span class="reward reward-gold">+${q.reward.gold} 💰</span>
                ${q.done && !q.claimed ? `<button class="btn btn-small" data-claim-daily="${esc(q.code)}">ЗАБРАТЬ</button>` : ''}
              </div>
              <div style="margin-top:8px">${bar(q.progress, q.target, 'bar-xp')}</div>
            </div>
          </div>`).join('')}</div>
      </div>

      <h2 class="section-title">🎯 КАМПАНИЯ</h2>
      <div class="dungeon-grid">${(d.campaign || []).map(q => `
        <div class="dungeon">
          <div class="dungeon-banner">${q.icon}</div>
          <div class="dungeon-body">
            <div class="dungeon-title">${esc(q.difficulty)} · ${q.progress}/${q.target}</div>
            <div class="dungeon-desc">${esc(q.title)}</div>
            <div class="dungeon-text">${esc(q.description)}</div>
            <div class="dungeon-meta"><span class="reward">+${q.reward.xp} XP</span><span class="reward reward-gold">+${q.reward.gold} 💰</span></div>
            <div class="dungeon-progress"><div style="width:${Math.min(100, q.progress / q.target * 100)}%"></div></div>
            ${q.claimed ? '<button class="btn" disabled>✓ ПОЛУЧЕНО</button>' :
              q.done ? `<button class="btn btn-yellow" data-claim-quest="${esc(q.code)}">🎁 ЗАБРАТЬ НАГРАДУ</button>` :
                '<button class="btn btn-dark" disabled>В ПРОЦЕССЕ</button>'}
          </div>
        </div>`).join('')}</div>`;
    bindDailyClaims(box, loaders.quests);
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

  /* ============================================================ INVENTORY */
  loaders.inventory = async function () {
    const box = $('#inventory-content');
    loading(box, 'Загрузка инвентаря...');
    try {
      const d = await PQ.get('/api/inventory');
      renderInventory(d);
    } catch (e) { errorBox(box, e, loaders.inventory); }
  };

  const CAT_NAMES = { weapon: '⚔️ ОРУЖИЕ', armor: '🛡️ БРОНЯ', consumable: '☕ РАСХОДНИК', pet: '🐾 ПИТОМЕЦ', cosmetic: '🎨 КОСМЕТИКА', booster: '⚡ БУСТЕР' };

  function effectText(eff) {
    if (!eff) return '';
    const out = [];
<<<<<<< HEAD
    if (eff.damage) out.push(`+${Math.round(eff.damage * 100)}% урона`);
    if (eff.defense) out.push(`-${Math.round(eff.defense * 100)}% урона по HP`);
    if (eff.xpBonus) out.push(`+${Math.round(eff.xpBonus * 100)}% XP`);
    if (eff.heal) out.push(`${eff.heal > 0 ? '+' : ''}${eff.heal} HP`);
    if (eff.mana) out.push(`+${eff.mana} MP`);
=======
    if (eff.damage) out.push(`+${Math.round(eff.damage * 100)}% к практике`);
    if (eff.defense) out.push(`−${Math.round(eff.defense * 100)}% штрафа за ошибку`);
    if (eff.xpBonus) out.push(`+${Math.round(eff.xpBonus * 100)}% XP`);
    if (eff.heal) out.push(`${eff.heal > 0 ? '+' : ''}${eff.heal} здоровья`);
    if (eff.mana) out.push(`+${eff.mana} энергии`);
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    if (eff.boost) out.push(`бустер «${eff.boost}»${eff.seconds ? ' на ' + Math.round(eff.seconds / 60) + ' мин' : ''}`);
    if (eff.freeHint) out.push('бесплатная подсказка');
    if (eff.hatch) out.push('из яйца вылупится питомец');
    if (eff.avatar) out.push('новый аватар');
    if (eff.shield) out.push('защита серии');
    return out.join(', ');
  }

  function renderInventory(d) {
    const box = $('#inventory-content');
    const items = d.items || [];
    const pets = items.filter(i => i.category === 'pet');
    const gear = items.filter(i => ['weapon', 'armor', 'cosmetic', 'booster'].includes(i.category));
    const consumables = items.filter(i => i.category === 'consumable');
    const b = d.bonuses || {};
    box.innerHTML = `
      ${pageTitle('🎒 ИНВЕНТАРЬ ГЕРОЯ')}
      <div class="card">
        <div class="flex-between"><h2 style="margin:0;padding:0;border:none">🐾 ПИТОМЦЫ</h2><span class="tag">БОНУСЫ: +${Math.round((b.xpBonus || 0) * 100)}% XP · +${Math.round((b.damage || 0) * 100)}% УРОНА</span></div>
        ${pets.length ? `<div class="pets mt">${pets.map(i => `
          <div class="pet ${i.equipped ? 'active' : ''}" data-item="${esc(i.id)}">
            <div class="pet-icon">${i.icon}</div>
            <div class="pet-name">${esc(i.name)}</div>
            <div class="pet-level">${i.equipped ? 'В ОТРЯДЕ' : effectText(i.effect) || 'НА СКАМЕЙКЕ'}</div>
            <button class="btn btn-small ${i.equipped ? 'btn-red' : ''} mt">${i.equipped ? 'ОТПРАВИТЬ ОТДЫХАТЬ' : 'ВЗЯТЬ В ОТРЯД'}</button>
          </div>`).join('')}</div>` : '<div class="empty-state"><span class="ico">🥚</span><p>Питомцев пока нет. Купи яйцо в магазине!</p></div>'}
      </div>

      <div class="card">
        <h2>🎒 СНАРЯЖЕНИЕ И БУСТЕРЫ</h2>
        ${gear.length ? `<div class="inv-grid">${gear.map(i => `
          <div class="inv-item ${i.equipped ? 'equipped' : ''}" data-item="${esc(i.id)}" title="${esc(effectText(i.effect))}">
            <span class="rarity rarity-${esc(i.rarity)}"></span>${i.icon}<small>${esc(i.name)}</small>
            ${i.qty > 1 ? `<span class="qty">×${i.qty}</span>` : ''}
            <div class="mini-note" style="margin-top:4px">${i.equipped ? '✓ ЭКИПИРОВАНО' : 'КЛИК — ИСПОЛЬЗОВАТЬ'}</div>
          </div>`).join('')}</div>` : '<p class="muted">Пока пусто.</p>'}
      </div>

      <div class="card">
        <h2>☕ РАСХОДНИКИ</h2>
        ${consumables.length ? `<div class="inv-grid">${consumables.map(i => `
          <div class="inv-item" data-item="${esc(i.id)}" title="${esc(effectText(i.effect))}">
            <span class="rarity rarity-${esc(i.rarity)}"></span>${i.icon}<small>${esc(i.name)}</small>
            <span class="qty">×${i.qty}</span>
            <div class="mini-note" style="margin-top:4px">КЛИК — ИСПОЛЬЗОВАТЬ</div>
          </div>`).join('')}</div>` : '<p class="muted">Расходников нет.</p>'}
      </div>

      <div class="card">
        <h2>🏅 ДОСТИЖЕНИЯ <span class="tag">${(d.achievements || []).filter(a => a.unlocked).length}/${(d.achievements || []).length}</span></h2>
        <div class="achievements">${(d.achievements || []).map(a => `
          <div class="achievement ${a.unlocked ? '' : 'locked'}">
            <div class="ach-icon">${a.icon}</div>
            <div class="ach-info"><div class="ach-name">${esc(a.name)}</div><div class="ach-desc">${esc(a.description)}</div>
            <div class="ach-desc">Цель: ${a.target}${a.unlocked ? ' · ✓ ОТКРЫТО' : ''}</div></div>
          </div>`).join('')}</div>
      </div>`;

    $$('[data-item]', box).forEach(el => {
      el.addEventListener('click', () => useItem(el.dataset.item));
    });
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
      loaded.inventory = false; loaders.inventory();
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

  let shopFilter = 'all';
  function renderShop(d) {
    const box = $('#shop-content');
    const u = d.user;
    const products = d.products || [];
    const shown = shopFilter === 'all' ? products : products.filter(p => p.category === shopFilter);
    box.innerHTML = `
      ${pageTitle('🏪 МАГАЗИН ГЕРОЯ')}
      <div class="shop-balance">
        <div class="balance-item"><span class="balance-icon">💰</span><div><div class="balance-label">ЗОЛОТО</div><div class="balance-value">${fmt(u.gold)}</div></div></div>
        <div class="balance-item"><span class="balance-icon">💎</span><div><div class="balance-label">ГЕМЫ</div><div class="balance-value">${fmt(u.gems)}</div></div></div>
      </div>
      ${d.bonuses && (d.bonuses.xpBonus || d.bonuses.damage || d.bonuses.defense) ? `<div class="card card-tight"><b>Активные бонусы:</b> +${Math.round((d.bonuses.xpBonus || 0) * 100)}% XP · +${Math.round((d.bonuses.damage || 0) * 100)}% урона · -${Math.round((d.bonuses.defense || 0) * 100)}% входящего урона</div>` : ''}
      <div class="shop-filters">
        ${[['all', 'ВСЕ'], ['weapon', '⚔️ ОРУЖИЕ'], ['armor', '🛡️ БРОНЯ'], ['consumable', '☕ РАСХОДНИКИ'], ['pet', '🐾 ПИТОМЦЫ'], ['cosmetic', '🎨 КОСМЕТИКА'], ['booster', '⚡ БУСТЕРЫ']].map(([id, label]) =>
          `<button class="filter-btn ${shopFilter === id ? 'active' : ''}" data-filter="${id}">${label}</button>`).join('')}
      </div>
      <div class="shop-grid">${shown.map(p => `
        <div class="product-card ${p.owned ? 'owned' : ''}">
          <div class="product-rarity rarity-${esc(p.rarity)}"></div>
          <div class="product-icon">${p.icon}</div>
          <div class="product-name">${esc(p.name)}</div>
          <div class="product-category">${CAT_NAMES[p.category] || esc(p.category)}</div>
          <div class="product-effect">${esc(p.description || effectText(p.effect))}</div>
          <div class="product-footer">
            <div class="product-price">💰 ${fmt(p.price)}</div>
            <button class="product-buy" data-buy="${esc(p.id)}" ${(!p.affordable || p.owned && p.category !== 'consumable') ? 'disabled' : ''}>
              ${p.owned ? '✓ ЕСТЬ' : (p.affordable ? 'КУПИТЬ' : 'НЕ ХВАТАЕТ')}
            </button>
          </div>
          ${p.owned ? `<div class="mini-note">В инвентаре: ×${p.owned}</div>` : ''}
        </div>`).join('') || '<div class="card"><p class="muted">В этой категории пока пусто.</p></div>'}</div>`;

    $$('[data-filter]', box).forEach(btn => btn.addEventListener('click', () => {
      shopFilter = btn.dataset.filter; renderShop(d);
    }));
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
        loaded.shop = false; loaders.shop();
      } catch (e) { toast(e.message, 'error'); btn.disabled = false; }
    }));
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
    box.innerHTML = `
<<<<<<< HEAD
      ${pageTitle('🏆 ТАБЛИЦА ЛИДЕРОВ', `Всего героев в гильдии: ${fmt(d.total)}`)}
=======
      ${pageTitle('🏆 ТАБЛИЦА ЛИДЕРОВ', `Всего участников: ${fmt(d.total)}`)}
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
      ${d.me ? `<div class="card card-dark"><div class="flex-between"><div><h2 style="margin:0;border:none">ТВОЯ ПОЗИЦИЯ</h2><p style="font-size:18px">Место #${d.me.rank} · ${esc(d.me.nick)}</p></div><div class="stat-value" style="color:var(--accent)">⭐ ${fmt(d.me.xp)} XP</div></div></div>` : ''}
      <div class="card">
        <div class="leaderboard-list">${(d.leaders || []).map(r => leaderRow(r, r.rank)).join('') || '<p class="muted">Пока никого нет.</p>'}</div>
      </div>`;
  }
})();
