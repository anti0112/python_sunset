/* Python Quest — конструктор уроков (адаптирован под API) */
(function () {
  const { $, $$, esc, toast, overlay } = window.UI;
  const PQ = window.PQ;

  /* ---------------- типы блоков ---------------- */
  const BLOCK_TYPES = {
    heading: { label: 'Заголовок главы', icon: '🏷️', category: 'theory',
      defaults: () => ({ chapter: 'ГЛАВА I', icon: '🎯', title: 'Новая тема' }) },
    text: { label: 'Текстовый блок', icon: '📄', category: 'theory',
      defaults: () => ({ content: 'Введи текст урока. Поддерживается <b>жирный</b> и <code>код</code>.' }) },
    code: { label: 'Блок кода', icon: '💻', category: 'theory',
      defaults: () => ({ title: 'Пример кода', code: 'print("Hello, World!")', note: '' }) },

    quiz_choice: { label: 'Выбор из 4', icon: '🎯', category: 'quiz',
      defaults: () => ({ question: 'Вопрос?', options: ['Вариант A', 'Вариант B', 'Вариант C', 'Вариант D'], correctIdx: 0,
        successMsg: 'Верно!', errorMsg: 'Неверно, попробуй ещё.' }) },
    quiz_multi: { label: 'Множественный выбор', icon: '☑️', category: 'quiz',
      defaults: () => ({ question: 'Отметь ВСЕ правильные варианты:', options: ['Вариант 1', 'Вариант 2', 'Вариант 3', 'Вариант 4'],
        correctIdxs: [0, 2], successMsg: 'Отлично, все верные!', errorMsg: 'Есть ошибки — проверь ещё раз.' }) },
    quiz_extra: { label: 'Найди лишнее', icon: '🗑️', category: 'quiz',
      defaults: () => ({ category: 'Коллекции для цикла for', items: ['список', 'строка', 'range(5)', 'число 42'], extraIdx: 3,
        successMsg: 'Верно!', errorMsg: 'Подумай ещё.' }) },
    quiz_equivalent: { label: 'Эквивалентный код', icon: '🎭', category: 'quiz',
      defaults: () => ({ originalCode: 'for i in range(3):\n    print(i)', question: 'Какой код делает то же самое?',
        options: ['for i in [0,1,2]:\n    print(i)', 'for i in range(1,3):\n    print(i)', 'for i in range(3):\n    print(i+1)'],
        correctIdx: 0, successMsg: 'Точно!', errorMsg: 'Внимательнее.' }) },
    quiz_compare: { label: 'Сравни два кода', icon: '⚖️', category: 'quiz',
      defaults: () => ({ code1: 'for i in range(5):\n    print(i)', code2: 'for i in range(1, 5):\n    print(i)',
        question: 'В чём разница?', options: ['Первый 0..4, второй 1..4', 'Они одинаковые', 'Второй быстрее', 'Первый с ошибкой'],
        correctIdx: 0, successMsg: 'Верно!', errorMsg: 'Подумай про range.' }) },
    quiz_whatif: { label: 'Что если...', icon: '🔮', category: 'quiz',
      defaults: () => ({ originalCode: 'for i in range(3):\n    print(i)', modifiedCode: 'for i in range(1, 4):\n    print(i)',
        question: 'Что выведет новый код?', options: ['0, 1, 2', '1, 2, 3', '1, 2, 3, 4', '0, 1, 2, 3'],
        correctIdx: 1, successMsg: 'Мастерски!', errorMsg: 'Вспомни range(start, stop).' }) },
    quiz_fix: { label: 'Исправь ошибку', icon: '🐛', category: 'quiz',
      defaults: () => ({ brokenCode: 'for i in range(5)\n    print(i)', question: 'Как исправить?',
        options: ['Добавить : в конце первой строки', 'Убрать скобки', 'Заменить for на while', 'Добавить отступы'],
        correctIdx: 0, successMsg: 'Верно!', errorMsg: 'Вспомни синтаксис for.' }) },

    quiz_fill: { label: 'Заполни пропуск', icon: '📝', category: 'quiz',
      defaults: () => ({ question: 'Вставь пропущенное слово:', codeTemplate: 'for i in ___(3):\n    print(i)',
        answer: 'range', accept: [], hint: 'Функция генерирует последовательность чисел.',
        successMsg: 'Верно!', errorMsg: 'Подсказка: функция range().' }) },
    quiz_input: { label: 'Свободный ввод', icon: '🔤', category: 'quiz',
      defaults: () => ({ question: 'Сколько раз выполнится цикл?\nfor x in "Маг":', answer: '3', accept: [],
        hint: 'Посчитай символы.', successMsg: 'Верно!', errorMsg: 'Подумай ещё.' }) },

    quiz_match: { label: 'Установи соответствие', icon: '🔗', category: 'quiz',
      defaults: () => ({ question: 'Соедини код с выводом:', left: ['range(3)', 'range(1, 4)', 'range(0, 6, 2)'],
        right: ['0, 1, 2', '1, 2, 3', '0, 2, 4'], correctPairs: [0, 1, 2],
        successMsg: 'Отлично!', errorMsg: 'Проверь пары.' }) },
    quiz_parsons: { label: 'Упорядочи строки', icon: '📊', category: 'quiz',
      defaults: () => ({ question: 'Расставь строки в правильном порядке:', lines: ['summa = 0', 'for i in [1, 2, 3]:', '    summa += i', 'print(summa)'],
        correctOrder: [0, 1, 2, 3], successMsg: 'Верный порядок!', errorMsg: 'Подумай о структуре.' }) },
    quiz_assemble: { label: 'Собери из фрагментов', icon: '🧩', category: 'quiz',
      defaults: () => ({ question: 'Выбери нужные строки:', allLines: ['heroes = ["Воин", "Маг"]', 'for h in heroes:', '    print(f"Привет, {h}!")', 'print("Конец")', 'x = 5'],
        correctLines: [0, 1, 2], successMsg: 'Верно!', errorMsg: 'Выбери только нужное.' }) },

    quiz_trace: { label: 'Трассировка', icon: '🌳', category: 'quiz',
      defaults: () => ({ question: 'Заполни таблицу значений:', code: 'summa = 0\nfor i in range(1, 4):\n    summa += i',
        headers: ['Итерация', 'i', 'summa'], rows: [['1', '1', '1'], ['2', '2', '3'], ['3', '3', '6']],
        successMsg: 'Отлично!', errorMsg: 'Проверь значения.' }) },
    quiz_hotspot: { label: 'Hot Spot', icon: '🎨', category: 'quiz',
      defaults: () => ({ question: 'Кликни на КОЛЛЕКЦИЮ:', code: 'for hero in heroes:',
        parts: [{ text: 'for ', target: false }, { text: 'hero', target: false }, { text: ' in ', target: false },
          { text: 'heroes', target: true }, { text: ':', target: false }],
        successMsg: 'Верно!', errorMsg: 'Коллекция после in.' }) },
    quiz_output: { label: 'Собери вывод', icon: '🖥️', category: 'quiz',
      defaults: () => ({ question: 'Что напечатает программа? Собери строки вывода по порядку.',
        code: 'print("Привет")\nprint(2 + 3)', lines: ['Привет', '5', '2 + 3', 'Ошибка'],
        correctOrder: [0, 1], successMsg: 'Вывод собран верно!', errorMsg: 'Проверь порядок и значения.' }) },
    quiz_expr: { label: 'Собери выражение', icon: '🧮', category: 'quiz',
      defaults: () => ({ question: 'Собери выражение, равное 14.',
        tokens: ['2', '3', '4', '*', '+'], target: 14, solutionOrder: [0, 4, 1, 3, 2],
        successMsg: 'Выражение верное!', errorMsg: 'Получилось не то число.' }) },
    quiz_bugline: { label: 'Найди строку с багом', icon: '🐞', category: 'quiz',
      defaults: () => ({ question: 'Код падает. Найди строку с ошибкой.',
        code: 'score = 72\nif score >= 60\n    print("Зачёт")', answerLine: 2,
        symptom: "SyntaxError: expected ':'", successMsg: 'Верно, это та самая строка!',
        errorMsg: 'Ошибка в другой строке.' }) },
    quiz_blitz: { label: 'Блиц', icon: '⚡', category: 'quiz',
      defaults: () => ({ question: 'Быстрый блиц: верно или неверно?', seconds: 45, passScore: 4,
        items: [
          { text: 'print(2 + 2) выведет 4', code: 'print(2 + 2)', answer: true },
          { text: 'range(3) даёт числа 0, 1, 2', code: '', answer: true },
          { text: 'break пропускает текущую итерацию', code: '', answer: false },
          { text: 'Список нельзя изменить после создания', code: '', answer: false },
          { text: 'len("Python") равно 6', code: '', answer: true },
        ],
        successMsg: 'Блиц пройден!', errorMsg: 'Порог не набран — попробуй ещё раз.' }) },

    monster: { label: 'Практика', icon: '💻', category: 'monster',
      defaults: () => ({ name: 'Практика: привет, мир', icon: '💻', difficulty: 'EASY', hp: 100,
        task: 'Напиши программу, которая выводит <b>Привет, мир!</b>',
        starterCode: '# Твой код здесь\n', hint: 'Используй print().', tests: [],
        expectedOutput: 'Привет, мир!', requiredPattern: '', forbiddenPattern: '', stdin: '', solution: '',
        reward: { xp: 60, gold: 15 } }) },
    canvas: { label: 'Холст', icon: '🎨', category: 'monster',
      defaults: () => ({ task: 'Нарисуй солнце: жёлтый круг и четыре луча-линии.',
        starterCode: '# Доступны: rect(x, y, w, h, color), circle(x, y, r, color),\n# line(x1, y1, x2, y2, color), text(x, y, text, color), emoji(x, y, symbol)\n',
        hint: 'Круг: circle(160, 100, 34, "yellow").', difficulty: 'EASY',
        target: [
          { op: 'circle', x: 160, y: 100, r: 34, color: 'yellow' },
          { op: 'line', x1: 160, y1: 40, x2: 160, y2: 20, color: 'orange', width: 3 },
          { op: 'line', x1: 160, y1: 160, x2: 160, y2: 180, color: 'orange', width: 3 },
          { op: 'line', x1: 100, y1: 100, x2: 80, y2: 100, color: 'orange', width: 3 },
          { op: 'line', x1: 220, y1: 100, x2: 240, y2: 100, color: 'orange', width: 3 },
        ],
        requiredPattern: '', forbiddenPattern: '', solution: '',
        successMsg: 'Солнце готово!', errorMsg: 'Почти! Сравни фигуры с описанием.',
        reward: { xp: 70, gold: 15 } }) },
    maze: { label: 'Робот-лабиринт', icon: '🤖', category: 'monster',
      defaults: () => ({ task: 'Доведи робота до флага и собери все звёзды. Доступны <code>move(n)</code>, <code>turn_left()</code> и <code>turn_right()</code>.',
        grid: ['#######', '#S....#', '#.###.#', '#.#*#.#', '#.#.#.#', '#...#G#', '#######'],
        starterCode: '# move(4) — проехать 4 клетки вперёд\n# turn_right() — повернуть направо\n',
        hint: 'Сначала проедь вправо, потом поверни и двигайся к флагу.', difficulty: 'EASY',
        requiredPattern: '', forbiddenPattern: '', solution: '',
        successMsg: 'Робот добрался до флага!', errorMsg: 'Робот не дошёл до флага — проверь маршрут.',
        reward: { xp: 70, gold: 15 } }) },
  };

  const state = {
    lessonId: null,
    title: 'Новый урок',
    courseId: '',
    difficulty: 'EASY',
    icon: '📖',
    description: '',
    published: true,
    blocks: [],
    editingId: null,
  };
  let seq = 1;
  const newId = () => 'b' + Date.now().toString(36) + (seq++);
  let courses = [];

  document.addEventListener('DOMContentLoaded', init);

  /* ---------------- инициализация ---------------- */
  async function init() {
    const user = await AdminUI.boot('constructor');
    if (!user) return;

    try {
      const d = await PQ.get('/api/admin/courses');
      courses = d.courses;
      $('#lesson-course').innerHTML = courses.map(c =>
        `<option value="${c.id}">${c.icon} ${esc(c.title)}</option>`).join('') || '<option value="">Нет курсов</option>';
    } catch (e) { toast(e.message, 'error'); }

    const params = PQ.params();
    const lessonParam = params.get('lesson');
    const courseParam = params.get('course');
    if (courseParam) state.courseId = courseParam;
    if (lessonParam) {
      await loadLesson(lessonParam);
    } else {
      state.courseId = courseParam || (courses[0] ? String(courses[0].id) : '');
      syncMeta();
    }

    $$('[data-add]').forEach(btn => btn.onclick = () => addBlock(btn.dataset.add));
    $('#btn-save').onclick = saveLesson;
    $('#btn-preview').onclick = showFullPreview;
    $('#btn-export').onclick = exportJSON;
    $('#btn-import').onclick = () => $('#file-import').click();
    $('#file-import').onchange = e => { if (e.target.files[0]) importJSON(e.target.files[0]); e.target.value = ''; };
    $('#btn-new').onclick = newLesson;
    $('#btn-refresh-preview').onclick = renderPreview;

    $('#edit-modal-close').onclick = closeEditModal;
    $('#edit-modal-cancel').onclick = closeEditModal;
    $('#edit-modal-save').onclick = saveEditModal;
    $('#full-preview-close').onclick = () => $('#full-preview-modal').classList.remove('show');
    $('#edit-modal').addEventListener('click', e => { if (e.target.id === 'edit-modal') closeEditModal(); });
    $('#full-preview-modal').addEventListener('click', e => { if (e.target.id === 'full-preview-modal') $('#full-preview-modal').classList.remove('show'); });

    ['title', 'course', 'difficulty', 'icon', 'description', 'published'].forEach(k => {
      const el = $('#lesson-' + k);
      if (!el) return;
      el.addEventListener('input', () => {
        if (k === 'published') state.published = el.checked;
        else state[k === 'course' ? 'courseId' : k] = el.value;
      });
      if (k === 'published') el.addEventListener('change', () => state.published = el.checked);
    });

    renderCanvas();
    renderPreview();
  }

  async function loadLesson(id) {
    try {
      const d = await PQ.get('/api/admin/lessons/' + id);
      const l = d.lesson;
      state.lessonId = l.id;
      state.title = l.title;
      state.courseId = String(l.courseId);
      state.difficulty = l.difficulty;
      state.icon = l.icon;
      state.description = l.description || '';
      state.published = l.published;
      state.blocks = (l.blocks || []).map(b => ({ id: b.id, type: b.type, data: b.data || {} }));
      syncMeta();
      toast('УРОК ЗАГРУЖЕН', 'info');
    } catch (e) { toast(e.message, 'error'); }
  }

  function syncMeta() {
    $('#lesson-title').value = state.title;
    $('#lesson-course').value = state.courseId;
    $('#lesson-difficulty').value = state.difficulty;
    $('#lesson-icon').value = state.icon;
    $('#lesson-description').value = state.description;
    $('#lesson-published').checked = state.published;
  }

  function newLesson() {
    if (!confirm('Начать новый урок? Несохранённые изменения будут потеряны.')) return;
    state.lessonId = null;
    state.title = 'Новый урок';
    state.courseId = courses[0] ? String(courses[0].id) : '';
    state.difficulty = 'EASY';
    state.icon = '📖';
    state.description = '';
    state.published = true;
    state.blocks = [];
    history.replaceState(null, '', '/admin/constructor/');
    syncMeta();
    renderCanvas();
    renderPreview();
    toast('НОВЫЙ УРОК', 'info');
  }

  /* ---------------- операции с блоками ---------------- */
  function addBlock(type) {
    const def = BLOCK_TYPES[type];
    if (!def) return;
    const block = { id: newId(), type, data: def.defaults() };
    state.blocks.push(block);
    renderCanvas();
    renderPreview();
    openEditModal(block.id);
    toast('✨ Добавлен: ' + def.label, 'info');
  }

  function removeBlock(id) {
    state.blocks = state.blocks.filter(b => String(b.id) !== String(id));
    renderCanvas();
    renderPreview();
  }

  function moveBlock(id, dir) {
    const idx = state.blocks.findIndex(b => String(b.id) === String(id));
    const ni = idx + dir;
    if (idx < 0 || ni < 0 || ni >= state.blocks.length) return;
    [state.blocks[idx], state.blocks[ni]] = [state.blocks[ni], state.blocks[idx]];
    renderCanvas();
    renderPreview();
  }

  function duplicateBlock(id) {
    const idx = state.blocks.findIndex(b => String(b.id) === String(id));
    if (idx < 0) return;
    const copy = { id: newId(), type: state.blocks[idx].type, data: JSON.parse(JSON.stringify(state.blocks[idx].data)) };
    state.blocks.splice(idx + 1, 0, copy);
    renderCanvas();
    renderPreview();
    toast('📋 Блок дублирован', 'info');
  }

  function renderCanvas() {
    const list = $('#canvas-list');
    const n = state.blocks.length;
    $('#canvas-count').textContent = `${n} ${n === 1 ? 'блок' : (n >= 2 && n <= 4 ? 'блока' : 'блоков')}`;
    if (!n) {
      list.innerHTML = `<div class="canvas-empty"><div class="empty-ico">🏗️</div>
        <div class="empty-title">УРОК ПУСТ</div><div class="empty-text">Добавь блоки из палитры слева</div></div>`;
      return;
    }
    list.innerHTML = state.blocks.map((b, i) => {
      const def = BLOCK_TYPES[b.type] || { icon: '❔', label: b.type, category: 'theory' };
      return `<div class="block-card ${def.category}" data-id="${esc(b.id)}">
        <div class="block-index">${i + 1}</div>
        <div class="block-content">
          <div class="block-type">${def.icon} ${esc(def.label.toUpperCase())}</div>
          <div class="block-preview-text">${esc(previewText(b))}</div>
        </div>
        <div class="block-actions">
          <button class="block-btn" data-act="up" title="Вверх">↑</button>
          <button class="block-btn" data-act="down" title="Вниз">↓</button>
          <button class="block-btn" data-act="edit" title="Редактировать">✎</button>
          <button class="block-btn" data-act="dup" title="Дублировать">⧉</button>
          <button class="block-btn del" data-act="del" title="Удалить">×</button>
        </div>
      </div>`;
    }).join('');
    list.querySelectorAll('.block-btn').forEach(btn => {
      btn.onclick = e => {
        e.stopPropagation();
        const card = btn.closest('.block-card');
        const id = card.dataset.id;
        const act = btn.dataset.act;
        if (act === 'up') moveBlock(id, -1);
        else if (act === 'down') moveBlock(id, 1);
        else if (act === 'edit') openEditModal(id);
        else if (act === 'dup') duplicateBlock(id);
        else if (act === 'del' && confirm('Удалить блок?')) removeBlock(id);
      };
    });
  }

  function previewText(b) {
    const d = b.data || {};
    if (b.type === 'monster') return `${d.icon || '💻'} ${d.name || 'Практика'} · ${d.difficulty || 'EASY'}`;
    if (b.type === 'canvas') return `🎨 Холст · ${(d.target || []).length} фигур`;
    if (b.type === 'maze') return `🤖 Робот-лабиринт · ${(d.grid || []).length} строк`;
    if (b.type === 'heading') return `${d.icon || '🏷️'} ${d.title || 'Без названия'}`;
    if (b.type === 'code') return d.title || 'Блок кода';
    if (d.question) return String(d.question).replace(/\n/g, ' ').slice(0, 90);
    return (d.content || d.title || b.type).slice(0, 90);
  }

  /* ---------------- предпросмотр ---------------- */
  function renderPreview() {
    const body = $('#preview-body');
    if (!state.blocks.length) {
      body.innerHTML = `<div class="preview-empty"><div class="empty-ico">📖</div><div class="empty-text">Добавь блоки,<br>чтобы увидеть урок</div></div>`;
      return;
    }
    body.innerHTML = state.blocks.map(renderBlockPreview).join('');
  }

  function renderBlockPreview(b) {
    const d = b.data || {};
    switch (b.type) {
      case 'heading':
        return `<div class="pv-heading"><div class="ch">◆ ${esc(d.chapter || '')} ◆</div>
          <div class="tt"><span class="ico">${d.icon || '📖'}</span>${esc(d.title || '')}</div></div>`;
      case 'text':
        return `${d.visual ? '<div class="pv-quiz-label">🧠 ВИЗУАЛЬНАЯ СХЕМА</div>' : ''}<div class="pv-text">${d.content || ''}</div>`;
      case 'code':
        return `<div class="pv-code">${esc(d.code || '')}</div>`;
      case 'monster':
        return `<div class="pv-quiz" style="border-color:var(--red)">
          <div class="pv-quiz-head"><div class="pv-quiz-label">💻 ПРАКТИКА</div>
            <div class="pv-quiz-reward">+${d.reward?.xp || 60} XP</div></div>
          <div style="text-align:center;font-size:54px">${d.icon || '💻'}</div>
          <div class="pv-quiz-q" style="text-align:center">${esc(d.name || 'Практика')}</div>
          <div class="pv-text" style="font-size:14px">${d.task || ''}</div>
          <div style="font-size:12px;margin-top:6px;opacity:.7">${d.difficulty || 'EASY'} · награда ${d.reward?.gold || 15} 💰</div>
        </div>`;
      case 'canvas':
        return `<div class="pv-quiz" style="border-color:var(--red)">
          <div class="pv-quiz-head"><div class="pv-quiz-label">🎨 ХОЛСТ</div>
            <div class="pv-quiz-reward">+${d.reward?.xp || 70} XP</div></div>
          <div class="pv-quiz-q">${d.task || ''}</div>
          <div class="pv-code">${esc(d.starterCode || '')}</div>
          <div style="font-size:12px;margin-top:6px;opacity:.7">Эталон: ${(d.target || []).length} фигур · награда ${d.reward?.gold || 15} 💰</div>
        </div>`;
      case 'maze':
        return `<div class="pv-quiz" style="border-color:var(--red)">
          <div class="pv-quiz-head"><div class="pv-quiz-label">🤖 РОБОТ-ЛАБИРИНТ</div>
            <div class="pv-quiz-reward">+${d.reward?.xp || 70} XP</div></div>
          <div class="pv-quiz-q">${d.task || ''}</div>
          <div class="pv-code" style="line-height:1.25">${esc((d.grid || []).join('\n'))}</div>
          <div style="font-size:12px;margin-top:6px;opacity:.7">S — старт · G — флаг · * — звезда · награда ${d.reward?.gold || 15} 💰</div>
        </div>`;
      case 'quiz_choice':
        return quizPreview(d, d.options.map((o, i) => ({ letter: String.fromCharCode(65 + i), text: o, correct: i === d.correctIdx })));
      case 'quiz_multi':
        return quizPreview(d, d.options.map((o, i) => ({ letter: String.fromCharCode(65 + i), text: o, correct: (d.correctIdxs || []).includes(i) })));
      case 'quiz_extra':
        return quizPreview(d, d.items.map((o, i) => ({ letter: String.fromCharCode(65 + i), text: o, correct: i === d.extraIdx })), '🗑️ НАЙДИ ЛИШНЕЕ: ' + d.category);
      case 'quiz_equivalent':
        return codeQuiz('🎭 ЭКВИВАЛЕНТНЫЙ КОД', d, d.originalCode);
      case 'quiz_compare':
        return twoCodeQuiz('⚖️ СРАВНИ КОД', d, d.code1, d.code2);
      case 'quiz_whatif':
        return twoCodeQuiz('🔮 ЧТО ЕСЛИ...', d, d.originalCode, d.modifiedCode);
      case 'quiz_fix':
        return codeQuiz('🐛 ИСПРАВЬ ОШИБКУ', d, d.brokenCode);
      case 'quiz_fill':
        return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">📝 ЗАПОЛНИ ПРОПУСК</div><div class="pv-quiz-reward">+12 XP</div></div>
          <div class="pv-quiz-q">${esc(d.question)}</div><div class="pv-code-inline">${esc(d.codeTemplate)}</div>
          <div style="font-size:13px">Ответ: <b style="color:var(--green)">${esc(d.answer)}</b></div></div>`;
      case 'quiz_input':
        return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">🔤 СВОБОДНЫЙ ВВОД</div><div class="pv-quiz-reward">+12 XP</div></div>
          <div class="pv-quiz-q">${esc(d.question).replace(/\n/g, '<br>')}</div>
          <div style="font-size:13px">Ответ: <b style="color:var(--green)">${esc(d.answer)}</b></div></div>`;
      case 'quiz_match':
        return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">🔗 СООТВЕТСТВИЕ</div><div class="pv-quiz-reward">+20 XP</div></div>
          <div class="pv-quiz-q">${esc(d.question)}</div>
          <div style="display:flex;flex-direction:column;gap:6px">${(d.left || []).map((l, i) => `
            <div class="pv-option"><div class="letter">${i + 1}</div><div style="flex:1">${esc(l)}</div>
            <div style="font-size:16px">→</div><div style="flex:1">${esc((d.right || [])[d.correctPairs?.[i]])}</div></div>`).join('')}</div></div>`;
      case 'quiz_parsons':
        return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">📊 УПОРЯДОЧИ</div><div class="pv-quiz-reward">+20 XP</div></div>
          <div class="pv-quiz-q">${esc(d.question)}</div>
          <div style="display:flex;flex-direction:column;gap:4px">${(d.correctOrder || []).map((oi, pos) => `
            <div class="pv-option"><div class="letter">${pos + 1}</div><div style="flex:1;font-family:var(--mono);font-size:13px">${esc(d.lines?.[oi])}</div></div>`).join('')}</div></div>`;
      case 'quiz_assemble':
        return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">🧩 СОБЕРИ КОД</div><div class="pv-quiz-reward">+22 XP</div></div>
          <div class="pv-quiz-q">${esc(d.question)}</div>
          <div style="display:flex;flex-direction:column;gap:4px">${(d.allLines || []).map((l, i) => `
            <div class="pv-option ${(d.correctLines || []).includes(i) ? 'correct' : ''}"><div class="letter">${(d.correctLines || []).includes(i) ? '✓' : '✗'}</div>
            <div style="flex:1;font-family:var(--mono);font-size:13px">${esc(l)}</div></div>`).join('')}</div></div>`;
      case 'quiz_trace':
        return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">🌳 ТРАССИРОВКА</div><div class="pv-quiz-reward">+25 XP</div></div>
          <div class="pv-quiz-q">${esc(d.question)}</div><div class="pv-code-inline">${esc(d.code)}</div>
          <div class="table-wrap"><table class="table" style="font-size:13px"><thead><tr>${(d.headers || []).map(h => `<th>${esc(h)}</th>`).join('')}</tr></thead>
          <tbody>${(d.rows || []).map(r => `<tr>${r.map(c => `<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div></div>`;
      case 'quiz_hotspot':
        return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">🎨 HOT SPOT</div><div class="pv-quiz-reward">+15 XP</div></div>
          <div class="pv-quiz-q">${esc(d.question)}</div><div class="pv-code-inline" style="font-size:15px">
          ${(d.parts || []).map(p => p.target ? `<span style="background:var(--green);color:#fff;padding:2px 6px;border:2px solid #000">${esc(p.text)}</span>` : esc(p.text)).join('')}</div></div>`;
      case 'quiz_output':
        return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">🖥️ СОБЕРИ ВЫВОД</div><div class="pv-quiz-reward">+26 XP</div></div>
          <div class="pv-code-inline">${esc(d.code)}</div><div class="pv-quiz-q">${esc(d.question)}</div>
          <div class="pv-options">${(d.correctOrder || []).map((oi, pos) => `
            <div class="pv-option correct"><div class="letter">${pos + 1}</div>
            <div style="flex:1;font-family:var(--mono);font-size:13px">${esc((d.lines || [])[oi])}</div></div>`).join('')}</div></div>`;
      case 'quiz_expr':
        return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">🧮 СОБЕРИ ВЫРАЖЕНИЕ</div><div class="pv-quiz-reward">+28 XP</div></div>
          <div class="pv-quiz-q">${esc(d.question)}</div>
          <div class="pv-code-inline">${(d.solutionOrder || []).map(i => esc((d.tokens || [])[i] || '')).join(' ')} = ${esc(d.target)}</div>
          <div class="pv-text" style="font-size:12px">Токены: ${(d.tokens || []).map(t => `<b>${esc(t)}</b>`).join(' · ')}</div></div>`;
      case 'quiz_bugline':
        return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">🐞 НАЙДИ СТРОКУ С БАГОМ</div><div class="pv-quiz-reward">+22 XP</div></div>
          <div class="pv-quiz-q">${esc(d.question)}</div>
          ${d.symptom ? `<div class="pv-code-inline">${esc(d.symptom)}</div>` : ''}
          <div class="pv-code-inline">${String(d.code || '').split('\n').map((l, i) => `
            <div style="${i + 1 === Number(d.answerLine) ? 'background:var(--yellow)' : ''}">${i + 1}. ${esc(l)}</div>`).join('')}</div></div>`;
      case 'quiz_blitz':
        return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">⚡ БЛИЦ</div><div class="pv-quiz-reward">+30 XP</div></div>
          <div class="pv-quiz-q">${esc(d.question)}</div>
          <div style="font-size:12px;font-weight:800;margin-bottom:8px">⏱ ${esc(d.seconds || 45)} сек · нужно ${esc(d.passScore || Math.ceil((d.items || []).length * 0.7))} верных</div>
          <div class="pv-options">${(d.items || []).map(it => `<div class="pv-option ${it.answer ? 'correct' : ''}">
            <div class="letter">${it.answer ? '✓' : '✗'}</div>
            <div style="flex:1">${esc(it.text)}${it.code ? `<div style="font-family:var(--mono);font-size:11px;opacity:.7;margin-top:3px">${esc(it.code)}</div>` : ''}</div>
          </div>`).join('')}</div></div>`;
      default:
        return '';
    }
  }

  function quizPreview(d, options, label) {
    return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">${label || '🎯 ЗАДАНИЕ'}</div>
      <div class="pv-quiz-reward">+10 XP</div></div><div class="pv-quiz-q">${esc(d.question)}</div>
      <div class="pv-options">${options.map(o => `<div class="pv-option ${o.correct ? 'correct' : ''}">
        <div class="letter">${o.letter}</div><div style="flex:1">${esc(o.text)}</div></div>`).join('')}</div></div>`;
  }

  function codeQuiz(label, d, code) {
    return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">${label}</div><div class="pv-quiz-reward">+12 XP</div></div>
      <div class="pv-code-inline">${esc(code)}</div><div class="pv-quiz-q">${esc(d.question)}</div>
      <div class="pv-options">${(d.options || []).map((o, i) => `<div class="pv-option ${i === d.correctIdx ? 'correct' : ''}">
        <div class="letter">${String.fromCharCode(65 + i)}</div><div style="flex:1">${esc(o)}</div></div>`).join('')}</div></div>`;
  }

  function twoCodeQuiz(label, d, a, b) {
    return `<div class="pv-quiz"><div class="pv-quiz-head"><div class="pv-quiz-label">${label}</div><div class="pv-quiz-reward">+12 XP</div></div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px"><div class="pv-code-inline">${esc(a)}</div><div class="pv-code-inline">${esc(b)}</div></div>
      <div class="pv-quiz-q">${esc(d.question)}</div>
      <div class="pv-options">${(d.options || []).map((o, i) => `<div class="pv-option ${i === d.correctIdx ? 'correct' : ''}">
        <div class="letter">${String.fromCharCode(65 + i)}</div><div style="flex:1">${esc(o)}</div></div>`).join('')}</div></div>`;
  }

  /* ---------------- модалка редактирования ---------------- */
  function openEditModal(id) {
    const block = state.blocks.find(b => String(b.id) === String(id));
    if (!block) return;
    state.editingId = block.id;
    const def = BLOCK_TYPES[block.type] || { icon: '❔', label: block.type };
    $('#edit-modal-title').textContent = `${def.icon} ${def.label.toUpperCase()}`;
    $('#edit-modal-body').innerHTML = renderEditForm(block);
    $('#edit-modal').classList.add('show');
    attachFormHandlers();
  }

  function closeEditModal() {
    $('#edit-modal').classList.remove('show');
    state.editingId = null;
  }

  function editingBlock() {
    return state.blocks.find(b => String(b.id) === String(state.editingId));
  }

  function saveEditModal() {
    const block = editingBlock();
    if (!block) return;
    const data = collectFormData(block.type);
    if (!data) return;
    block.data = data;
    closeEditModal();
    renderCanvas();
    renderPreview();
    toast('💾 Блок сохранён', 'gold');
  }

  /* ---------------- формы ---------------- */
  function renderEditForm(block) {
    const d = block.data || {};
    switch (block.type) {
      case 'heading':
        return field('НОМЕР ГЛАВЫ', `<input class="form-input" data-field="chapter" value="${esc(d.chapter)}">`) +
          field('ИКОНКА', `<input class="form-input" data-field="icon" maxlength="4" value="${esc(d.icon)}">`) +
          field('ЗАГОЛОВОК', `<input class="form-input" data-field="title" value="${esc(d.title)}">`);
      case 'text':
        return field('ТЕКСТ (HTML: &lt;b&gt;, &lt;code&gt;, &lt;br&gt;)', `<textarea class="form-textarea" data-field="content" rows="8">${esc(d.content)}</textarea>`) +
          field('ВИД', `<label class="option-row" style="border:2.5px solid var(--ink);border-radius:10px;padding:10px 12px;background:var(--bg-soft)">
            <input type="checkbox" data-field="visual" ${d.visual ? 'checked' : ''}>
            <b>Визуальная схема</b> — отдельная страница с иконкой 🧠 и подписью «Схема»
          </label>`);
      case 'code':
        return field('ЗАГОЛОВОК', `<input class="form-input" data-field="title" value="${esc(d.title || '')}">`) +
          field('КОД', `<textarea class="form-textarea" data-field="code" rows="10">${esc(d.code)}</textarea>`) +
          field('ПРИМЕЧАНИЕ (необязательно)', `<input class="form-input" data-field="note" value="${esc(d.note || '')}">`);

      case 'quiz_choice':
      case 'quiz_equivalent':
      case 'quiz_compare':
      case 'quiz_whatif':
      case 'quiz_fix':
        return optionsForm(block);
      case 'quiz_multi':
        return multiForm(block);
      case 'quiz_extra':
        return field('КАТЕГОРИЯ', `<input class="form-input" data-field="category" value="${esc(d.category)}">`) +
          field('ЭЛЕМЕНТЫ (отметь лишний)', `<div id="options-list">${d.items.map((o, i) => `
            <div class="option-row"><input type="radio" name="extra" value="${i}" ${i === d.extraIdx ? 'checked' : ''} data-correct="extra">
            <input type="text" data-opt="${i}" value="${esc(o)}"></div>`).join('')}</div>`) +
          renderMsgFields(d);
      case 'quiz_fill':
        return field('ВОПРОС', `<textarea class="form-textarea" data-field="question" rows="2">${esc(d.question)}</textarea>`) +
          field('ШАБЛОН КОДА (___ — пропуск)', `<textarea class="form-textarea" data-field="codeTemplate" rows="5">${esc(d.codeTemplate)}</textarea>`) +
          field('ПРАВИЛЬНЫЙ ОТВЕТ', `<input class="form-input" data-field="answer" value="${esc(d.answer)}">`) +
          field('ДОПУСТИМЫЕ ВАРИАНТЫ (через запятую)', `<input class="form-input" data-field="acceptCsv" value="${esc((d.accept || []).join(', '))}">`) +
          field('ПОДСКАЗКА', `<input class="form-input" data-field="hint" value="${esc(d.hint || '')}">`) + renderMsgFields(d);
      case 'quiz_input':
        return field('ВОПРОС', `<textarea class="form-textarea" data-field="question" rows="3">${esc(d.question)}</textarea>`) +
          field('ПРАВИЛЬНЫЙ ОТВЕТ', `<input class="form-input" data-field="answer" value="${esc(d.answer)}">`) +
          field('ДОПУСТИМЫЕ ВАРИАНТЫ (через запятую)', `<input class="form-input" data-field="acceptCsv" value="${esc((d.accept || []).join(', '))}">`) +
          field('ПОДСКАЗКА', `<input class="form-input" data-field="hint" value="${esc(d.hint || '')}">`) + renderMsgFields(d);
      case 'quiz_match':
        return field('ВОПРОС', `<textarea class="form-textarea" data-field="question" rows="2">${esc(d.question)}</textarea>`) +
          field('ПАРЫ (лево → право)', `<div id="match-list">${d.left.map((l, i) => `
            <div class="form-row" style="margin-bottom:8px">
              <input class="form-input" data-left="${i}" value="${esc(l)}" placeholder="Слева">
              <input class="form-input" data-right="${i}" value="${esc(d.right[i])}" placeholder="Справа">
            </div>`).join('')}</div><button class="btn-add-option" id="btn-add-pair">+ ДОБАВИТЬ ПАРУ</button>`) +
          renderMsgFields(d);
      case 'quiz_parsons':
        return field('ВОПРОС', `<textarea class="form-textarea" data-field="question" rows="2">${esc(d.question)}</textarea>`) +
          field('СТРОКИ (в правильном порядке)', `<div id="lines-list">${d.lines.map((l, i) => `
            <div class="option-row"><div class="idx" style="font-family:var(--pixel);font-size:10px;color:var(--purple);width:28px">${i + 1}.</div>
            <input type="text" data-line="${i}" value="${esc(l)}"></div>`).join('')}</div>
            <button class="btn-add-option" id="btn-add-line">+ ДОБАВИТЬ СТРОКУ</button>`) +
          renderMsgFields(d);
      case 'quiz_assemble':
        return field('ВОПРОС', `<textarea class="form-textarea" data-field="question" rows="2">${esc(d.question)}</textarea>`) +
          field('ВСЕ ФРАГМЕНТЫ (отметь нужные)', `<div id="lines-list">${d.allLines.map((l, i) => `
            <div class="option-row"><input type="checkbox" data-asm="${i}" ${d.correctLines.includes(i) ? 'checked' : ''}>
            <input type="text" data-asmline="${i}" value="${esc(l)}"></div>`).join('')}</div>
            <button class="btn-add-option" id="btn-add-asmline">+ ДОБАВИТЬ ФРАГМЕНТ</button>`) +
          renderMsgFields(d);
      case 'quiz_trace':
        return field('ВОПРОС', `<textarea class="form-textarea" data-field="question" rows="2">${esc(d.question)}</textarea>`) +
          field('КОД', `<textarea class="form-textarea" data-field="code" rows="4">${esc(d.code)}</textarea>`) +
          field('ТАБЛИЦА', `<div class="table-wrap"><table class="table-editor" id="trace-table">
            <thead><tr>${d.headers.map((h, i) => `<th><input data-thead="${i}" value="${esc(h)}"></th>`).join('')}<th style="width:36px"></th></tr></thead>
            <tbody>${d.rows.map((r, ri) => `<tr data-trow="${ri}">${r.map((c, ci) => `<td><input data-tcell="${ri}-${ci}" value="${esc(c)}"></td>`).join('')}
            <td><button class="option-remove" data-delrow="${ri}">×</button></td></tr>`).join('')}</tbody></table></div>
            <div style="display:flex;gap:6px"><button class="btn-add-option" id="btn-add-row">+ СТРОКА</button>
            <button class="btn-add-option" id="btn-add-col" style="background:var(--purple)">+ КОЛОНКА</button></div>`) +
          renderMsgFields(d);
      case 'quiz_hotspot':
        return field('ВОПРОС', `<textarea class="form-textarea" data-field="question" rows="2">${esc(d.question)}</textarea>`) +
          field('ЧАСТИ КОДА (отметь цель)', `<div id="parts-list">${d.parts.map((p, i) => `
            <div class="option-row"><input type="radio" name="target" value="${i}" ${p.target ? 'checked' : ''} data-hotspot="target">
            <input type="text" data-part="${i}" value="${esc(p.text)}"></div>`).join('')}</div>
            <button class="btn-add-option" id="btn-add-part">+ ДОБАВИТЬ ЧАСТЬ</button>`) +
          renderMsgFields(d);
      case 'quiz_output':
        return field('ВОПРОС', `<textarea class="form-textarea" data-field="question" rows="2">${esc(d.question)}</textarea>`) +
          field('КОД', `<textarea class="form-textarea" data-field="code" rows="5">${esc(d.code)}</textarea>`) +
          field('СТРОКИ ВЫВОДА (отметь реальные строки; в списке они должны идти в нужном порядке)', `<div id="out-list">${(d.lines || []).map((l, i) => `
            <div class="option-row"><input type="checkbox" data-out="${i}" ${(d.correctOrder || []).includes(i) ? 'checked' : ''}>
            <input type="text" data-outline="${i}" value="${esc(l)}"></div>`).join('')}</div>
            <button class="btn-add-option" id="btn-add-outline">+ ДОБАВИТЬ СТРОКУ</button>`) +
          renderMsgFields(d);
      case 'quiz_expr':
        return field('ВОПРОС', `<textarea class="form-textarea" data-field="question" rows="2">${esc(d.question)}</textarea>`) +
          field('ТОКЕНЫ (через запятую)', `<input class="form-input" data-field="tokensCsv" value="${esc((d.tokens || []).join(', '))}">`) +
          field('ЦЕЛЬ', `<input class="form-input" type="number" data-field="target" value="${esc(d.target)}">`) +
          field('ВЕРНЫЙ ПОРЯДОК (индексы токенов через запятую, с нуля)', `<input class="form-input" data-field="solutionOrderCsv" value="${esc((d.solutionOrder || []).join(', '))}">`) +
          field('ПОДСКАЗКА', `<input class="form-input" data-field="hint" value="${esc(d.hint || '')}">`) +
          renderMsgFields(d);
      case 'quiz_bugline':
        return field('ВОПРОС', `<textarea class="form-textarea" data-field="question" rows="2">${esc(d.question)}</textarea>`) +
          field('КОД', `<textarea class="form-textarea" data-field="code" rows="6">${esc(d.code)}</textarea>`) +
          field('НОМЕР СТРОКИ С ОШИБКОЙ (с единицы)', `<input class="form-input" type="number" min="1" data-field="answerLine" value="${esc(d.answerLine)}">`) +
          field('СООБЩЕНИЕ ОБ ОШИБКЕ / УПАВШИЙ ТЕСТ', `<input class="form-input" data-field="symptom" value="${esc(d.symptom || '')}">`) +
          field('ПОДСКАЗКА', `<input class="form-input" data-field="hint" value="${esc(d.hint || '')}">`) +
          renderMsgFields(d);
      case 'quiz_blitz':
        return field('ВОПРОС', `<textarea class="form-textarea" data-field="question" rows="2">${esc(d.question)}</textarea>`) +
          `<div class="form-row">
            ${field('СЕКУНД НА БЛИЦ', `<input class="form-input" type="number" min="10" max="180" data-field="seconds" value="${esc(d.seconds || 45)}">`)}
            ${field('СКОЛЬКО ВЕРНЫХ НУЖНО', `<input class="form-input" type="number" min="1" data-field="passScore" value="${esc(d.passScore || Math.ceil((d.items || []).length * 0.7))}">`)}
          </div>` +
          field('УТВЕРЖДЕНИЯ (галочка — утверждение верное)', `<div id="blitz-list">${(d.items || []).map((it, i) => `
            <div class="blitz-edit-row">
              <label class="blitz-tick"><input type="checkbox" data-blitz-answer="${i}" ${it.answer ? 'checked' : ''}> верно</label>
              <input class="form-input" data-blitz-text="${i}" value="${esc(it.text || '')}" placeholder="Утверждение">
              <input class="form-input" data-blitz-code="${i}" value="${esc(it.code || '')}" placeholder="Код (необязательно)">
              <button type="button" class="option-remove" data-del-blitz="${i}">×</button>
            </div>`).join('')}</div>
            <button class="btn-add-option" id="btn-add-blitz">+ ДОБАВИТЬ УТВЕРЖДЕНИЕ</button>`) +
          renderMsgFields(d);
      case 'monster':
        return monsterForm(d);
      case 'canvas':
        return field('ЗАДАНИЕ (HTML разрешён)', `<textarea class="form-textarea" data-field="task" rows="4">${esc(d.task)}</textarea>`) +
          field('СТАРТОВЫЙ КОД', `<textarea class="form-textarea" data-field="starterCode" rows="8">${esc(d.starterCode)}</textarea>`) +
          field('ЭТАЛОННЫЕ ФИГУРЫ (JSON-массив)', `<textarea class="form-textarea" data-field="targetJson" rows="10">${esc(JSON.stringify(d.target || [], null, 2))}</textarea>`) +
          field('ПОДСКАЗКА', `<textarea class="form-textarea" data-field="hint" rows="2">${esc(d.hint || '')}</textarea>`) +
          `<div class="form-row">
            ${field('ОБЯЗАТЕЛЬНЫЙ ПАТТЕРН (regex, необязательно)', `<input class="form-input" data-field="requiredPattern" value="${esc(d.requiredPattern || '')}">`)}
            ${field('ЗАПРЕЩЁННЫЙ ПАТТЕРН (regex, необязательно)', `<input class="form-input" data-field="forbiddenPattern" value="${esc(d.forbiddenPattern || '')}">`)}
          </div>
          <div class="form-row">
            ${field('XP', `<input class="form-input" type="number" data-reward="xp" value="${d.reward?.xp || 70}">`)}
            ${field('ЗОЛОТО', `<input class="form-input" type="number" data-reward="gold" value="${d.reward?.gold || 15}">`)}
          </div>
          ${field('ЭТАЛОННОЕ РЕШЕНИЕ (необязательно)', `<textarea class="form-textarea" data-field="solution" rows="3">${esc(d.solution || '')}</textarea>`)}` +
          renderMsgFields(d);
      case 'maze':
        return field('ЗАДАНИЕ (HTML разрешён)', `<textarea class="form-textarea" data-field="task" rows="4">${esc(d.task)}</textarea>`) +
          field('ЛАБИРИНТ (S — старт, G — флаг, * — звезда, # — стена; одна строка = один ряд)', `<textarea class="form-textarea" data-field="gridText" rows="10" style="font-family:var(--mono)">${esc((d.grid || []).join('\n'))}</textarea>`) +
          field('СТАРТОВЫЙ КОД', `<textarea class="form-textarea" data-field="starterCode" rows="6">${esc(d.starterCode)}</textarea>`) +
          field('ПОДСКАЗКА', `<textarea class="form-textarea" data-field="hint" rows="2">${esc(d.hint || '')}</textarea>`) +
          `<div class="form-row">
            ${field('ОБЯЗАТЕЛЬНЫЙ ПАТТЕРН (regex, необязательно)', `<input class="form-input" data-field="requiredPattern" value="${esc(d.requiredPattern || '')}">`)}
            ${field('ЗАПРЕЩЁННЫЙ ПАТТЕРН (regex, необязательно)', `<input class="form-input" data-field="forbiddenPattern" value="${esc(d.forbiddenPattern || '')}">`)}
          </div>
          <div class="form-row">
            ${field('XP', `<input class="form-input" type="number" data-reward="xp" value="${d.reward?.xp || 70}">`)}
            ${field('ЗОЛОТО', `<input class="form-input" type="number" data-reward="gold" value="${d.reward?.gold || 15}">`)}
          </div>
          ${field('ЭТАЛОННОЕ РЕШЕНИЕ (необязательно)', `<textarea class="form-textarea" data-field="solution" rows="3">${esc(d.solution || '')}</textarea>`)}` +
          renderMsgFields(d);
      default:
        return '<p>Неизвестный тип блока.</p>';
    }
  }

  function field(label, inner) {
    return `<div class="form-group"><label class="form-label">${label}</label>${inner}</div>`;
  }

  function optionsForm(block) {
    const d = block.data;
    const codeField = d.originalCode !== undefined ? 'originalCode' : d.code1 !== undefined ? 'code1' : d.brokenCode !== undefined ? 'brokenCode' : null;
    const code2Field = d.modifiedCode !== undefined ? 'modifiedCode' : d.code2 !== undefined ? 'code2' : null;
    let html = '';
    if (codeField) html += field('КОД', `<textarea class="form-textarea" data-field="${codeField}" rows="4">${esc(d[codeField])}</textarea>`);
    if (code2Field) html += field('ВТОРОЙ КОД', `<textarea class="form-textarea" data-field="${code2Field}" rows="4">${esc(d[code2Field])}</textarea>`);
    html += field('ВОПРОС', `<textarea class="form-textarea" data-field="question" rows="2">${esc(d.question)}</textarea>`);
    html += field('ВАРИАНТЫ (отметь правильный)', `<div id="options-list">${d.options.map((o, i) => `
      <div class="option-row"><input type="radio" name="correct" value="${i}" ${i === d.correctIdx ? 'checked' : ''} data-correct="correctIdx">
      <input type="text" data-opt="${i}" value="${esc(o)}"></div>`).join('')}</div>
      <button class="btn-add-option" id="btn-add-opt">+ ДОБАВИТЬ ВАРИАНТ</button>`);
    return html + renderMsgFields(d);
  }

  function multiForm(block) {
    const d = block.data;
    return field('ВОПРОС', `<textarea class="form-textarea" data-field="question" rows="2">${esc(d.question)}</textarea>`) +
      field('ВАРИАНТЫ (отметь все правильные)', `<div id="options-list">${d.options.map((o, i) => `
        <div class="option-row"><input type="checkbox" data-multi="${i}" ${d.correctIdxs.includes(i) ? 'checked' : ''}>
        <input type="text" data-opt="${i}" value="${esc(o)}"></div>`).join('')}</div>
        <button class="btn-add-option" id="btn-add-opt">+ ДОБАВИТЬ ВАРИАНТ</button>`) +
      renderMsgFields(d);
  }

  function monsterForm(d) {
    return `<div class="form-row">
        ${field('НАЗВАНИЕ', `<input class="form-input" data-field="name" value="${esc(d.name)}">`)}
        ${field('ИКОНКА', `<input class="form-input" data-field="icon" maxlength="4" value="${esc(d.icon)}">`)}
      </div>
      <div class="form-row">
        ${field('СЛОЖНОСТЬ', `<select class="form-select" data-field="difficulty">${['EASY', 'MEDIUM', 'HARD'].map(x => `<option ${x === d.difficulty ? 'selected' : ''}>${x}</option>`).join('')}</select>`)}
        ${field('STDIN', `<input class="form-input" data-field="stdin" value="${esc(d.stdin || '')}">`)}
      </div>
      ${field('ЗАДАНИЕ (HTML разрешён)', `<textarea class="form-textarea" data-field="task" rows="4">${esc(d.task)}</textarea>`)}
      ${field('СТАРТОВЫЙ КОД', `<textarea class="form-textarea" data-field="starterCode" rows="6">${esc(d.starterCode)}</textarea>`)}
      ${field('ПОДСКАЗКА', `<textarea class="form-textarea" data-field="hint" rows="2">${esc(d.hint || '')}</textarea>`)}
      ${field('ОЖИДАЕМЫЙ ВЫВОД (точное совпадение, необязательно)', `<textarea class="form-textarea" data-field="expectedOutput" rows="3">${esc(d.expectedOutput || '')}</textarea>`)}
      <div class="form-row">
        ${field('ОБЯЗАТЕЛЬНЫЙ ПАТТЕРН (regex, необязательно)', `<input class="form-input" data-field="requiredPattern" value="${esc(d.requiredPattern || '')}">`)}
        ${field('ЗАПРЕЩЁННЫЙ ПАТТЕРН (regex, необязательно)', `<input class="form-input" data-field="forbiddenPattern" value="${esc(d.forbiddenPattern || '')}">`)}
      </div>
      <div class="form-row">
        ${field('XP', `<input class="form-input" type="number" data-reward="xp" value="${d.reward?.xp || 60}">`)}
        ${field('ЗОЛОТО', `<input class="form-input" type="number" data-reward="gold" value="${d.reward?.gold || 15}">`)}
      </div>
      ${field('ТЕСТЫ (JSON-массив вида [{"name":"Тест 1","code":"assert ..."}])', `<textarea class="form-textarea" data-field="testsJson" rows="6">${esc(JSON.stringify(d.tests || [], null, 2))}</textarea>`)}
      ${field('ЭТАЛОННОЕ РЕШЕНИЕ (необязательно)', `<textarea class="form-textarea" data-field="solution" rows="3">${esc(d.solution || '')}</textarea>`)}`;
  }

  function renderMsgFields(d) {
    return `<div class="form-row">
      ${field('✓ СООБЩЕНИЕ ОБ УСПЕХЕ', `<input class="form-input" data-field="successMsg" value="${esc(d.successMsg || 'Верно!')}">`)}
      ${field('✗ СООБЩЕНИЕ ОБ ОШИБКЕ', `<input class="form-input" data-field="errorMsg" value="${esc(d.errorMsg || 'Неверно.')}">`)}
    </div>`;
  }

  /* ---------------- обработчики форм ---------------- */
  function attachFormHandlers() {
    const add = (sel, fn) => { const el = $(sel); if (el) el.onclick = fn; };
    add('#btn-add-opt', () => {
      const b = editingBlock();
      if (b.data.options) b.data.options.push('Новый вариант');
      else if (b.data.items) b.data.items.push('Новый элемент');
      openEditModal(b.id);
    });
    add('#btn-add-pair', () => {
      const b = editingBlock();
      b.data.left.push('Новый'); b.data.right.push('Соответствие');
      b.data.correctPairs = b.data.right.map((_, i) => i);
      openEditModal(b.id);
    });
    add('#btn-add-line', () => {
      const b = editingBlock();
      b.data.lines.push('новая строка');
      b.data.correctOrder = b.data.lines.map((_, i) => i);
      openEditModal(b.id);
    });
    add('#btn-add-asmline', () => {
      const b = editingBlock();
      b.data.allLines.push('новый фрагмент');
      openEditModal(b.id);
    });
    add('#btn-add-part', () => {
      const b = editingBlock();
      b.data.parts.push({ text: 'часть', target: false });
      openEditModal(b.id);
    });
    add('#btn-add-outline', () => {
      const b = editingBlock();
      b.data.lines = b.data.lines || [];
      b.data.lines.push('новая строка');
      openEditModal(b.id);
    });
    add('#btn-add-blitz', () => {
      const b = editingBlock();
      b.data.items = b.data.items || [];
      b.data.items.push({ text: 'Новое утверждение', code: '', answer: true });
      b.data.passScore = Math.max(1, Math.round(b.data.items.length * 0.7));
      openEditModal(b.id);
    });
    $$('[data-del-blitz]').forEach(btn => btn.onclick = () => {
      const b = editingBlock();
      b.data.items.splice(parseInt(btn.dataset.delBlitz), 1);
      b.data.passScore = Math.max(1, Math.round(b.data.items.length * 0.7));
      openEditModal(b.id);
    });
    add('#btn-add-row', () => {
      const b = editingBlock();
      b.data.rows.push(new Array(b.data.headers.length).fill(''));
      openEditModal(b.id);
    });
    add('#btn-add-col', () => {
      const b = editingBlock();
      b.data.headers.push('Колонка');
      b.data.rows.forEach(r => r.push(''));
      openEditModal(b.id);
    });
    $$('[data-delrow]').forEach(btn => btn.onclick = () => {
      const b = editingBlock();
      b.data.rows.splice(parseInt(btn.dataset.delrow), 1);
      openEditModal(b.id);
    });
  }

  /* ---------------- сбор данных ---------------- */
  function collectFormData(type) {
    const block = editingBlock();
    if (!block) return null;
    const d = JSON.parse(JSON.stringify(block.data));

    $$('[data-field]').forEach(el => {
      const k = el.dataset.field;
      if (k === 'acceptCsv') {
        d.accept = el.value.split(',').map(x => x.trim()).filter(Boolean);
        return;
      }
      if (k === 'tokensCsv') {
        d.tokens = el.value.split(',').map(x => x.trim()).filter(Boolean);
        return;
      }
      if (k === 'solutionOrderCsv') {
        d.solutionOrder = el.value.split(',').map(x => parseInt(x.trim())).filter(x => !isNaN(x));
        return;
      }
      if (k === 'visual') {
        d.visual = !!el.checked;
        return;
      }
      if (k === 'testsJson') {
        try {
          const arr = JSON.parse(el.value || '[]');
          if (!Array.isArray(arr)) throw new Error('tests должен быть массивом');
          d.tests = arr;
        } catch (e) {
          toast('Тесты: неверный JSON — ' + e.message, 'error');
          d.__badTests = true;
        }
        return;
      }
      d[k] = el.value;
    });
    if (d.__badTests) return null;
    delete d.__badTests;

    $$('[data-reward]').forEach(el => {
      d.reward = d.reward || {};
      d.reward[el.dataset.reward] = Number(el.value) || 0;
    });

    $$('[data-opt]').forEach(el => {
      const i = parseInt(el.dataset.opt);
      if (d.options) d.options[i] = el.value;
      if (d.items) d.items[i] = el.value;
    });

    const cr = $('[data-correct="correctIdx"]:checked');
    if (cr) d.correctIdx = parseInt(cr.value);
    const er = $('[data-correct="extra"]:checked');
    if (er) d.extraIdx = parseInt(er.value);
    const tr = $('[data-hotspot="target"]:checked');
    if (tr) {
      const idx = parseInt(tr.value);
      d.parts.forEach((p, i) => p.target = (i === idx));
    }
    $$('[data-part]').forEach(el => {
      const i = parseInt(el.dataset.part);
      if (d.parts && d.parts[i]) d.parts[i].text = el.value;
    });

    if (type === 'quiz_multi') {
      d.correctIdxs = [];
      $$('[data-multi]').forEach(el => { if (el.checked) d.correctIdxs.push(parseInt(el.dataset.multi)); });
    }
    if (type === 'quiz_match') {
      d.left = []; d.right = [];
      $$('[data-left]').forEach(el => d.left.push(el.value));
      $$('[data-right]').forEach(el => d.right.push(el.value));
      d.correctPairs = d.right.map((_, i) => i);
    }
    if (type === 'quiz_parsons') {
      d.lines = [];
      $$('[data-line]').forEach(el => d.lines.push(el.value));
      d.correctOrder = d.lines.map((_, i) => i);
    }
    if (type === 'quiz_assemble') {
      d.allLines = []; d.correctLines = [];
      $$('[data-asmline]').forEach(el => d.allLines.push(el.value));
      $$('[data-asm]').forEach(el => { if (el.checked) d.correctLines.push(parseInt(el.dataset.asm)); });
    }
    if (type === 'quiz_trace') {
      d.headers = [];
      $$('[data-thead]').forEach(el => d.headers.push(el.value));
      d.rows = [];
      const rowIdxs = [...new Set($$('[data-trow]').map(tr => parseInt(tr.dataset.trow)))];
      rowIdxs.forEach(ri => {
        const row = [];
        $$(`[data-tcell^="${ri}-"]`).forEach(td => row.push(td.value));
        d.rows.push(row);
      });
    }
    if (type === 'quiz_output') {
      d.lines = [];
      $$('[data-outline]').forEach(el => d.lines.push(el.value));
      const chosen = new Set($$('[data-out]').filter(el => el.checked).map(el => parseInt(el.dataset.out)));
      d.correctOrder = d.lines.map((_, i) => i).filter(i => chosen.has(i));
    }
    if (type === 'quiz_expr') {
      d.target = Number(d.target) || 0;
    }
    if (type === 'quiz_bugline') {
      d.answerLine = parseInt(d.answerLine) || 1;
    }
    if (type === 'quiz_blitz') {
      d.items = [];
      $$('[data-blitz-text]').forEach(el => {
        const i = parseInt(el.dataset.blitzText);
        const codeEl = $(`[data-blitz-code="${i}"]`);
        const ansEl = $(`[data-blitz-answer="${i}"]`);
        d.items.push({ text: el.value, code: codeEl ? codeEl.value : '', answer: !!(ansEl && ansEl.checked) });
      });
      d.seconds = parseInt(d.seconds) || 45;
      d.passScore = parseInt(d.passScore) || Math.max(1, Math.round(d.items.length * 0.7));
    }
    if (type === 'canvas') {
      try {
        const arr = JSON.parse(d.targetJson || '[]');
        if (!Array.isArray(arr)) throw new Error('нужен JSON-массив фигур');
        d.target = arr;
      } catch (e) {
        toast('Фигуры: неверный JSON — ' + e.message, 'error');
        return null;
      }
      delete d.targetJson;
    }
    if (type === 'maze') {
      d.grid = String(d.gridText || '').split(/\r?\n/).map(row => row.replace(/\s+$/, ''));
      while (d.grid.length && !d.grid[d.grid.length - 1]) d.grid.pop();
      delete d.gridText;
      if (!d.grid.some(row => row.includes('S')) || !d.grid.some(row => row.includes('G'))) {
        toast('В лабиринте нужны клетки S (старт) и G (флаг)', 'error');
        return null;
      }
    }
    return d;
  }

  /* ---------------- полный предпросмотр ---------------- */
  function showFullPreview() {
    $('#full-preview-body').innerHTML = `<div class="fp-lesson-title">${esc(state.title || 'Без названия')}</div>` +
      (state.blocks.length ? state.blocks.map(renderBlockPreview).join('') : '<div class="pv-text">Урок пока пуст.</div>');
    $('#full-preview-modal').classList.add('show');
  }

  /* ---------------- сохранение ---------------- */
  async function saveLesson() {
    const title = $('#lesson-title').value.trim();
    const courseId = Number($('#lesson-course').value);
    if (!title) { toast('Введи название урока', 'error'); return; }
    if (!courseId) { toast('Выбери курс', 'error'); return; }

    const body = {
      title,
      icon: $('#lesson-icon').value.trim() || '📖',
      description: $('#lesson-description').value.trim(),
      difficulty: $('#lesson-difficulty').value,
      courseId,
      published: $('#lesson-published').checked ? 1 : 0,
      blocks: state.blocks,
    };

    const btn = $('#btn-save');
    btn.disabled = true;
    btn.textContent = '⏳...';
    try {
      if (state.lessonId) {
        await PQ.patch('/api/admin/lessons/' + state.lessonId, body);
        toast('УРОК СОХРАНЁН 💾', 'gold');
      } else {
        const res = await PQ.post('/api/admin/lessons', body);
        state.lessonId = res.id;
        history.replaceState(null, '', '/admin/constructor/?lesson=' + res.id);
        toast('УРОК СОЗДАН 💾', 'gold');
      }
      state.title = title;
      state.courseId = String(courseId);
    } catch (e) {
      toast(e.message, 'error');
    } finally {
      btn.disabled = false;
      btn.textContent = '💾 СОХРАНИТЬ';
    }
  }

  /* ---------------- экспорт / импорт ---------------- */
  function exportJSON() {
    const data = {
      title: state.title,
      icon: state.icon,
      description: state.description,
      difficulty: state.difficulty,
      blocks: state.blocks,
      version: 1,
    };
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = (state.title || 'lesson').replace(/[^\wа-яё\-]+/gi, '_') + '.json';
    a.click();
    URL.revokeObjectURL(url);
    toast('ФАЙЛ УРОКА СОХРАНЁН ⬇', 'info');
  }

  function importJSON(file) {
    const reader = new FileReader();
    reader.onload = e => {
      try {
        let data = JSON.parse(e.target.result);
        if (Array.isArray(data.lessons)) data = data.lessons[0];
        if (!data || !Array.isArray(data.blocks)) throw new Error('нет массива blocks');
        state.blocks = data.blocks.map((b, i) => ({
          id: b.id || newId(), type: b.type, data: b.data || {},
        }));
        if (data.title) state.title = data.title;
        if (data.icon) state.icon = data.icon;
        if (data.description) state.description = data.description;
        if (data.difficulty) state.difficulty = data.difficulty;
        syncMeta();
        renderCanvas();
        renderPreview();
        toast('📂 УРОК ЗАГРУЖЕН В РЕДАКТОР', 'gold');
      } catch (err) {
        toast('Ошибка импорта: ' + err.message, 'error');
      }
    };
    reader.readAsText(file);
  }
})();
