/* Python Quest — плеер урока: книга заклинаний, испытания, битвы с монстрами */
(function () {
  const { $, $$, esc, fmt, toast, codeBlock, diffTag, rewardModal, rewardToast, sound, confetti } = window.UI;
  const PQ = window.PQ;

  let data = null, pages = [], current = 0, progress = null, lessonId = null;
  const monsters = {};   // blockId → состояние боя

  const NPC = {
    theory: 'Читай внимательно, герой: эти знания пригодятся в бою! Листай страницы кнопками внизу.',
    quiz: 'Испытание из свитка! Ответ проверяет сам сервер — угадай логику, а не кнопку.',
    monster: 'Монстр кода! Напиши заклинание в редакторе и нажми ЗАПУСТИТЬ (Ctrl+Enter). Твой Python исполняется по-настоящему.',
    done: 'Все испытания пройдены! Забирай награду и вперёд, к следующему подземелью.',
  };

  async function init() {
    const user = await PQ.requireAuth();
    if (!user) return;
    window.UI.renderShell('lessons');
    window.UI.startPing();
    lessonId = PQ.params().get('id');
    if (!lessonId) { fail('Не указан id урока'); return; }
    try {
      data = await PQ.get('/api/lessons/' + lessonId);
    } catch (e) { fail(e.message); return; }
    progress = data.progress;
    if (data.locked) { renderLocked(); return; }
    renderHeader();
    buildPages();
    renderPages();
    goToPage(firstUnsolved());
    updateProgress();
    wireGlobal();
  }

  function fail(msg) {
    $('#lesson-root').innerHTML = `<div class="card"><div class="empty-state"><span class="ico">💀</span>
      <div class="pixel mb">УРОК НЕ ЗАГРУЗИЛСЯ</div><p>${esc(msg)}</p>
      <a class="btn btn-blue mt" href="index.html#lessons">◀ К КУРСАМ</a></div></div>`;
  }

  function renderLocked() {
    const c = data.course;
    $('#lesson-root').innerHTML = `<div class="card"><div class="empty-state"><span class="ico">🔒</span>
      <div class="pixel mb">ПОДЗЕМЕЛЬЕ ЗАПЕРТО</div>
      <p>Курс «${esc(c.title)}» открывается с ${c.requiredLevel} уровня.<br>Твой уровень: ${PQ.user.level}. Прокачайся в доступных курсах!</p>
      <a class="btn btn-yellow mt" href="index.html#lessons">◀ ВЫБРАТЬ ДРУГОЙ КУРС</a></div></div>`;
  }

  function renderHeader() {
    const l = data.lesson, c = data.course;
    document.title = `${l.title} — Python Quest`;
    $('#crumb-course').textContent = c ? c.title : 'КУРС';
    $('#crumb-course').href = 'index.html#lessons';
    $('#lesson-title').textContent = `${l.icon} ${l.title}`;
    const totalXp = l.blocks.reduce((s, b) => s + (b.data.xp || 0), 0);
    $('#lesson-meta').innerHTML = `
      <span>📖 ${data.position.index} / ${data.position.total}</span>
      <span>🧠 ${l.quizCount} ИСПЫТАНИЙ</span>
      <span>⚔️ ${l.monsterCount} МОНСТРОВ</span>
      ${diffTag(l.difficulty)}
      <span>🏆 +${totalXp} XP</span>`;
    $('#npc-text').textContent = NPC.theory;
    const totalGold = l.blocks.reduce((s, b) => s + (b.data.gold || 0), 0);
    $('#reward-quizzes').textContent = `+${l.blocks.filter(b => b.type.startsWith('quiz_')).reduce((s, b) => s + (b.data.xp || 0), 0)} XP`;
    $('#reward-gold').textContent = `+${totalGold} ЗОЛОТА`;
    $('#reward-total').textContent = `+${totalXp + 60} XP`;
  }

  /* ---------- разбиение на страницы ---------- */
  function buildPages() {
    pages = [];
    let buf = [], chapter = 'ГЛАВА', title = data.lesson.title, icon = data.lesson.icon;
    const flush = () => {
      if (!buf.length) return;
      pages.push({ kind: 'theory', blocks: buf, chapter, title, icon });
      buf = [];
    };
    data.lesson.blocks.forEach(b => {
      if (b.type === 'heading') {
        flush();
        chapter = b.data.chapter || 'ГЛАВА'; title = b.data.title || 'Тема'; icon = b.data.icon || '📖';
        buf.push(b);
      } else if (b.type === 'text' || b.type === 'code') {
        buf.push(b);
      } else if (b.type === 'monster') {
        flush();
        pages.push({ kind: 'monster', blocks: [b], chapter, title: b.data.name || 'Битва', icon: '⚔️' });
      } else if (b.type.startsWith('quiz_')) {
        flush();
        const label = window.Quizzes.LABELS[b.type] || ['🎯', 'Испытание'];
        pages.push({ kind: 'quiz', blocks: [b], chapter, title: label[1], icon: label[0] });
      }
    });
    flush();
    if (!pages.length) pages.push({ kind: 'theory', blocks: [], chapter: 'ГЛАВА', title: data.lesson.title, icon: '📖' });
  }

  function pageSolved(p) {
    if (p.kind === 'theory') return true;
    const b = p.blocks[0];
    return p.kind === 'monster' ? progress.defeated.includes(b.id) : progress.solved.includes(b.id);
  }

  function firstUnsolved() {
    const i = pages.findIndex(p => !pageSolved(p));
    return i < 0 ? 0 : i;
  }

  /* ---------- отрисовка ---------- */
  function renderPages() {
    $('#bookmarks').innerHTML = pages.map((p, i) =>
      `<div class="bookmark ${pageSolved(p) && p.kind !== 'theory' ? 'read' : ''}" data-page="${i}" title="${esc(p.title)}">${p.icon}</div>`).join('');
    $('#spell-dots').innerHTML = pages.map((p, i) =>
      `<div class="spell-dot ${pageSolved(p) && p.kind !== 'theory' ? 'read' : ''}" data-page="${i}"></div>`).join('');

    $('#spellbook-body').innerHTML = pages.map((p, i) => `
      <div class="spell-page" data-page="${i}">
        <div class="spell-chapter">◆ ${esc(p.chapter)} ◆</div>
        <div class="spell-title"><span class="ico">${p.icon}</span> ${esc(p.title)}</div>
        <div class="page-content" data-content="${i}"></div>
        <div class="spell-page-number">${i + 1}</div>
      </div>`).join('');

    pages.forEach((p, i) => {
      const box = $(`[data-content="${i}"]`);
      if (p.kind === 'theory') {
        box.innerHTML = p.blocks.map(b => {
          if (b.type === 'heading') return '';
          if (b.type === 'text') return `<div class="spell-text">${b.data.content || ''}</div>`;
          if (b.type === 'code') return codeBlock(b.data.code || '', b.data.title || 'ПРИМЕР') +
            (b.data.note ? `<div class="mini-note">${esc(b.data.note)}</div>` : '');
          return '';
        }).join('') || '<div class="spell-text">Пустая страница</div>';
      } else if (p.kind === 'quiz') {
        const b = p.blocks[0];
        window.Quizzes.mount(box, b, {
          solved: progress.solved.includes(b.id),
          check: async answer => {
            const res = await PQ.post(`/api/lessons/${lessonId}/check`, { blockId: b.id, answer });
            progress = res.progress;
            return { correct: res.correct, message: res.message };
          },
          onSolved: res => { afterSolve(res); markPageRead(i); },
          onWrong: res => { if (res.rewards?.hp) toast(`Ошибка! ${res.rewards.hp} HP`, 'error'); },
          onHint: () => getHint(b.id),
        });
      } else {
        renderMonster(box, p.blocks[0], i);
      }
    });

    $$('.bookmark').forEach(b => b.onclick = () => goToPage(+b.dataset.page));
    $$('.spell-dot').forEach(d => d.onclick = () => goToPage(+d.dataset.page));
  }

  /* ---------- монстр ---------- */
  function renderMonster(box, b, pageIndex) {
    const d = b.data;
    const defeated = progress.defeated.includes(b.id);
    const draft = progress.drafts[b.id];
    const code = draft !== undefined ? draft : (d.starterCode || '');
    const uid = 'm' + b.id;
    box.innerHTML = `
      <div class="monster-container">
        <div class="monster-card">
          <div class="monster-sprite ${defeated ? 'dead' : ''}" id="${uid}-sprite">${d.icon || '👹'}</div>
          <div class="monster-name">${esc(d.name || 'МОНСТР')}</div>
          <div class="monster-subtitle">${esc(d.difficulty || 'EASY')} · НАГРАДА: ${d.xp || 60} XP · ${d.testsCount || 0} ПРОВЕРОК</div>
          <div class="monster-hp"><div class="monster-hp-fill" id="${uid}-hp" style="width:${defeated ? 0 : 100}%"></div></div>
          <div class="monster-hp-text" id="${uid}-hptext">HP: ${defeated ? 0 : (d.hp || 100)} / ${d.hp || 100}</div>
        </div>
        <div class="editor-card">
          <div class="editor-header">
            <div class="editor-title">◆ PYTHON EDITOR ◆</div>
            <div class="editor-dots"><span class="dot-red"></span><span class="dot-yellow"></span><span class="dot-green"></span></div>
          </div>
          <div class="editor-task">
            <div class="editor-task-label">◆ ЗАДАНИЕ ◆</div>
            <div>${d.task || ''}</div>
          </div>
          <div class="editor-body">
            <div class="editor-gutter" id="${uid}-gutter">1</div>
            <textarea class="editor-textarea" id="${uid}-code" spellcheck="false" autocomplete="off">${esc(code)}</textarea>
          </div>
          <div class="editor-stdin">
            <label>STDIN (для input)</label>
            <input id="${uid}-stdin" value="${esc(d.stdin || '')}" placeholder="данные для input(), каждая строка — новый ввод">
          </div>
          <div class="editor-output">
            <div class="editor-output-label"><span>◆ ВЫВОД ◆</span><span id="${uid}-time"></span></div>
            <div class="editor-output-text" id="${uid}-out">&gt; Ожидание запуска заклинания...</div>
            <div class="test-list" id="${uid}-tests"></div>
          </div>
          <div class="editor-actions">
            <button class="btn" id="${uid}-run">▶ ЗАПУСТИТЬ (Ctrl+Enter)</button>
            <button class="btn btn-purple" id="${uid}-hint">💡 ПОДСКАЗКА (10 MP)</button>
            <button class="btn btn-yellow" id="${uid}-reset">↺ СБРОС</button>
            <button class="btn btn-ghost" id="${uid}-format">⇥ ОТСТУПЫ</button>
          </div>
          <div class="hint-box" id="${uid}-hintbox"><h3>💡 ПОДСКАЗКА МАГА</h3><p id="${uid}-hinttext"></p></div>
        </div>
      </div>`;

    const ta = $(`#${uid}-code`), gutter = $(`#${uid}-gutter`);
    const st = monsters[b.id] = { attempts: 0, defeated, uid, block: b, pageIndex };
    const syncGutter = () => {
      const n = ta.value.split('\n').length;
      gutter.textContent = Array.from({ length: n }, (_, i) => i + 1).join('\n');
    };
    syncGutter();
    ta.addEventListener('input', () => { syncGutter(); scheduleDraft(b.id, ta); });
    ta.addEventListener('scroll', () => gutter.scrollTop = ta.scrollTop);
    ta.addEventListener('keydown', e => {
      if (e.key === 'Tab') {
        e.preventDefault();
        const s = ta.selectionStart, en = ta.selectionEnd;
        ta.value = ta.value.slice(0, s) + '    ' + ta.value.slice(en);
        ta.selectionStart = ta.selectionEnd = s + 4;
        syncGutter(); scheduleDraft(b.id, ta);
      }
      if (e.key === 'Enter') {
        const s = ta.selectionStart;
        const line = ta.value.slice(0, s).split('\n').pop();
        const indent = (line.match(/^\s*/) || [''])[0] + (line.trimEnd().endsWith(':') ? '    ' : '');
        if (indent) {
          e.preventDefault();
          ta.value = ta.value.slice(0, s) + '\n' + indent + ta.value.slice(ta.selectionEnd);
          ta.selectionStart = ta.selectionEnd = s + 1 + indent.length;
          syncGutter();
        }
      }
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); runMonster(b.id); }
    });
    $(`#${uid}-run`).onclick = () => runMonster(b.id);
    $(`#${uid}-reset`).onclick = () => {
      ta.value = d.starterCode || ''; syncGutter(); scheduleDraft(b.id, ta);
      $(`#${uid}-out`).textContent = '> Код сброшен к началу';
      $(`#${uid}-tests`).innerHTML = '';
      toast('КОД СБРОШЕН ↺', 'info');
    };
    $(`#${uid}-format`).onclick = () => {
      ta.value = ta.value.split('\n').map(l => l.replace(/\t/g, '    ').replace(/\s+$/, '')).join('\n');
      syncGutter(); scheduleDraft(b.id, ta); toast('ОТСТУПЫ ПРИВЕДЕНЫ В ПОРЯДОК ⇥', 'info');
    };
    $(`#${uid}-hint`).onclick = async () => {
      try {
        const text = await getHint(b.id);
        $(`#${uid}-hinttext`).innerHTML = text;
        $(`#${uid}-hintbox`).classList.add('show');
      } catch (e) { toast(e.message, 'error'); }
    };
    if (defeated) {
      $(`#${uid}-out`).textContent = '> ✓ Монстр уже повержен. Можно экспериментировать с кодом!';
      $(`#${uid}-out`).className = 'editor-output-text output-success';
    }
  }

  let draftTimer = null;
  function scheduleDraft(blockId, ta) {
    clearTimeout(draftTimer);
    draftTimer = setTimeout(() => {
      PQ.post(`/api/lessons/${lessonId}/draft`, { blockId, code: ta.value }).catch(() => { });
    }, 1200);
  }

  async function runMonster(blockId) {
    const st = monsters[blockId];
    if (!st || st.running) return;
    const { uid, block } = st;
    const code = $(`#${uid}-code`).value;
    const out = $(`#${uid}-out`), tests = $(`#${uid}-tests`);
    st.running = true; st.attempts++;
    const runBtn = $(`#${uid}-run`);
    runBtn.disabled = true; runBtn.innerHTML = '<span class="spinner"></span> КОЛДУЕМ...';
    out.className = 'editor-output-text';
    out.textContent = '> Компиляция заклинания...';
    tests.innerHTML = '';
    try {
      const res = await PQ.post(`/api/lessons/${lessonId}/run`, {
        blockId, code, stdin: $(`#${uid}-stdin`).value,
      });
      const r = res.result;
      progress = res.progress || progress;
      $(`#${uid}-time`).textContent = r.durationMs ? `${r.durationMs} мс` : '';
      let text = r.stdout ? r.stdout : '';
      if (r.error) text += (text ? '\n' : '') + '✗ ' + r.error;
      if (!text) text = '(программа ничего не вывела)';
      out.textContent = text;
      out.className = 'editor-output-text ' + (r.success ? 'output-success' : (r.ok ? '' : 'output-error'));
      if (r.tests && r.tests.length) {
        tests.innerHTML = r.tests.map(t => `
          <div class="test-item ${t.ok ? 'ok' : 'fail'}">
            <span>${t.ok ? '✓' : '✗'}</span>
            <span>${esc(t.name)}${t.message ? `<span class="msg">${esc(t.message)}</span>` : ''}</span>
          </div>`).join('');
      }
      if (res.defeated) {
        defeatAnimation(st, res);
      } else if (r.success) {
        toast('КОД РАБОТАЕТ! МОНСТР УЖЕ ПОВЕРЖЕН РАНЕЕ ✓', 'info');
        sound.play('ok');
      } else {
        sound.play('bad');
        if (st.attempts === 3) toast('Совет: открой подсказку мага 💡', 'info');
        const sprite = $(`#${uid}-sprite`);
        sprite.classList.add('hit');
        setTimeout(() => sprite.classList.remove('hit'), 420);
      }
    } catch (e) {
      out.textContent = '✗ ' + e.message;
      out.className = 'editor-output-text output-error';
    } finally {
      st.running = false;
      runBtn.disabled = false; runBtn.innerHTML = '▶ ЗАПУСТИТЬ (Ctrl+Enter)';
    }
  }

  function defeatAnimation(st, res) {
    const { uid, block } = st;
    const sprite = $(`#${uid}-sprite`);
    sprite.classList.add('hit');
    sound.play('hit');
    setTimeout(() => {
      $(`#${uid}-hp`).style.width = '0%';
      $(`#${uid}-hptext`).textContent = `HP: 0 / ${block.data.hp || 100}`;
    }, 260);
    setTimeout(() => {
      sprite.classList.remove('hit'); sprite.classList.add('dead');
      st.defeated = true;
      markPageRead(st.pageIndex);
      updateProgress();
      const extra = res.result.raidDamage ? `<br>Рейд-боссу нанесено ${res.result.raidDamage} урона! 🐲` : '';
      rewardModal({
        icon: '⚔️', title: 'МОНСТР ПОВЕРЖЕН!',
        text: `Ты победил «${esc(block.data.name)}» настоящим Python-кодом!${extra}`,
        rewards: res.rewards, unlocked: res.unlocked || [],
        onOk: () => { if (current < pages.length - 1) goToPage(current + 1); else tryFinish(); },
      });
    }, 900);
  }

  /* ---------- общее ---------- */
  async function getHint(blockId) {
    const res = await PQ.post(`/api/lessons/${lessonId}/hint`, { blockId });
    if (res.cost) toast(`ПОДСКАЗКА ОТКРЫТА · -${res.cost} MP`, 'info');
    else if (res.freeTicket) toast('ИСПОЛЬЗОВАНА ШПАРГАЛКА 📄', 'info');
    return res.hint;
  }

  function afterSolve(res) {
    progress = res.progress || progress;
    updateProgress();
    rewardToast(res.rewards, '🧠 ');
    if (res.unlocked?.length) {
      rewardModal({ icon: res.unlocked[0].icon, title: 'ДОСТИЖЕНИЕ ОТКРЫТО!', text: res.unlocked.map(a => esc(a.name)).join(', '), rewards: res.rewards, unlocked: res.unlocked });
    }
    confetti(14);
  }

  function markPageRead(i) {
    $(`.bookmark[data-page="${i}"]`)?.classList.add('read');
    $(`.spell-dot[data-page="${i}"]`)?.classList.add('read');
  }

  function updateProgress() {
    const total = progress.total || 0, done = progress.done || 0;
    const pct = total ? Math.round(done / total * 100) : 0;
    $('#lesson-progress').style.width = pct + '%';
    $('#lesson-progress-text').textContent = `ПРОГРЕСС: ${done} / ${total}`;
    const quizTotal = data.lesson.blocks.filter(b => b.type.startsWith('quiz_')).length;
    $('#knowledge-badge').textContent = `🧠 ${progress.solved.length}/${quizTotal}`;
    const finish = $('#finish-btn');
    if (finish) {
      finish.disabled = done < total;
      finish.textContent = done >= total ? '🏆 ЗАВЕРШИТЬ УРОК' : `🔒 ОСТАЛОСЬ: ${total - done}`;
    }
  }

  function goToPage(i) {
    if (i < 0 || i >= pages.length) return;
    current = i;
    $$('.spell-page').forEach(p => p.classList.toggle('active', +p.dataset.page === i));
    $$('.bookmark').forEach(b => b.classList.toggle('active', +b.dataset.page === i));
    $$('.spell-dot').forEach(d => d.classList.toggle('active', +d.dataset.page === i));
    $('#page-indicator').textContent = `${i + 1} / ${pages.length}`;
    $('#prev-page').disabled = i === 0;
    const next = $('#next-page');
    next.textContent = i === pages.length - 1 ? '🏆 К НАГРАДЕ' : 'ДАЛЕЕ ▶';
    next.classList.toggle('skip', i === pages.length - 1);
    const p = pages[i];
    $('#npc-text').textContent = progress.done >= progress.total ? NPC.done : NPC[p.kind] || NPC.theory;
    $('#spellbook-container').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  async function tryFinish() {
    if (progress.done < progress.total) {
      toast(`Сначала закрой все испытания: осталось ${progress.total - progress.done}`, 'error');
      const i = pages.findIndex(p => !pageSolved(p));
      if (i >= 0) goToPage(i);
      return;
    }
    try {
      const res = await PQ.post(`/api/lessons/${lessonId}/complete`);
      progress = res.progress;
      updateProgress();
      rewardModal({
        icon: '🎓', title: 'УРОК ПРОЙДЕН!',
        text: `«${esc(data.lesson.title)}» завершён${res.perfect ? ' без подсказок — идеально!' : '!'}${res.nextId ? '<br>Следующее подземелье открыто.' : '<br>Это был последний урок курса. Ты легенда!'}`,
        rewards: res.rewards, unlocked: res.unlocked || [],
        okLabel: res.nextId ? '▶ СЛЕДУЮЩИЙ УРОК' : '🏰 В ГИЛЬДИЮ',
        onOk: () => { location.href = res.nextId ? `lesson.html?id=${res.nextId}` : 'index.html#lessons'; },
      });
    } catch (e) { toast(e.message, 'error'); }
  }

  function wireGlobal() {
    $('#prev-page').onclick = () => goToPage(current - 1);
    $('#next-page').onclick = () => { if (current === pages.length - 1) tryFinish(); else goToPage(current + 1); };
    $('#finish-btn').onclick = tryFinish;
    document.addEventListener('keydown', e => {
      if (e.target.tagName === 'TEXTAREA' || e.target.tagName === 'INPUT') return;
      if (e.key === 'ArrowRight') goToPage(current + 1);
      if (e.key === 'ArrowLeft') goToPage(current - 1);
    });
    const prev = data.prevId, next = data.nextId;
    $('#lesson-nav').innerHTML = `
      ${prev ? `<a class="btn btn-ghost btn-small" href="lesson.html?id=${prev}">◀ ПРЕДЫДУЩИЙ УРОК</a>` : ''}
      <a class="btn btn-blue btn-small" href="index.html#lessons">📚 ВСЕ КУРСЫ</a>
      ${next ? `<a class="btn btn-ghost btn-small" href="lesson.html?id=${next}">СЛЕДУЮЩИЙ УРОК ▶</a>` : ''}`;
  }

  document.addEventListener('DOMContentLoaded', init);
})();
