/* Python Quest — пошаговый плеер урока: теория, примеры, задания и практика */
(function () {
  const { $, $$, esc, toast, codeBlock, diffTag, rewardModal, rewardToast, sound, confetti } = window.UI;
  const PQ = window.PQ;

  let data = null, pages = [], current = 0, progress = null, lessonId = null;
  const practice = {}; // blockId → состояние практики
  const readPages = new Set(); // прочитанные шаги теории и примеров

  const plural = (n, one, few, many) => {
    const m = n % 100, k = n % 10;
    if (m >= 11 && m <= 14) return many;
    if (k === 1) return one;
    if (k >= 2 && k <= 4) return few;
    return many;
  };

  const KIND_LABEL = { text: 'Теория', visual: 'Схема', code: 'Пример кода', quiz: 'Задание', practice: 'Практика' };

  const TIPS = {
    text: 'Прочитай объяснение и переходи к следующему шагу.',
    visual: 'Рассмотри схему и запомни главное — она пригодится в заданиях.',
    code: 'Разбери пример построчно. Код можно скопировать в песочницу.',
    quiz: 'Ответь на задание — правильность проверит сервер.',
    practice: 'Напиши код и нажми «Запустить». Проверки выполнятся автоматически.',
    done: 'Все задания выполнены. Заверши урок и забери награду.',
  };

  async function init() {
    const user = await PQ.requireAuth();
    if (!user) return;
    window.UI.renderShell('lesson');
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
    goToPage(startPage());
    updateProgress();
    wireGlobal();
    if (window.PQComments) window.PQComments.mount($('#lesson-comments'), 'lesson', lessonId);
  }

  function fail(msg) {
    $('#lesson-root').innerHTML = `<div class="card"><div class="empty-state"><span class="ico">⚠️</span>
      <div class="empty-title">Урок не загрузился</div><p>${esc(msg)}</p>
      <a class="btn btn-coral mt" href="courses.html">← К курсам</a></div></div>`;
  }

  function renderLocked() {
    const c = data.course;
    $('#lesson-root').innerHTML = `<div class="card"><div class="empty-state"><span class="ico">🔒</span>
      <div class="empty-title">Курс пока закрыт</div>
      <p>Курс «${esc(c.title)}» открывается с ${c.requiredLevel} уровня.<br>Ваш уровень: ${PQ.user.level}.</p>
      <a class="btn btn-coral mt" href="courses.html">← Выбрать другой курс</a></div></div>`;
  }

  function renderHeader() {
    const l = data.lesson, c = data.course;
    document.title = `${l.title} — Python Quest`;
    window.UI.setAppbarTitle(l.title, c ? c.title : 'Урок');
    $('#crumb-course').textContent = c ? c.title : 'Курс';
    $('#crumb-course').href = c ? `course.html?id=${c.id}` : 'courses.html';
    $('#lesson-title').textContent = l.title;

    const quizBlocks = l.blocks.filter(b => b.type.startsWith('quiz_'));
    const practiceBlocks = l.blocks.filter(b => ['monster', 'canvas', 'maze'].includes(b.type));
    const totalXp = l.blocks.reduce((s, b) => s + (b.data.xp || 0), 0);
    $('#lesson-meta').innerHTML = `
      <span class="tag soft">Урок ${data.position.index} из ${data.position.total}</span>
      <span class="tag soft">${quizBlocks.length} ${plural(quizBlocks.length, 'задание', 'задания', 'заданий')}</span>
      <span class="tag soft">${practiceBlocks.length} ${plural(practiceBlocks.length, 'практика', 'практики', 'практик')}</span>
      ${diffTag(l.difficulty)}
      <span class="tag yellow">+${totalXp} XP</span>`;

    $('#reward-quizzes').textContent = `+${quizBlocks.reduce((s, b) => s + (b.data.xp || 0), 0)} XP`;
    $('#reward-gold').textContent = `+${l.blocks.reduce((s, b) => s + (b.data.gold || 0), 0)} золота`;
    $('#reward-practice').textContent = `${practiceBlocks.length} ${plural(practiceBlocks.length, 'практика', 'практики', 'практик')}`;
    $('#reward-total').textContent = `+${totalXp + 60} XP за урок`;
  }

  /* ---------- разбиение урока на шаги ---------- */
  function buildPages() {
    pages = [];
    let chapter = 'ТЕОРИЯ';
    let chapterTitle = data.lesson.title;
    let quizNo = 0, practiceNo = 0;

    data.lesson.blocks.forEach(b => {
      if (b.type === 'heading') {
        chapter = b.data.chapter || 'ТЕОРИЯ';
        chapterTitle = b.data.title || chapter;
        return;
      }
      if (b.type === 'text') {
        const visual = !!b.data.visual;
        pages.push({ kind: visual ? 'visual' : 'text', block: b, chapter,
          title: b.data.title || chapterTitle, icon: visual ? '🧠' : '📖' });
      } else if (b.type === 'code') {
        pages.push({ kind: 'code', block: b, chapter, title: b.data.title || chapterTitle, icon: '💻' });
      } else if (['monster', 'canvas', 'maze'].includes(b.type)) {
        practiceNo++;
        const icon = b.type === 'canvas' ? '🎨' : b.type === 'maze' ? '🤖' : '✍️';
        const title = b.type === 'canvas' ? 'Холст' : b.type === 'maze' ? 'Робот-лабиринт'
          : (practiceNo > 1 ? `Практика ${practiceNo}` : 'Практика');
        pages.push({ kind: 'practice', block: b, chapter, title, icon });
      } else if (b.type.startsWith('quiz_')) {
        quizNo++;
        const label = window.Quizzes.LABELS[b.type] || ['❓', 'Задание'];
        pages.push({ kind: 'quiz', block: b, chapter, title: `Задание ${quizNo}`, icon: label[0] });
      }
    });

    if (!pages.length) {
      pages.push({ kind: 'text', block: { data: { content: 'В этом уроке пока нет материалов.' } }, chapter, title: data.lesson.title, icon: '📖' });
    }
  }

  function pageSolved(p) {
    if (p.kind === 'text' || p.kind === 'visual' || p.kind === 'code') return true;
    const b = p.block;
    return p.kind === 'practice' ? progress.defeated.includes(b.id) : progress.solved.includes(b.id);
  }

  function dotDone(p, i) {
    if (p.kind === 'text' || p.kind === 'visual' || p.kind === 'code') return readPages.has(i);
    return pageSolved(p);
  }

  function startPage() {
    if (!progress.done) return 0;
    const i = pages.findIndex(p => !pageSolved(p));
    return i < 0 ? pages.length - 1 : i;
  }

  /* ---------- отрисовка шагов ---------- */
  function renderPages() {
    $('#step-body').innerHTML = pages.map((p, i) => `
      <section class="lesson-step" data-step="${i}">
        <div class="step-kicker">${KIND_LABEL[p.kind]}</div>
        <h2 class="step-title"><span class="step-ico">${p.icon}</span> ${esc(p.title)}</h2>
        <div class="step-inner" data-step-content="${i}"></div>
      </section>`).join('');

    pages.forEach((p, i) => {
      const box = $(`[data-step-content="${i}"]`);
      if (p.kind === 'text' || p.kind === 'visual') {
        box.innerHTML = `<div class="step-text">${p.block.data.content || ''}</div>`;
      } else if (p.kind === 'code') {
        box.innerHTML = codeBlock(p.block.data.code || '', p.block.data.title || 'Пример') +
          (p.block.data.note ? `<div class="step-note">${esc(p.block.data.note)}</div>` : '');
      } else if (p.kind === 'quiz') {
        const b = p.block;
        window.Quizzes.mount(box, b, {
          solved: progress.solved.includes(b.id),
          check: async answer => {
            const res = await PQ.post(`/api/lessons/${lessonId}/check`, { blockId: b.id, answer });
            progress = res.progress;
            return { correct: res.correct, message: res.message };
          },
          checkOne: async (index, value) => {
            const res = await PQ.post(`/api/lessons/${lessonId}/blitz`, { blockId: b.id, index, value });
            return res.correct;
          },
          onSolved: res => { afterSolve(res); markPageRead(i); },
          onWrong: () => { attachAiExplain(b.id); },
          onHint: () => getHint(b.id),
        });
      } else {
        renderPractice(box, p.block, i);
      }
    });

    paintSteps();
  }

  /* ---------- практика в редакторе ---------- */
  function renderPractice(box, b, pageIndex) {
    const d = b.data;
    const done = progress.defeated.includes(b.id);
    const draft = progress.drafts[b.id];
    const code = draft !== undefined ? draft : (d.starterCode || '');
    const uid = 'p' + b.id;
    const visual = b.type === 'canvas' || b.type === 'maze';
    const stdinRow = visual ? '' : `
        <div class="editor-stdin">
          <label>ВВОД ДЛЯ input()</label>
          <input id="${uid}-stdin" value="${esc(d.stdin || '')}" placeholder="каждая строка — новый ввод">
        </div>`;

    box.innerHTML = `
      <div class="practice-meta">
        <span class="tag yellow">+${d.xp || 60} XP</span>
        <span class="tag soft">${d.testsCount || 0} ${plural(d.testsCount || 0, 'проверка', 'проверки', 'проверок')}</span>
        <span class="tag ${done ? 'mint' : 'soft'}">${done ? 'Выполнено' : 'Не выполнено'}</span>
      </div>
      <div class="practice-task">${d.task || ''}</div>
      ${visual ? `<div class="scene-host" id="${uid}-scene"></div>` : ''}
      <div class="editor-card">
        <div class="editor-header">
          <div class="editor-title">Редактор Python</div>
          <div class="editor-dots"><span class="dot-red"></span><span class="dot-yellow"></span><span class="dot-green"></span></div>
        </div>
        <div class="editor-body">
          <div class="editor-gutter" id="${uid}-gutter">1</div>
          <textarea class="editor-textarea" id="${uid}-code" spellcheck="false" autocomplete="off">${esc(code)}</textarea>
        </div>
        ${stdinRow}
        <div class="editor-output">
          <div class="editor-output-label"><span>Результат</span><span id="${uid}-time"></span></div>
          <div class="editor-output-text" id="${uid}-out">&gt; Нажмите «Запустить», чтобы проверить код</div>
          <div class="test-list" id="${uid}-tests"></div>
        </div>
        <div class="editor-actions">
          <button class="btn btn-coral" id="${uid}-run">▶ Запустить</button>
          <button class="btn" id="${uid}-hint">💡 Подсказка</button>
          <button class="btn" id="${uid}-reset">↺ Сброс</button>
          <button class="btn btn-ghost" id="${uid}-format">⇥ Отступы</button>
        </div>
        <div class="hint-box" id="${uid}-hintbox"><h3>Подсказка</h3><p id="${uid}-hinttext"></p></div>
      </div>`;

    const ta = $(`#${uid}-code`), gutter = $(`#${uid}-gutter`);
    const st = practice[b.id] = { attempts: 0, done, uid, block: b, pageIndex };
    if (visual) {
      st.scene = b.type === 'canvas'
        ? window.Scene.mountCanvas($(`#${uid}-scene`), d)
        : window.Scene.mountMaze($(`#${uid}-scene`), d);
      st.scene.preview();
    }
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
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); runPractice(b.id); }
    });
    $(`#${uid}-run`).onclick = () => runPractice(b.id);
    $(`#${uid}-reset`).onclick = () => {
      ta.value = d.starterCode || ''; syncGutter(); scheduleDraft(b.id, ta);
      $(`#${uid}-out`).textContent = '> Код сброшен к начальному состоянию';
      $(`#${uid}-tests`).innerHTML = '';
      toast('Код сброшен', 'info');
    };
    $(`#${uid}-format`).onclick = () => {
      ta.value = ta.value.split('\n').map(l => l.replace(/\t/g, '    ').replace(/\s+$/, '')).join('\n');
      syncGutter(); scheduleDraft(b.id, ta); toast('Отступы выровнены', 'info');
    };
    $(`#${uid}-hint`).onclick = async () => {
      try {
        const text = await getHint(b.id);
        $(`#${uid}-hinttext`).innerHTML = text;
        $(`#${uid}-hintbox`).classList.add('show');
      } catch (e) { toast(e.message, 'error'); }
    };
    if (done) {
      $(`#${uid}-out`).textContent = '> Задание уже выполнено. Можно продолжить эксперименты с кодом.';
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

  async function runPractice(blockId) {
    const st = practice[blockId];
    if (!st || st.running) return;
    const { uid, block } = st;
    const code = $(`#${uid}-code`).value;
    const out = $(`#${uid}-out`), tests = $(`#${uid}-tests`);
    st.running = true; st.attempts++;
    const runBtn = $(`#${uid}-run`);
    runBtn.disabled = true; runBtn.innerHTML = '<span class="spinner"></span> Запуск...';
    out.className = 'editor-output-text';
    out.textContent = '> Запуск кода...';
    tests.innerHTML = '';
    try {
      const res = await PQ.post(`/api/lessons/${lessonId}/run`, {
        blockId, code, stdin: $(`#${uid}-stdin`) ? $(`#${uid}-stdin`).value : '',
      });
      const r = res.result;
      progress = res.progress || progress;
      $(`#${uid}-time`).textContent = r.durationMs ? `${r.durationMs} мс` : '';
      const visual = block.type === 'canvas' || block.type === 'maze';
      let text, sceneDone = null;
      if (visual) {
        if (r.error && !r.success) {
          text = '✗ ' + r.error;
        } else {
          text = r.message || (r.success ? 'Готово!' : 'Пока не совпало.');
        }
        if (st.scene) {
          st.scene.setCaption(text);
          sceneDone = block.type === 'canvas'
            ? st.scene.draw(r.scene || [])
            : st.scene.play(r.frames || []);
        }
      } else {
        text = r.stdout ? r.stdout : '';
        if (r.error) text += (text ? '\n' : '') + '✗ ' + r.error;
        if (!text) text = '(программа ничего не вывела)';
      }
      out.textContent = text;
      out.className = 'editor-output-text ' + (r.success ? 'output-success' : (r.ok ? '' : 'output-error'));
      if (r.tests && r.tests.length) {
        tests.innerHTML = r.tests.map(t => `
          <div class="test-item ${t.ok ? 'ok' : 'fail'}">
            <span>${t.ok ? '✓' : '✗'}</span>
            <span>${esc(t.name)}${t.message ? `<span class="msg">${esc(t.message)}</span>` : ''}</span>
          </div>`).join('');
      }
      if (sceneDone) await sceneDone;
      if (res.defeated) {
        finishPractice(st, res);
      } else if (r.success) {
        toast('Код работает. Задание уже было выполнено ранее.', 'info');
        sound.play('ok');
      } else {
        sound.play('bad');
        if (st.attempts === 3) toast('Можно открыть подсказку — она поможет найти ошибку.', 'info');
      }
    } catch (e) {
      out.textContent = '✗ ' + e.message;
      out.className = 'editor-output-text output-error';
    } finally {
      st.running = false;
      runBtn.disabled = false; runBtn.innerHTML = '▶ Запустить';
    }
  }

  function finishPractice(st, res) {
    st.done = true;
    markPageRead(st.pageIndex);
    updateProgress();
    rewardModal({
      icon: '✅', title: 'Задание выполнено',
      text: 'Все проверки пройдены. Код работает правильно.',
      rewards: res.rewards, unlocked: res.unlocked || [],
      okLabel: 'Далее →',
      onOk: () => { if (current < pages.length - 1) goToPage(current + 1); else tryFinish(); },
    });
  }

  /* ---------- общее ---------- */
  async function getHint(blockId) {
    const res = await PQ.post(`/api/lessons/${lessonId}/hint`, { blockId });
    if (res.cost) toast(`Подсказка открыта · −${res.cost} энергии`, 'info');
    else if (res.freeTicket) toast('Использована шпаргалка', 'info');
    return res.hint;
  }

  function attachAiExplain(blockId) {
    const root = Array.from(document.querySelectorAll('.quiz-scroll'))
      .find(x => String(x.dataset.block) === String(blockId));
    if (!root) return;
    const fb = root.querySelector('.quiz-feedback');
    if (!fb || fb.querySelector('[data-ai-explain]')) return;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'btn btn-sm mt';
    btn.dataset.aiExplain = '';
    btn.textContent = '🤖 Объясни ошибку';
    fb.appendChild(btn);
    btn.onclick = async () => {
      btn.disabled = true;
      btn.textContent = '🤖 Думаю...';
      try {
        const d = await PQ.post('/api/ai/explain', { lessonId, blockId });
        const out = document.createElement('div');
        out.className = 'alert info';
        out.style.marginTop = '10px';
        const note = d.note ? `<div class="tiny muted" style="margin-top:8px">${esc(d.note)}</div>` : '';
        out.innerHTML = `<div class="ico">🤖</div><div><b>AI-тьютор${d.source === 'fallback' ? ' · умная подсказка' : ''}</b>
          <div style="margin-top:6px;font-weight:600;line-height:1.7">${d.text || ''}</div>${note}</div>`;
        fb.insertAdjacentElement('afterend', out);
        btn.remove();
      } catch (e) {
        toast(e.message, 'error');
        btn.disabled = false;
        btn.textContent = '🤖 Объясни ошибку';
      }
    };
  }

  function afterSolve(res) {
    progress = res.progress || progress;
    updateProgress();
    rewardToast(res.rewards, '');
    if (res.unlocked?.length) {
      rewardModal({ icon: res.unlocked[0].icon, title: 'Достижение открыто', text: res.unlocked.map(a => esc(a.name)).join(', '), rewards: res.rewards, unlocked: res.unlocked });
    }
    confetti(12);
  }

  function markPageRead(i) {
    const p = pages[i];
    if (!p) return;
    const dot = $(`.step-dot[data-step="${i}"]`);
    if (dot) dot.classList.add('done');
  }

  function paintSteps() {
    $('#lesson-steps').innerHTML = pages.map((p, i) => `
      <button class="step-dot ${i === current ? 'active' : ''} ${dotDone(p, i) ? 'done' : ''}"
              data-step="${i}" title="${esc(p.title)}">${i + 1}</button>`).join('');
    $$('.step-dot').forEach(d => d.onclick = () => goToPage(+d.dataset.step));
  }

  function updateProgress() {
    const total = progress.total || 0, done = progress.done || 0;
    const pct = total ? Math.round(done / total * 100) : 100;
    $('#lesson-progress').style.width = pct + '%';
    $('#lesson-progress-text').textContent = total
      ? `Выполнено ${done} из ${total} · ${pct}%`
      : 'В уроке нет проверяемых заданий';
    const badge = $('#knowledge-badge');
    if (badge) {
      badge.textContent = total ? `${done} / ${total}` : 'Готово';
      badge.classList.toggle('mint', total > 0 && done >= total);
    }
    const finish = $('#finish-btn');
    if (finish) {
      finish.disabled = total > 0 && done < total;
      finish.textContent = total > 0 && done < total
        ? `Осталось заданий: ${total - done}`
        : 'Завершить урок';
    }
    paintSteps();
  }

  function goToPage(i) {
    if (i < 0 || i >= pages.length) return;
    current = i;
    const p = pages[i];
    if (p.kind === 'text' || p.kind === 'visual' || p.kind === 'code') readPages.add(i);
    $$('.lesson-step').forEach(s => s.classList.toggle('active', +s.dataset.step === i));
    paintSteps();
    $('#step-counter').textContent = `${i + 1} / ${pages.length}`;
    $('#prev-step').disabled = i === 0;
    const next = $('#next-step');
    next.textContent = i === pages.length - 1 ? 'Завершить урок' : 'Далее →';
    $('#step-tip').textContent = progress.done >= progress.total ? TIPS.done : (TIPS[p.kind] || TIPS.text);
    $('#lesson-player').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  async function tryFinish() {
    if (progress.total && progress.done < progress.total) {
      toast(`Сначала выполните все задания: осталось ${progress.total - progress.done}`, 'error');
      const i = pages.findIndex(p => !pageSolved(p));
      if (i >= 0) goToPage(i);
      return;
    }
    try {
      const res = await PQ.post(`/api/lessons/${lessonId}/complete`);
      progress = res.progress;
      updateProgress();
      rewardModal({
        icon: '🎓', title: 'Урок пройден',
        text: `«${esc(data.lesson.title)}» завершён${res.perfect ? ' без подсказок — отлично!' : '.'}${res.nextId ? '<br>Следующий урок уже доступен.' : '<br>Это последний урок курса.'}`,
        rewards: res.rewards, unlocked: res.unlocked || [],
        okLabel: res.nextId ? 'Следующий урок →' : 'К списку курсов',
        onOk: () => { location.href = res.nextId ? `lesson.html?id=${res.nextId}` : 'courses.html'; },
      });
    } catch (e) { toast(e.message, 'error'); }
  }

  function wireGlobal() {
    $('#prev-step').onclick = () => goToPage(current - 1);
    $('#next-step').onclick = () => { if (current === pages.length - 1) tryFinish(); else goToPage(current + 1); };
    $('#finish-btn').onclick = tryFinish;
    document.addEventListener('keydown', e => {
      if (e.target.tagName === 'TEXTAREA' || e.target.tagName === 'INPUT') return;
      if (e.key === 'ArrowRight') goToPage(current + 1);
      if (e.key === 'ArrowLeft') goToPage(current - 1);
    });
    const prev = data.prevId, next = data.nextId;
    $('#lesson-nav').innerHTML = `
      ${prev ? `<a class="btn btn-sm" href="lesson.html?id=${prev}">← Предыдущий урок</a>` : '<span></span>'}
      <a class="btn btn-sm" href="courses.html">Все курсы</a>
      ${next ? `<a class="btn btn-sm" href="lesson.html?id=${next}">Следующий урок →</a>` : '<span></span>'}`;
  }

  document.addEventListener('DOMContentLoaded', init);
})();
