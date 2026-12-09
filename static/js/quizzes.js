/* Python Quest — движок заданий: все типы квизов.
   Используется в плеере урока (проверка на сервере) и в превью конструктора (локальная проверка). */
(function () {
  const { esc, codeBlock, highlight } = window.UI;

  const LABELS = {
    quiz_choice: ['❓', 'ОДИН ОТВЕТ'], quiz_multi: ['☑️', 'НЕСКОЛЬКО ОТВЕТОВ'],
    quiz_extra: ['➖', 'НАЙДИ ЛИШНЕЕ'], quiz_equivalent: ['🔁', 'ЭКВИВАЛЕНТНЫЙ КОД'],
    quiz_compare: ['⚖️', 'СРАВНИ КОД'], quiz_whatif: ['🔄', 'ЧТО ИЗМЕНИТСЯ'],
    quiz_fix: ['🐛', 'НАЙДИ ОШИБКУ'], quiz_fill: ['✏️', 'ЗАПОЛНИ ПРОПУСК'],
    quiz_input: ['⌨️', 'ВВОД ОТВЕТА'], quiz_match: ['🔗', 'СООТВЕТСТВИЕ'],
    quiz_parsons: ['↕️', 'ПОРЯДОК СТРОК'], quiz_assemble: ['🧩', 'СОБЕРИ КОД'],
    quiz_trace: ['📋', 'ТРАССИРОВКА'], quiz_hotspot: ['🖱️', 'ВЫДЕЛИ В КОДЕ'],
    quiz_output: ['🖥️', 'СОБЕРИ ВЫВОД'], quiz_expr: ['🧮', 'СОБЕРИ ВЫРАЖЕНИЕ'],
    quiz_bugline: ['🐞', 'НАЙДИ СТРОКУ С БАГОМ'], quiz_blitz: ['⚡', 'БЛИЦ'],
  };
  const CHOICE_LIKE = ['quiz_choice', 'quiz_extra', 'quiz_equivalent', 'quiz_compare', 'quiz_whatif', 'quiz_fix'];

  /* детерминированная перетасовка, чтобы порядок не менялся при перерисовке */
  function seededShuffle(arr, seedStr) {
    let h = 2166136261;
    for (const ch of String(seedStr)) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619); }
    const rnd = () => { h ^= h << 13; h ^= h >>> 17; h ^= h << 5; return ((h >>> 0) % 10000) / 10000; };
    const a = arr.map((v, i) => ({ v, i }));
    for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1));[a[i], a[j]] = [a[j], a[i]]; }
    if (a.every((x, i) => x.i === i) && a.length > 1) { const t = a[0]; a[0] = a[1]; a[1] = t; }
    return a;
  }

  function header(block) {
    const [ico, name] = LABELS[block.type] || ['📜', 'ЗАДАНИЕ'];
    const d = block.data || {};
    const xp = d.xp || 10, gold = d.gold || 5;
    return `<div class="quiz-header">
      <div class="quiz-label"><span>${ico}</span> ${name}</div>
      <div class="quiz-reward">+${xp} XP · +${gold} 💰</div></div>`;
  }

  function questionHtml(block) {
    const d = block.data || {};
    let q = d.question || (block.type === 'quiz_extra' ? `Что лишнее в категории «${esc(d.category || '')}»?` : '');
    return q ? `<div class="quiz-question">${q}</div>` : '';
  }

  function preCode(block) {
    const d = block.data || {};
    switch (block.type) {
      case 'quiz_equivalent': return codeBlock(d.originalCode || '', 'ИСХОДНЫЙ КОД', false);
      case 'quiz_fix': return codeBlock(d.brokenCode || '', 'КОД С ОШИБКОЙ', false);
      case 'quiz_compare': return `<div class="quiz-code-pair">
          ${codeBlock(d.code1 || '', 'КОД A', false)}${codeBlock(d.code2 || '', 'КОД B', false)}</div>`;
      case 'quiz_whatif': return `<div class="quiz-code-pair">
          ${codeBlock(d.originalCode || '', 'БЫЛО', false)}${codeBlock(d.modifiedCode || '', 'СТАЛО', false)}</div>`;
      case 'quiz_trace': return codeBlock(d.code || '', 'КОД ДЛЯ ТРАССИРОВКИ', false);
      case 'quiz_output': return codeBlock(d.code || '', 'КОД', false);
      case 'quiz_fill': return d.codeTemplate
        ? `<div class="code-block">${highlight(d.codeTemplate).replace(/___/g, '<span style="background:#f7d84c;color:#000;padding:0 6px">?</span>')}</div>` : '';
      default: return '';
    }
  }

  function body(block, seed) {
    const d = block.data || {};
    const t = block.type;
    if (CHOICE_LIKE.includes(t)) {
      const opts = d.options || d.items || [];
      const mono = ['quiz_equivalent'].includes(t);
      return `<div class="quiz-options">${opts.map((o, i) => `
        <div class="quiz-option" data-idx="${i}">
          <div class="opt-letter">${String.fromCharCode(65 + i)}</div>
          <div class="opt-text ${mono ? 'mono' : ''}">${esc(o)}</div>
          <div class="opt-icon"></div>
        </div>`).join('')}</div>`;
    }
    if (t === 'quiz_multi') {
      return `<div class="quiz-options">${(d.options || []).map((o, i) => `
        <div class="quiz-option multi" data-idx="${i}">
          <div class="opt-letter">☐</div><div class="opt-text">${esc(o)}</div><div class="opt-icon"></div>
        </div>`).join('')}</div>
        <button class="btn btn-blue btn-small mt" data-check>✓ ПРОВЕРИТЬ</button>`;
    }
    if (t === 'quiz_fill' || t === 'quiz_input') {
      return `<div style="display:flex;gap:8px;margin-top:10px">
          <input type="text" class="quiz-input" placeholder="Введи ответ..." autocomplete="off" spellcheck="false">
          <button class="btn btn-small" data-check>✓</button></div>`;
    }
    if (t === 'quiz_match') {
      const right = seededShuffle(d.right || [], seed + 'r');
      return `<div class="match-grid">
        <div class="match-col" data-side="left">${(d.left || []).map((x, i) => `
          <div class="match-item" data-idx="${i}"><span class="match-badge">${i + 1}</span><span>${esc(x)}</span></div>`).join('')}</div>
        <div class="match-col" data-side="right">${right.map(x => `
          <div class="match-item" data-idx="${x.i}"><span class="match-badge">·</span><span>${esc(x.v)}</span></div>`).join('')}</div>
      </div>
      <div class="mini-note mt">Кликни элемент слева, затем его пару справа. Повторный клик по паре — сброс.</div>
      <button class="btn btn-blue btn-small" data-check>✓ ПРОВЕРИТЬ</button>`;
    }
    if (t === 'quiz_parsons') {
      const lines = seededShuffle(d.lines || [], seed + 'p');
      return `<div class="order-list" data-order>${lines.map(x => `
          <div class="order-item" draggable="true" data-idx="${x.i}">
            <span class="order-num"></span><span>${esc(x.v)}</span>
            <span class="order-arrows"><button type="button" data-up>▲</button><button type="button" data-down>▼</button></span>
          </div>`).join('')}</div>
        <div class="mini-note">Перетаскивай строки мышью или двигай стрелками.</div>
        <button class="btn btn-blue btn-small" data-check>✓ ПРОВЕРИТЬ</button>`;
    }
    if (t === 'quiz_assemble') {
      const pool = seededShuffle(d.allLines || [], seed + 'a');
      return `<div class="pool-grid">${pool.map(x => `
          <div class="pool-chip" data-idx="${x.i}">${esc(x.v)}</div>`).join('')}</div>
        <div class="assembled" data-assembled><span style="opacity:.5">Кликай фрагменты выше — они соберутся здесь по порядку</span></div>
        <button class="btn btn-blue btn-small" data-check>✓ ПРОВЕРИТЬ</button>
        <button class="btn btn-ghost btn-small" data-clear>↺ ОЧИСТИТЬ</button>`;
    }
    if (t === 'quiz_trace') {
      const headers = d.headers || [];
      const rows = d.rows || [];
      return `<div class="table-wrap"><table class="trace-table">
        <thead><tr>${headers.map(h => `<th>${esc(h)}</th>`).join('')}</tr></thead>
        <tbody>${rows.map((row, ri) => `<tr>
            <td class="fixed">${esc(row[0])}</td>
            ${row.slice(1).map((_, ci) => `<td><input data-r="${ri}" data-c="${ci}" autocomplete="off" spellcheck="false"></td>`).join('')}
          </tr>`).join('')}</tbody></table></div>
        <button class="btn btn-blue btn-small mt" data-check>✓ ПРОВЕРИТЬ</button>`;
    }
    if (t === 'quiz_hotspot') {
      return `<div class="hotspot-code">${(d.parts || []).map((p, i) =>
        `<span class="hotspot-part" data-idx="${i}">${esc(p.text)}</span>`).join('')}</div>
        <div class="mini-note mt">Кликни нужные части кода (можно несколько), затем проверь.</div>
        <button class="btn btn-blue btn-small" data-check>✓ ПРОВЕРИТЬ</button>`;
    }
    if (t === 'quiz_output') {
      return `<div class="output-board">
          <div class="output-board-title">ВЫВОД ПРОГРАММЫ</div>
          <div class="output-lines" data-output><span class="output-empty">Кликай строки ниже — они появятся здесь по порядку</span></div>
        </div>
        <div class="pool-grid">${(d.lines || []).map((x, i) => `
          <div class="pool-chip" data-idx="${i}">${esc(x)}</div>`).join('')}</div>
        <button class="btn btn-blue btn-small" data-check>✓ ПРОВЕРИТЬ</button>
        <button class="btn btn-ghost btn-small" data-clear>↺ ОЧИСТИТЬ</button>`;
    }
    if (t === 'quiz_expr') {
      return `<div class="expr-goal">Собери выражение, равное <b>${esc(d.target)}</b></div>
        <div class="expr-board" data-expr><span class="expr-empty">Кликай токены ниже…</span></div>
        <div class="pool-grid">${(d.tokens || []).map((x, i) => `
          <div class="pool-chip expr-chip" data-idx="${i}">${esc(x)}</div>`).join('')}</div>
        <div class="mini-note">Используй все токены ровно по одному разу.</div>
        <button class="btn btn-blue btn-small" data-check>✓ ПРОВЕРИТЬ</button>
        <button class="btn btn-ghost btn-small" data-clear>↺ ОЧИСТИТЬ</button>`;
    }
    if (t === 'quiz_blitz') {
      const items = d.items || [];
      const seconds = d.seconds || 45;
      const need = d.passScore || Math.ceil(items.length * 0.7);
      return `<div class="blitz" data-blitz>
        <div class="blitz-hud">
          <span class="blitz-chip timer">⏱ <b data-blitz-time>${seconds}</b>с</span>
          <span class="blitz-chip combo" data-blitz-combo>🔥 x1</span>
          <span class="blitz-chip score">✓ <b data-blitz-score>0</b> / ${items.length}</span>
        </div>
        <div class="blitz-progress" data-blitz-progress>${items.map((_, i) =>
          `<i data-blitz-dot="${i}"></i>`).join('')}</div>
        <div class="blitz-stage" data-blitz-stage>
          <div class="blitz-start">
            <div class="blitz-start-ico">⚡</div>
            <h3>${items.length} утверждений · ${seconds} секунд</h3>
            <p>Отвечай «верно» или «неверно». Ошибка не отнимает здоровье — только сбрасывает комбо.</p>
            <button class="btn btn-coral" data-blitz-start>НАЧАТЬ БЛИЦ</button>
          </div>
        </div>
        <div class="blitz-actions" data-blitz-actions hidden>
          <button class="btn btn-mint" data-blitz-true>✓ ВЕРНО</button>
          <button class="btn btn-coral" data-blitz-false>✗ НЕВЕРНО</button>
        </div>
        <div class="mini-note">Нужно верных: ${need} из ${items.length}. Повторная попытка бесплатна.</div>
      </div>`;
    }
    if (t === 'quiz_bugline') {
      const lines = String(d.code || '').split('\n');
      return `${d.symptom ? `<div class="bug-symptom"><span>ТЕСТ УПАЛ</span><code>${esc(d.symptom)}</code></div>` : ''}
        <div class="bug-code">${lines.map((line, i) => `
          <button type="button" class="bug-line" data-line="${i + 1}">
            <span class="bug-line-num">${i + 1}</span>
            <span class="bug-line-text">${esc(line) || '&nbsp;'}</span>
          </button>`).join('')}</div>
        <div class="mini-note">Кликни строку, в которой спрятана ошибка.</div>
        <button class="btn btn-blue btn-small" data-check>✓ ПРОВЕРИТЬ</button>`;
    }
    return '<div class="mini-note">Неизвестный тип блока</div>';
  }

  /* ---------- сбор ответа ---------- */
  function collect(root, block, state) {
    const t = block.type;
    if (t === 'quiz_multi') return state.selected.slice().sort((a, b) => a - b);
    if (t === 'quiz_fill' || t === 'quiz_input') return root.querySelector('.quiz-input').value;
    if (t === 'quiz_match') {
      const n = (block.data.left || []).length;
      const out = new Array(n).fill(-1);
      Object.entries(state.pairs).forEach(([l, r]) => out[+l] = r);
      return out;
    }
    if (t === 'quiz_parsons') return Array.from(root.querySelectorAll('[data-order] .order-item')).map(e => +e.dataset.idx);
    if (t === 'quiz_assemble') return state.picked.slice();
    if (t === 'quiz_trace') {
      const rows = block.data.rows || [];
      return rows.map((row, ri) => row.slice(1).map((_, ci) => {
        const inp = root.querySelector(`input[data-r="${ri}"][data-c="${ci}"]`);
        return inp ? inp.value : '';
      }));
    }
    if (t === 'quiz_hotspot') return state.picked.slice().sort((a, b) => a - b);
    if (t === 'quiz_output' || t === 'quiz_expr') return state.picked.slice();
    if (t === 'quiz_blitz') return state.blitz.answers.slice();
    if (t === 'quiz_bugline') return state.line;
    return null;
  }

  function incomplete(block, answer) {
    const t = block.type;
    if (t === 'quiz_fill' || t === 'quiz_input') return !String(answer).trim();
    if (t === 'quiz_multi' || t === 'quiz_hotspot') return !answer.length;
    if (t === 'quiz_match') return answer.some(x => x < 0);
    if (t === 'quiz_assemble') return !answer.length;
    if (t === 'quiz_trace') return answer.some(row => row.some(c => !String(c).trim()));
    if (t === 'quiz_output') {
      if (!answer.length) return 'Собери вывод программы';
      if (block.data.outputCount && answer.length !== block.data.outputCount) return 'Добавь все строки вывода';
    }
    if (t === 'quiz_expr') {
      if (!answer.length) return 'Собери выражение из токенов';
      if (answer.length !== (block.data.tokens || []).length) return 'Используй все токены';
    }
    if (t === 'quiz_bugline') return answer ? false : 'Кликни строку с ошибкой';
    if (t === 'quiz_blitz') {
      if (!Array.isArray(answer) || answer.every(x => x === null)) return 'Сначала начни блиц';
    }
    return false;
  }

  /* ---------- главный mount ---------- */
  function mount(container, block, opts = {}) {
    const seed = String(block.id || block.type);
    const state = { selected: [], picked: [], pairs: {}, busy: false, solved: !!opts.solved, line: 0 };
    const d = block.data || {};
    const blitzItems = d.items || [];
    state.blitz = {
      started: false, finished: false, locked: false, pendingFinish: false,
      idx: 0, score: 0, combo: 0, best: 0, seconds: d.seconds || 45,
      answers: Array(blitzItems.length).fill(null),
      results: Array(blitzItems.length).fill(null),
      timer: null,
    };
    const hintBtn = (d.hasHint || opts.preview) && d.hint !== undefined
      ? `<button class="btn btn-purple btn-small" data-hint style="margin-top:10px">💡 ПОДСКАЗКА${opts.preview ? '' : ' (10 энергии)'}</button>` : '';
    container.innerHTML = `
      <div class="quiz-scroll ${state.solved ? 'solved' : ''}" data-block="${esc(block.id)}" data-type="${block.type}">
        ${header(block)}
        ${questionHtml(block)}
        ${preCode(block)}
        ${body(block, seed)}
        ${hintBtn}
        <div class="quiz-hint hidden" data-hint-text></div>
        <div class="quiz-feedback"></div>
        <div class="quiz-solved-badge ${state.solved ? 'show' : ''}">✓ ЗНАНИЕ ПОЛУЧЕНО!</div>
      </div>`;
    const root = container.querySelector('.quiz-scroll');
    const feedback = root.querySelector('.quiz-feedback');
    if (state.solved && block.type === 'quiz_blitz') {
      const stage = root.querySelector('[data-blitz-stage]');
      if (stage) stage.innerHTML = `<div class="blitz-result">
        <div class="blitz-result-ico">🏆</div>
        <h3>Блиц уже пройден</h3>
        <p class="mini-note">Порог набран — можно возвращаться к другим заданиям.</p>
      </div>`;
    }

    function lock() {
      root.classList.add('solved');
      root.querySelector('.quiz-solved-badge').classList.add('show');
      root.querySelectorAll('.quiz-option,.match-item,.pool-chip,.hotspot-part').forEach(e => e.classList.add('disabled'));
      root.querySelectorAll('input,button[data-check],button[data-clear],[data-up],[data-down],.bug-line,.blitz button').forEach(e => e.disabled = true);
      root.querySelectorAll('.order-item').forEach(e => e.draggable = false);
    }
    if (state.solved) lock();

    function showFeedback(ok, msg) {
      feedback.className = 'quiz-feedback show ' + (ok ? 'success' : 'error');
      feedback.innerHTML = `<b>${ok ? '✓ ВЕРНО!' : '✗ НЕВЕРНО'}</b>${esc(msg || '')}`;
      if (!ok) setTimeout(() => { if (!state.solved) feedback.classList.remove('show'); }, 3200);
    }

    async function submit(answer) {
      if (state.solved || state.busy) return;
      const missing = incomplete(block, answer);
      if (missing) { window.UI.toast(typeof missing === 'string' ? missing : 'Заполни ответ полностью', 'info'); return; }
      state.busy = true;
      root.querySelectorAll('[data-check]').forEach(b => b.disabled = true);
      try {
        const res = await opts.check(answer, block);
        showFeedback(res.correct, res.message);
        if (res.correct) {
          state.solved = true; lock();
          window.UI.sound.play('ok');
          if (opts.onSolved) opts.onSolved(res, block);
        } else {
          window.UI.sound.play('bad');
          if (opts.onWrong) opts.onWrong(res, block);
          root.querySelectorAll('.quiz-option.wrong').forEach(e => setTimeout(() => {
            e.classList.remove('wrong'); e.querySelector('.opt-icon').textContent = '';
          }, 1200));
        }
      } catch (e) {
        showFeedback(false, e.message);
      } finally {
        state.busy = false;
        if (!state.solved) root.querySelectorAll('[data-check]').forEach(b => b.disabled = false);
      }
    }

    /* --- варианты с одиночным выбором --- */
    if (CHOICE_LIKE.includes(block.type)) {
      root.querySelectorAll('.quiz-option').forEach(opt => {
        opt.addEventListener('click', () => {
          if (state.solved) return;
          root.querySelectorAll('.quiz-option').forEach(o => { o.classList.remove('wrong'); o.querySelector('.opt-icon').textContent = ''; });
          const idx = +opt.dataset.idx;
          submit(idx).then(() => {
            if (state.solved) { opt.classList.add('correct'); opt.querySelector('.opt-icon').textContent = '✓'; }
            else { opt.classList.add('wrong'); opt.querySelector('.opt-icon').textContent = '✗'; }
          });
        });
      });
    }

    /* --- множественный выбор --- */
    if (block.type === 'quiz_multi') {
      root.querySelectorAll('.quiz-option').forEach(opt => {
        opt.addEventListener('click', () => {
          if (state.solved) return;
          const i = +opt.dataset.idx;
          const at = state.selected.indexOf(i);
          if (at >= 0) { state.selected.splice(at, 1); opt.classList.remove('selected'); opt.querySelector('.opt-letter').textContent = '☐'; }
          else { state.selected.push(i); opt.classList.add('selected'); opt.querySelector('.opt-letter').textContent = '☑'; }
          window.UI.sound.play('click');
        });
      });
    }

    /* --- соответствия --- */
    if (block.type === 'quiz_match') {
      let activeLeft = null;
      const lefts = root.querySelectorAll('[data-side="left"] .match-item');
      const rights = root.querySelectorAll('[data-side="right"] .match-item');
      const paint = () => {
        lefts.forEach(l => {
          const i = +l.dataset.idx;
          l.classList.toggle('paired', state.pairs[i] !== undefined);
          l.classList.toggle('sel', activeLeft === i);
          const rIdx = state.pairs[i];
          l.querySelector('.match-badge').textContent = rIdx === undefined ? (i + 1) : String.fromCharCode(65 + rightOrder.indexOf(rIdx));
        });
        rights.forEach(r => {
          const i = +r.dataset.idx;
          const owner = Object.keys(state.pairs).find(k => state.pairs[k] === i);
          r.classList.toggle('paired', owner !== undefined);
          r.querySelector('.match-badge').textContent = owner === undefined ? '·' : String.fromCharCode(65 + rightOrder.indexOf(i));
        });
      };
      const rightOrder = Array.from(rights).map(r => +r.dataset.idx);
      lefts.forEach(l => l.addEventListener('click', () => {
        if (state.solved) return;
        const i = +l.dataset.idx;
        if (state.pairs[i] !== undefined) { delete state.pairs[i]; activeLeft = null; paint(); return; }
        activeLeft = i; paint(); window.UI.sound.play('click');
      }));
      rights.forEach(r => r.addEventListener('click', () => {
        if (state.solved || activeLeft === null) return;
        const i = +r.dataset.idx;
        Object.keys(state.pairs).forEach(k => { if (state.pairs[k] === i) delete state.pairs[k]; });
        state.pairs[activeLeft] = i; activeLeft = null; paint(); window.UI.sound.play('click');
      }));
      paint();
    }

    /* --- упорядочивание строк --- */
    if (block.type === 'quiz_parsons') {
      const list = root.querySelector('[data-order]');
      const renumber = () => list.querySelectorAll('.order-item').forEach((e, i) => e.querySelector('.order-num').textContent = i + 1);
      renumber();
      let dragged = null;
      list.addEventListener('dragstart', e => {
        const it = e.target.closest('.order-item'); if (!it || state.solved) return;
        dragged = it; it.classList.add('dragging');
      });
      list.addEventListener('dragend', () => { if (dragged) dragged.classList.remove('dragging'); dragged = null; renumber(); });
      list.addEventListener('dragover', e => {
        e.preventDefault();
        const it = e.target.closest('.order-item');
        if (!it || !dragged || it === dragged) return;
        const box = it.getBoundingClientRect();
        const after = (e.clientY - box.top) / box.height > .5;
        list.insertBefore(dragged, after ? it.nextSibling : it);
      });
      list.addEventListener('click', e => {
        if (state.solved) return;
        const it = e.target.closest('.order-item'); if (!it) return;
        if (e.target.closest('[data-up]') && it.previousElementSibling) list.insertBefore(it, it.previousElementSibling);
        if (e.target.closest('[data-down]') && it.nextElementSibling) list.insertBefore(it.nextElementSibling, it);
        renumber(); window.UI.sound.play('click');
      });
    }

    /* --- сборка из фрагментов --- */
    if (block.type === 'quiz_assemble') {
      const box = root.querySelector('[data-assembled]');
      const paint = () => {
        if (!state.picked.length) {
          box.innerHTML = '<span style="opacity:.5">Кликай фрагменты выше — они соберутся здесь по порядку</span>';
        } else {
          box.innerHTML = state.picked.map((idx, pos) => {
            const text = (block.data.allLines || [])[idx] || '';
            return `<div class="line"><span style="color:#a8917a">${pos + 1}</span><span>${esc(text)}</span>
              <button type="button" data-remove="${pos}">✕</button></div>`;
          }).join('');
        }
        root.querySelectorAll('.pool-chip').forEach(c => c.classList.toggle('used', state.picked.includes(+c.dataset.idx)));
      };
      root.querySelectorAll('.pool-chip').forEach(chip => chip.addEventListener('click', () => {
        if (state.solved) return;
        state.picked.push(+chip.dataset.idx); paint(); window.UI.sound.play('click');
      }));
      box.addEventListener('click', e => {
        const b = e.target.closest('[data-remove]'); if (!b || state.solved) return;
        state.picked.splice(+b.dataset.remove, 1); paint();
      });
      const clear = root.querySelector('[data-clear]');
      if (clear) clear.onclick = () => { if (!state.solved) { state.picked = []; paint(); } };
      paint();
    }

    /* --- собери вывод / выражение --- */
    if (block.type === 'quiz_output' || block.type === 'quiz_expr') {
      const isOutput = block.type === 'quiz_output';
      const box = root.querySelector(isOutput ? '[data-output]' : '[data-expr]');
      const paint = () => {
        if (!state.picked.length) {
          box.innerHTML = isOutput
            ? '<span class="output-empty">Кликай строки ниже — они появятся здесь по порядку</span>'
            : '<span class="expr-empty">Кликай токены ниже…</span>';
        } else if (isOutput) {
          box.innerHTML = state.picked.map((idx, pos) => `
            <div class="output-line"><span class="output-line-num">${pos + 1}</span>
              <span>${esc((block.data.lines || [])[idx] || '')}</span>
              <button type="button" data-remove="${pos}">✕</button></div>`).join('');
        } else {
          box.innerHTML = state.picked.map((idx, pos) => `
            <button type="button" class="expr-token" data-remove="${pos}">${esc((block.data.tokens || [])[idx] || '')}</button>`).join('')
            + '<span class="expr-eq">= ?</span>';
        }
        root.querySelectorAll('.pool-chip').forEach(c => c.classList.toggle('used', state.picked.includes(+c.dataset.idx)));
      };
      root.querySelectorAll('.pool-chip').forEach(chip => chip.addEventListener('click', () => {
        if (state.solved) return;
        state.picked.push(+chip.dataset.idx); paint(); window.UI.sound.play('click');
      }));
      box.addEventListener('click', e => {
        const b = e.target.closest('[data-remove]');
        if (!b || state.solved) return;
        state.picked.splice(+b.dataset.remove, 1); paint();
      });
      const clear = root.querySelector('[data-clear]');
      if (clear) clear.onclick = () => { if (!state.solved) { state.picked = []; paint(); } };
      paint();
    }

    /* --- найди строку с багом --- */
    if (block.type === 'quiz_bugline') {
      root.querySelectorAll('.bug-line').forEach(line => line.addEventListener('click', () => {
        if (state.solved) return;
        state.line = +line.dataset.line;
        root.querySelectorAll('.bug-line').forEach(l => l.classList.toggle('selected', l === line));
        window.UI.sound.play('click');
      }));
    }

    /* --- блиц --- */
    if (block.type === 'quiz_blitz') {
      const b = state.blitz;
      const stage = root.querySelector('[data-blitz-stage]');
      const actions = root.querySelector('[data-blitz-actions]');
      const timeEl = root.querySelector('[data-blitz-time]');
      const scoreEl = root.querySelector('[data-blitz-score]');
      const comboEl = root.querySelector('[data-blitz-combo]');
      const need = d.passScore || Math.ceil(blitzItems.length * 0.7);

      const left = () => b.started && !b.finished
        ? Math.max(0, Math.ceil((b.deadline - Date.now()) / 1000))
        : b.seconds;

      const stopTimer = () => {
        if (b.timer) { clearInterval(b.timer); b.timer = null; }
      };

      const paintHud = () => {
        timeEl.textContent = left();
        timeEl.parentElement.classList.toggle('urgent', b.started && !b.finished && left() <= 5);
        scoreEl.textContent = b.score;
        comboEl.textContent = '🔥 x' + Math.max(1, b.combo);
        comboEl.classList.toggle('hot', b.combo >= 3);
        root.querySelectorAll('[data-blitz-dot]').forEach((dot, i) => {
          dot.classList.toggle('ok', b.results[i] === true);
          dot.classList.toggle('bad', b.results[i] === false);
          dot.classList.toggle('current', b.started && !b.finished && i === b.idx);
        });
      };

      const renderItem = () => {
        const it = blitzItems[b.idx];
        if (!it) return;
        stage.innerHTML = `${it.code ? `<pre class="blitz-code">${esc(it.code)}</pre>` : ''}
          <div class="blitz-statement">${esc(it.text)}</div>
          <div class="blitz-flash-slot"></div>`;
        if (actions) actions.hidden = false;
        paintHud();
      };

      const tick = () => {
        if (!root.isConnected) { stopTimer(); return; }
        paintHud();
        if (b.started && !b.finished && left() <= 0) {
          stopTimer();
          finish();
        }
      };

      const start = () => {
        if (state.solved) return;
        stopTimer();
        if (feedback) { feedback.className = 'quiz-feedback'; feedback.innerHTML = ''; }
        b.started = true;
        b.finished = false;
        b.locked = false;
        b.pendingFinish = false;
        b.idx = 0;
        b.score = 0;
        b.combo = 0;
        b.best = 0;
        b.answers = Array(blitzItems.length).fill(null);
        b.results = Array(blitzItems.length).fill(null);
        b.deadline = Date.now() + b.seconds * 1000;
        renderItem();
        b.timer = setInterval(tick, 200);
        tick();
        window.UI.sound.play('click');
      };

      const answer = async value => {
        if (!b.started || b.finished || b.locked || state.solved) return;
        const idx = b.idx;
        b.locked = true;
        let correct = false;
        try {
          correct = opts.checkOne
            ? await opts.checkOne(idx, value)
            : localBlitzItem(blitzItems[idx], value);
        } catch (e) {
          b.locked = false;
          window.UI.toast(e.message, 'error');
          return;
        }
        if (b.finished) { b.locked = false; return; }
        b.answers[idx] = !!value;
        b.results[idx] = !!correct;
        if (correct) {
          b.score++; b.combo++;
          if (b.combo > b.best) b.best = b.combo;
          window.UI.sound.play('ok');
        } else {
          b.combo = 0;
          window.UI.sound.play('bad');
        }
        b.locked = false;
        paintHud();
        const stmt = stage.querySelector('.blitz-statement');
        if (stmt) stmt.classList.add(correct ? 'flash-ok' : 'flash-bad');
        const slot = stage.querySelector('.blitz-flash-slot');
        if (slot) slot.innerHTML = `<div class="blitz-flash ${correct ? 'ok' : 'bad'}">${correct ? '✓ ВЕРНО' : '✗ МИМО'}</div>`;
        if (actions) actions.hidden = true;
        setTimeout(() => {
          if (state.solved || b.finished) return;
          if (b.pendingFinish) { b.pendingFinish = false; finish(); return; }
          b.idx++;
          if (b.idx >= blitzItems.length) finish();
          else renderItem();
        }, 520);
      };

      const finish = () => {
        if (b.finished) return;
        if (b.locked) { b.pendingFinish = true; return; }
        b.finished = true;
        stopTimer();
        if (actions) actions.hidden = true;
        const answered = b.results.filter(x => x !== null).length;
        stage.innerHTML = `<div class="blitz-result">
          <div class="blitz-result-ico">${b.score >= need ? '🏆' : '⏳'}</div>
          <h3>${b.score} из ${blitzItems.length}</h3>
          <p>Лучшее комбо: <b>x${Math.max(1, b.best)}</b>${answered < blitzItems.length ? ` · не успел ответить: ${blitzItems.length - answered}` : ''}</p>
          <p class="mini-note">${b.score >= need ? 'Порог пройден — проверяем результат…' : `Нужно минимум ${need}. Попробуй ещё раз — это бесплатно.`}</p>
        </div>`;
        paintHud();
        submit(b.answers.slice()).then(() => {
          if (state.solved) return;
          const box = stage.querySelector('.blitz-result');
          if (!box) return;
          const btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'btn btn-coral mt';
          btn.textContent = '↺ ЕЩЁ РАЗ';
          btn.onclick = start;
          box.appendChild(btn);
        });
      };

      root.addEventListener('click', e => {
        if (state.solved) return;
        if (e.target.closest('[data-blitz-start]')) { start(); return; }
        if (e.target.closest('[data-blitz-true]')) { answer(true); return; }
        if (e.target.closest('[data-blitz-false]')) { answer(false); }
      });
      paintHud();
    }

    /* --- hotspot --- */
    if (block.type === 'quiz_hotspot') {
      root.querySelectorAll('.hotspot-part').forEach(p => p.addEventListener('click', () => {
        if (state.solved) return;
        const i = +p.dataset.idx;
        const at = state.picked.indexOf(i);
        if (at >= 0) { state.picked.splice(at, 1); p.classList.remove('picked'); }
        else { state.picked.push(i); p.classList.add('picked'); }
        window.UI.sound.play('click');
      }));
    }

    /* --- общие кнопки --- */
    const checkBtn = root.querySelector('[data-check]');
    if (checkBtn) checkBtn.onclick = () => submit(collect(root, block, state));
    const input = root.querySelector('.quiz-input');
    if (input) input.addEventListener('keydown', e => { if (e.key === 'Enter') submit(collect(root, block, state)); });
    const hintButton = root.querySelector('[data-hint]');
    if (hintButton) hintButton.onclick = async () => {
      const box = root.querySelector('[data-hint-text]');
      if (opts.onHint) {
        try {
          const text = await opts.onHint(block);
          box.innerHTML = '💡 ' + text;
          box.classList.remove('hidden');
        } catch (e) { window.UI.toast(e.message, 'error'); }
      } else {
        box.innerHTML = '💡 ' + esc(d.hint || 'Подсказки нет');
        box.classList.remove('hidden');
      }
    };

    return { root, submit, state };
  }

  function localBlitzItem(item, value) {
    return !!item && bool(value) === bool(item.answer);
  }

  const bool = v => v === true || v === 1 || v === '1' || v === 'true';

  /* локальная проверка для превью конструктора */
  function localCheck(block, answer) {
    const d = block.data || {};
    const ok = () => ({ correct: true, message: d.successMsg || 'Верно!' });
    const bad = () => ({ correct: false, message: d.errorMsg || 'Неверно' });
    const eqArr = (a, b) => JSON.stringify(a) === JSON.stringify(b);
    switch (block.type) {
      case 'quiz_choice': case 'quiz_equivalent': case 'quiz_compare': case 'quiz_whatif': case 'quiz_fix':
        return answer === d.correctIdx ? ok() : bad();
      case 'quiz_extra': return answer === d.extraIdx ? ok() : bad();
      case 'quiz_multi': return eqArr(answer, (d.correctIdxs || []).slice().sort((a, b) => a - b)) ? ok() : bad();
      case 'quiz_fill': case 'quiz_input': {
        const norm = s => String(s).trim().toLowerCase().replace(/\s+/g, ' ');
        const vars = [d.answer, ...(d.accept || [])].map(norm);
        return vars.includes(norm(answer)) ? ok() : bad();
      }
      case 'quiz_match': return eqArr(answer, d.correctPairs || []) ? ok() : bad();
      case 'quiz_parsons': return eqArr(answer, d.correctOrder || []) ? ok() : bad();
      case 'quiz_assemble': return eqArr(answer, d.correctLines || []) ? ok() : bad();
      case 'quiz_trace': {
        const rows = d.rows || [];
        const good = rows.length === answer.length && rows.every((r, i) =>
          r.slice(1).every((cell, j) => String(cell).trim().toLowerCase() === String(answer[i][j]).trim().toLowerCase()));
        return good ? ok() : bad();
      }
      case 'quiz_hotspot': {
        const targets = (d.parts || []).map((p, i) => p.target ? i : -1).filter(i => i >= 0);
        return eqArr(answer, targets) ? ok() : bad();
      }
      case 'quiz_output': return eqArr(answer, d.correctOrder || []) ? ok() : bad();
      case 'quiz_expr': {
        const tokens = d.tokens || [];
        if (!Array.isArray(answer) || answer.length !== tokens.length || new Set(answer).size !== tokens.length) return bad();
        try {
          const expression = answer.map(i => tokens[i]).join(' ');
          const value = Function('"use strict";return (' + expression + ')')();
          return Math.abs(Number(value) - Number(d.target)) < 1e-9 ? ok() : bad();
        } catch (e) { return bad(); }
      }
      case 'quiz_bugline': return Number(answer) === Number(d.answerLine) ? ok() : bad();
      case 'quiz_blitz': {
        const items = d.items || [];
        if (!Array.isArray(answer) || answer.length !== items.length) return bad();
        const score = items.reduce((s, it, i) => s + (answer[i] !== null && bool(answer[i]) === bool(it.answer) ? 1 : 0), 0);
        const need = Number(d.passScore) || Math.max(1, Math.round(items.length * 0.7));
        return score >= need ? ok() : bad();
      }
      default: return bad();
    }
  }

  window.Quizzes = { mount, localCheck, LABELS, CHOICE_LIKE };
})();
