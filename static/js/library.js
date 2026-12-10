/* Python Quest — личная библиотека материалов преподавателя */
(function () {
  const { $, esc, toast, fmt, confirm, overlay } = window.UI;
  const PQ = window.PQ;

  const VIS = { private: 'Только я', org: 'Организация', public: 'Публичный' };
  const DIFF = { EASY: 'Лёгкий', MEDIUM: 'Средний', HARD: 'Сложный' };
  const BLOCK = {
    heading: { label: 'Раздел', ico: '📌' },
    text: { label: 'Текст', ico: '📝' },
    code: { label: 'Код', ico: '💻' },
    quiz_choice: { label: 'Квиз · выбор', ico: '✅' },
    quiz_multi: { label: 'Квиз · несколько', ico: '☑️' },
    quiz_input: { label: 'Квиз · ввод', ico: '⌨️' },
  };

  let data = null;          // список библиотеки
  let course = null;        // карточка курса + уроки
  let editing = null;       // id урока в редакторе
  let work = [];            // рабочие блоки
  let workMeta = null;      // мета урока
  let uidSeq = 0;

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    await PQ.loadUser();
    if (!PQ.user) {
      $('#lib-root').innerHTML = `<div class="card"><div class="empty-state">
        <div class="ico">🔐</div><div class="empty-title">Войди в аккаунт</div>
        <p>Свои курсы и уроки хранятся в профиле преподавателя.</p>
        <a class="btn btn-coral" href="/login/?next=/library/">Войти</a>
      </div></div>`;
      return;
    }
    document.addEventListener('click', onClick);
    document.addEventListener('submit', onSubmit);
    document.addEventListener('input', onInput);
    document.addEventListener('change', onChange);
    await load();
  }

  async function load() {
    const id = Number(PQ.params().get('id') || 0);
    if (id) { await loadCourse(id); return; }
    await loadList();
  }

  async function loadList() {
    const root = $('#lib-root');
    try {
      data = await PQ.get('/api/library');
      renderList();
    } catch (e) {
      root.innerHTML = errorCard(e.message);
    }
  }

  async function loadCourse(id) {
    const root = $('#lib-root');
    try {
      if (!data) data = await PQ.get('/api/library');
      course = await PQ.get('/api/library/courses/' + id);
      renderCourse();
    } catch (e) {
      root.innerHTML = `<div class="card"><div class="empty-state">
        <div class="ico">🚫</div><div class="empty-title">Материал недоступен</div>
        <p>${esc(e.message)}</p>
        <a class="btn btn-coral" href="/library/">← Все материалы</a>
      </div></div>`;
    }
  }

  /* -------------------------------------------------------------- список */
  function renderList() {
    const intro = $('#lib-intro');
    if (intro) intro.classList.remove('hidden');
    const mine = data.mine || [];
    const shared = data.shared || [];
    const system = data.system || [];
    const orgs = data.orgs || [];

    $('#lib-root').innerHTML = `
      <div class="proj-layout">
        <div>
          <section class="card">
            <div class="card-head"><h2>🗂️ Мои материалы</h2><span class="tag coral">${mine.length}</span></div>
            ${mine.length ? `<div class="lib-grid">${mine.map(c => libCard(c, true)).join('')}</div>`
              : `<div class="empty-state" style="padding:22px 12px"><div class="ico">✍️</div>
                 <div class="empty-title">Пока пусто</div>
                 <p>Создай свой первый курс справа или скопируй системный из каталога ниже.</p></div>`}
          </section>

          ${shared.length ? `<section class="card">
            <div class="card-head"><h2>👥 Материалы команды</h2><span class="tag soft">${shared.length}</span></div>
            <div class="lib-grid">${shared.map(c => libCard(c, true)).join('')}</div>
          </section>` : ''}

          <section class="card">
            <div class="card-head"><h2>📚 Системный каталог</h2><span class="tag soft">${system.length}</span></div>
            <p class="tiny muted" style="margin:0 0 6px">Скопируй готовый курс в свою библиотеку и переделай под учеников — оригинал не изменится.</p>
            <div class="lib-grid">${system.map(c => libCard(c, false)).join('')}</div>
          </section>
        </div>

        <aside>
          <section class="card">
            <div class="card-head"><h2>➕ Новый курс</h2><span class="tag coral">свой материал</span></div>
            <form id="create-course-form" class="lib-create">
              <div class="field">
                <label for="lib-title">Название</label>
                <input class="form-input" id="lib-title" maxlength="100" placeholder="Например, Python с нуля для ОГЭ" required>
              </div>
              <div class="row" style="gap:8px">
                <div class="field" style="flex:0 0 84px">
                  <label for="lib-icon">Иконка</label>
                  <input class="form-input" id="lib-icon" maxlength="8" placeholder="🐍">
                </div>
                <div class="field" style="flex:1">
                  <label for="lib-diff">Сложность</label>
                  <select class="form-select" id="lib-diff">
                    ${(data.difficulties || []).map(d => `<option value="${esc(d.key)}">${esc(d.label)}</option>`).join('')}
                  </select>
                </div>
              </div>
              <div class="field">
                <label for="lib-org">Пространство</label>
                <select class="form-select" id="lib-org">
                  ${orgs.map(o => `<option value="${o.id}">${esc(o.name)}${o.isPersonal ? ' · личный' : ''}</option>`).join('')}
                </select>
              </div>
              <div class="field">
                <label for="lib-vis">Видимость</label>
                <select class="form-select" id="lib-vis">
                  ${(data.visibilities || []).map(v => `<option value="${esc(v.key)}">${esc(v.label)}</option>`).join('')}
                </select>
              </div>
              <div class="field">
                <label for="lib-desc">Описание</label>
                <textarea class="form-input" id="lib-desc" maxlength="600" rows="3" placeholder="Кому и зачем этот курс"></textarea>
              </div>
              <button class="btn btn-coral btn-block" type="submit">Создать курс</button>
            </form>
          </section>

          <section class="card">
            <div class="card-head"><h2>💡 Как это работает</h2></div>
            <div class="org-steps">
              <div><b>1. Создай курс</b><span>Личный — видишь только ты, «Организация» — вся команда.</span></div>
              <div><b>2. Собери уроки</b><span>Разделы, текст, код и квизы. Ученик проходит их как обычный урок.</span></div>
              <div><b>3. Назначь классу</b><span>Курс появится в заданиях класса на странице «Классы».</span></div>
            </div>
          </section>
        </aside>
      </div>`;
  }

  function libCard(c, link) {
    const vis = c.visibility || 'private';
    const tag = link
      ? `<a class="lib-card" href="/library/?id=${c.id}">`
      : `<div class="lib-card">`;
    const close = link ? '</a>' : '</div>';
    const action = link
      ? `<span class="btn btn-sm btn-coral">${c.canManage ? 'Редактировать →' : 'Открыть →'}</span>`
      : `<button class="btn btn-sm btn-coral" type="button" data-copy-course="${c.id}" data-copy-title="${esc(c.title)}">Копировать в библиотеку</button>`;
    return `${tag}
      <div class="lib-card-top">
        <span class="lib-card-ico">${esc(c.icon || '📘')}</span>
        <div style="flex:1;min-width:0">
          <h3>${esc(c.title)}</h3>
          <p>${esc(c.description || 'Без описания')}</p>
        </div>
      </div>
      <div class="lib-badge-row">
        <span class="tag ${vis === 'private' ? 'soft' : 'yellow'}">${esc(VIS[vis] || vis)}</span>
        <span class="tag soft">${fmt(c.lessons || 0)} уроков</span>
        <span class="tag soft">${esc(DIFF[c.difficulty] || c.difficulty || 'Лёгкий')}</span>
        ${c.sourceId ? '<span class="tag coral">копия</span>' : ''}
      </div>
      <div class="lib-card-foot">
        <span class="tiny muted">${c.owner ? esc(c.owner.nick) : 'система'}${c.org ? ' · ' + esc(c.org.name) : ''}</span>
        ${action}
      </div>${close}`;
  }

  /* -------------------------------------------------------------- курс */
  function renderCourse() {
    const intro = $('#lib-intro');
    if (intro) intro.classList.add('hidden');
    const c = course.course;
    const canManage = course.canManage;
    const lessons = course.lessons || [];
    if (editing) { renderEditor(); return; }

    const hero = `
      <div class="lib-hero">
        <span class="lib-hero-ico">${esc(c.icon || '📘')}</span>
        <div class="lib-hero-body">
          <a href="/library/" class="tiny" style="color:var(--coral);font-weight:800">← Все материалы</a>
          <h1>${esc(c.title)}</h1>
          <p>${esc(c.description || 'Без описания')}</p>
          <div class="lib-badge-row" style="margin-top:10px">
            <span class="tag ${c.visibility === 'private' ? 'soft' : 'yellow'}">${esc(VIS[c.visibility] || c.visibility)}</span>
            <span class="tag soft">${esc(DIFF[c.difficulty] || c.difficulty)}</span>
            <span class="tag soft">${fmt(lessons.length)} уроков</span>
            ${c.org ? `<span class="tag soft">🏢 ${esc(c.org.name)}</span>` : ''}
            ${c.sourceId ? '<span class="tag coral">копия системного</span>' : ''}
          </div>
        </div>
      </div>`;

    const lessonRows = lessons.length ? lessons.map((l, i) => {
      const counts = countBlocks(l.blocks || []);
      return `<div class="lib-lesson">
        <span class="lib-lesson-idx lib-block-idx">${i + 1}</span>
        <span class="lib-lesson-ico">${esc(l.icon || '📖')}</span>
        <div class="lib-lesson-body">
          <b>${esc(l.title)}</b>
          <small>${counts} ${l.published === false ? ' · скрыт' : ''}</small>
        </div>
        ${canManage ? `<div class="lib-lesson-tools">
          <a class="btn btn-sm btn-ghost" href="/lessons/${Number(l.id)}/teach/" target="_blank" rel="noopener" title="Провести урок">▶</a>
          <button class="btn btn-sm btn-coral" type="button" data-edit-lesson="${l.id}">Редактировать</button>
          <button class="btn btn-sm btn-red" type="button" data-del-lesson="${l.id}" data-title="${esc(l.title)}">🗑</button>
        </div>` : ''}
      </div>`;
    }).join('') : `<div class="lib-empty">Уроков пока нет — добавь первый справа.</div>`;

    const settings = canManage ? `
      <section class="card">
        <div class="card-head"><h2>⚙️ Настройки курса</h2></div>
        <form id="course-settings-form" class="lib-create">
          <div class="field"><label for="cs-title">Название</label>
            <input class="form-input" id="cs-title" maxlength="100" value="${esc(c.title)}" required></div>
          <div class="row" style="gap:8px">
            <div class="field" style="flex:0 0 84px"><label for="cs-icon">Иконка</label>
              <input class="form-input" id="cs-icon" maxlength="8" value="${esc(c.icon || '')}"></div>
            <div class="field" style="flex:1"><label for="cs-diff">Сложность</label>
              <select class="form-select" id="cs-diff">
                ${Object.keys(DIFF).map(k => `<option value="${k}"${k === c.difficulty ? ' selected' : ''}>${DIFF[k]}</option>`).join('')}
              </select></div>
          </div>
          <div class="field"><label for="cs-vis">Видимость</label>
            <select class="form-select" id="cs-vis">
              ${(data ? data.visibilities : [{ key: 'private', label: 'Только я' }, { key: 'org', label: 'Организация' }])
                .map(v => `<option value="${esc(v.key)}"${v.key === c.visibility ? ' selected' : ''}>${esc(v.label)}</option>`).join('')}
            </select>
            <div class="lib-vis-note">«Организация» — курс видят и назначают все преподаватели пространства.</div>
          </div>
          <div class="field"><label for="cs-desc">Описание</label>
            <textarea class="form-input" id="cs-desc" maxlength="600" rows="3">${esc(c.description || '')}</textarea></div>
          <button class="btn btn-coral btn-block" type="submit">Сохранить настройки</button>
        </form>
      </section>

      <section class="card">
        <div class="card-head"><h2>➕ Добавить урок</h2></div>
        <form id="add-lesson-form" class="lib-create">
          <div class="row" style="gap:8px">
            <div class="field" style="flex:0 0 84px"><label for="al-icon">Иконка</label>
              <input class="form-input" id="al-icon" maxlength="8" placeholder="📖"></div>
            <div class="field" style="flex:1"><label for="al-title">Название урока</label>
              <input class="form-input" id="al-title" maxlength="120" placeholder="Введение" required></div>
          </div>
          <button class="btn btn-coral btn-block" type="submit">Добавить урок</button>
        </form>
      </section>

      <section class="card org-danger">
        <div class="card-head"><h2>⚙️ Опасная зона</h2></div>
        <div class="row" style="gap:8px;flex-wrap:wrap">
          <button class="btn btn-sm btn-ghost" type="button" data-duplicate-course="${c.id}">📄 Дублировать</button>
          <button class="btn btn-sm btn-red" type="button" id="delete-course">🗑 Удалить курс</button>
        </div>
        <p class="tiny muted" style="margin:10px 0 0">Удаление уберёт курс, его уроки и прогресс учеников по этим урокам.</p>
      </section>` : `
      <section class="card">
        <div class="card-head"><h2>🔒 Только просмотр</h2></div>
        <p class="muted" style="margin:0">Менять курс может автор или преподаватель организации.</p>
      </section>`;

    $('#lib-root').innerHTML = hero + `
      <div class="proj-layout">
        <div>
          <section class="card">
            <div class="card-head"><h2>📖 Уроки</h2><span class="tag soft">${lessons.length}</span></div>
            <div class="lib-lessons">${lessonRows}</div>
          </section>
        </div>
        <aside>${settings}</aside>
      </div>`;
  }

  function countBlocks(blocks) {
    const n = {};
    blocks.forEach(b => { n[b.type] = (n[b.type] || 0) + 1; });
    const parts = Object.keys(n).map(t => `${BLOCK[t] ? BLOCK[t].label : t} ×${n[t]}`);
    return parts.length ? parts.join(' · ') : 'пусто';
  }

  /* -------------------------------------------------------------- редактор урока */
  function openEditor(lessonId) {
    const lesson = (course.lessons || []).find(l => l.id === lessonId);
    if (!lesson) return;
    editing = lessonId;
    workMeta = {
      title: lesson.title || '', icon: lesson.icon || '', description: lesson.description || '',
      difficulty: lesson.difficulty || 'EASY', published: lesson.published !== false,
    };
    work = (lesson.blocks || []).map(b => ({
      uid: 'b' + (++uidSeq),
      id: b.id,
      type: b.type,
      data: JSON.parse(JSON.stringify(b.data || {})),
    }));
    work.forEach(b => {
      if (b.type === 'quiz_multi' && b.data.correctIdxsText == null) {
        b.data.correctIdxsText = (b.data.correctIdxs || []).join(', ');
      }
    });
    renderEditor();
  }

  function closeEditor() {
    editing = null; work = []; workMeta = null;
    renderCourse();
  }

  function renderEditor() {
    if (!workMeta) return;
    const lesson = (course.lessons || []).find(l => l.id === editing) || {};
    const hero = `
      <div class="lib-editor-head">
        <div>
          <a href="#" class="tiny" id="back-to-course" style="color:var(--coral);font-weight:800">← К уроку</a>
          <h1 style="margin:6px 0 2px;font-size:26px">${esc(lesson.icon || '📖')} ${esc(workMeta.title || 'Урок')}</h1>
          <p class="tiny muted" style="margin:0">Собери урок из блоков. Ученик увидит их в таком же порядке.</p>
        </div>
        <button class="btn btn-coral" type="button" id="save-lesson">💾 Сохранить урок</button>
      </div>`;

    const meta = `
      <section class="card">
        <div class="card-head"><h2>📋 Параметры урока</h2></div>
        <div class="lib-create">
          <div class="row" style="gap:8px">
            <div class="field" style="flex:0 0 84px"><label>Иконка</label>
              <input class="form-input" data-lmeta="icon" maxlength="8" value="${esc(workMeta.icon)}"></div>
            <div class="field" style="flex:1"><label>Название</label>
              <input class="form-input" data-lmeta="title" maxlength="120" value="${esc(workMeta.title)}"></div>
          </div>
          <div class="field"><label>Описание</label>
            <textarea class="form-input" data-lmeta="description" maxlength="400" rows="2">${esc(workMeta.description)}</textarea></div>
          <div class="row" style="gap:8px">
            <div class="field" style="flex:1"><label>Сложность</label>
              <select class="form-select" data-lmeta="difficulty">
                ${Object.keys(DIFF).map(k => `<option value="${k}"${k === workMeta.difficulty ? ' selected' : ''}>${DIFF[k]}</option>`).join('')}
              </select></div>
            <div class="field" style="flex:0 0 auto;justify-content:flex-end">
              <label style="display:flex;align-items:center;gap:8px;cursor:pointer">
                <input type="checkbox" data-lmeta="published" ${workMeta.published ? 'checked' : ''}> Опубликован
              </label></div>
          </div>
        </div>
      </section>`;

    const addRow = `
      <div class="lib-add-row">
        ${Object.keys(BLOCK).map(t => `<button class="btn btn-sm" type="button" data-add-block="${t}">${BLOCK[t].ico} ${BLOCK[t].label}</button>`).join('')}
      </div>`;

    const blocks = work.length
      ? `<div class="lib-blocks">${work.map((b, i) => blockEditor(b, i)).join('')}</div>`
      : `<div class="lib-empty">Блоков пока нет — добавь раздел или текст.</div>`;

    $('#lib-root').innerHTML = hero + `
      <div class="proj-layout">
        <div>
          <section class="card">
            <div class="card-head"><h2>🧱 Блоки урока</h2><span class="tag soft">${work.length}</span></div>
            ${blocks}
            ${addRow}
          </section>
        </div>
        <aside>
          ${meta}
          <section class="card">
            <div class="card-head"><h2>💾 Сохранение</h2></div>
            <button class="btn btn-coral btn-block" type="button" id="save-lesson-2">Сохранить урок</button>
            <p class="tiny muted" style="margin:10px 0 0">Теория и квизы сохраняются в курс. Код в блоках — пример, а не запускаемая задача.</p>
          </section>
        </aside>
      </div>`;
  }

  function blockEditor(b, i) {
    const t = b.type;
    const head = `<div class="lib-block-head">
      <span class="lib-block-idx">${i + 1}</span>
      <span class="lib-block-type">${BLOCK[t] ? BLOCK[t].ico + ' ' + BLOCK[t].label : esc(t)}</span>
      <span class="spacer"></span>
      <div class="lib-block-tools">
        <button class="btn btn-sm btn-ghost" type="button" data-move-block="${b.uid}" data-dir="-1" ${i === 0 ? 'disabled' : ''}>↑</button>
        <button class="btn btn-sm btn-ghost" type="button" data-move-block="${b.uid}" data-dir="1" ${i === work.length - 1 ? 'disabled' : ''}>↓</button>
        <button class="btn btn-sm btn-red" type="button" data-del-block="${b.uid}">🗑</button>
      </div>
    </div>`;
    return `<div class="lib-block">${head}<div class="lib-block-fields">${blockFields(b)}</div></div>`;
  }

  function field(label, html) {
    return `<div class="field"><label>${label}</label>${html}</div>`;
  }

  function input(b, key, opts = {}) {
    const val = b.data[key] == null ? '' : b.data[key];
    const tag = opts.multiline ? 'textarea' : 'input';
    const cls = 'form-input' + (opts.code ? ' lib-code' : '');
    const rows = opts.rows ? ` rows="${opts.rows}"` : '';
    const max = opts.maxlength ? ` maxlength="${opts.maxlength}"` : '';
    const ph = opts.placeholder ? ` placeholder="${esc(opts.placeholder)}"` : '';
    return `<${tag} class="${cls}" data-buid="${b.uid}" data-bfield="${key}" data-bkind="${opts.kind || 'text'}"${rows}${max}${ph}>${tag === 'textarea' ? esc(val) : ''}</${tag}>`;
  }

  function inputValue(b, key, opts = {}) {
    const val = b.data[key] == null ? '' : b.data[key];
    const cls = 'form-input' + (opts.code ? ' lib-code' : '');
    const max = opts.maxlength ? ` maxlength="${opts.maxlength}"` : '';
    const ph = opts.placeholder ? ` placeholder="${esc(opts.placeholder)}"` : '';
    return `<input class="${cls}" data-buid="${b.uid}" data-bfield="${key}" data-bkind="${opts.kind || 'text'}" value="${esc(val)}"${max}${ph}>`;
  }

  function listValue(b, key) {
    const val = Array.isArray(b.data[key]) ? b.data[key].join('\n') : '';
    return `<textarea class="form-input" rows="3" data-buid="${b.uid}" data-bfield="${key}" data-bkind="list" placeholder="Одна строка — один вариант">${esc(val)}</textarea>`;
  }

  function blockFields(b) {
    const d = b.data;
    if (b.type === 'heading') {
      return field('Надзаголовок', inputValue(b, 'chapter', { maxlength: 40, placeholder: 'ШАГ 1' }))
        + field('Заголовок', inputValue(b, 'title', { maxlength: 140 }))
        + field('Иконка', inputValue(b, 'icon', { maxlength: 8 }));
    }
    if (b.type === 'text') {
      return field('Текст (можно HTML: &lt;b&gt;, &lt;code&gt;, &lt;p&gt;)', input(b, 'content', { multiline: true, rows: 4, placeholder: 'Привет, это теория' }));
    }
    if (b.type === 'code') {
      return field('Заголовок', inputValue(b, 'title', { maxlength: 120 }))
        + field('Код', input(b, 'code', { multiline: true, rows: 5, code: true }))
        + field('Заметка', inputValue(b, 'note', { maxlength: 400 }));
    }
    if (b.type === 'quiz_choice') {
      return field('Вопрос (можно HTML)', input(b, 'question', { multiline: true, rows: 2 }))
        + field('Варианты — по одному в строке', listValue(b, 'options'))
        + field('Номер верного (с 0)', inputValue(b, 'correctIdx', { kind: 'number' }))
        + field('Похвала', inputValue(b, 'successMsg', { maxlength: 240 }))
        + field('Ошибка', inputValue(b, 'errorMsg', { maxlength: 240 }));
    }
    if (b.type === 'quiz_multi') {
      return field('Вопрос (можно HTML)', input(b, 'question', { multiline: true, rows: 2 }))
        + field('Варианты — по одному в строке', listValue(b, 'options'))
        + field('Верные номера через запятую (с 0)', inputValue(b, 'correctIdxsText', { placeholder: '0, 2' }))
        + field('Похвала', inputValue(b, 'successMsg', { maxlength: 240 }))
        + field('Ошибка', inputValue(b, 'errorMsg', { maxlength: 240 }));
    }
    if (b.type === 'quiz_input') {
      return field('Вопрос (можно HTML)', input(b, 'question', { multiline: true, rows: 2 }))
        + field('Правильный ответ', inputValue(b, 'answer', { maxlength: 200 }))
        + field('Дополнительные принимаемые ответы — по одному в строке', listValue(b, 'accept'))
        + field('Подсказка', inputValue(b, 'hint', { maxlength: 240 }))
        + field('Похвала', inputValue(b, 'successMsg', { maxlength: 240 }))
        + field('Ошибка', inputValue(b, 'errorMsg', { maxlength: 240 }));
    }
    return `<p class="tiny muted" style="margin:0">Этот тип пока нельзя редактировать здесь.</p>`;
  }

  function defaultData(type) {
    if (type === 'heading') return { chapter: 'ШАГ ' + (work.length + 1), title: 'Новый раздел', icon: '📌' };
    if (type === 'text') return { content: '<p>Новый текст урока.</p>' };
    if (type === 'code') return { title: 'Пример кода', code: 'print("Привет!")', note: '' };
    if (type === 'quiz_choice') return { question: 'Вопрос', options: ['Верный', 'Неверный'], correctIdx: 0, successMsg: 'Верно!', errorMsg: 'Попробуй ещё раз.' };
    if (type === 'quiz_multi') return { question: 'Выбери верные варианты', options: ['Верный', 'Неверный', 'Тоже верный'], correctIdxsText: '0, 2', successMsg: 'Верно!', errorMsg: 'Попробуй ещё раз.' };
    if (type === 'quiz_input') return { question: 'Введи ответ', answer: '', accept: [], hint: '', successMsg: 'Верно!', errorMsg: 'Попробуй ещё раз.' };
    return {};
  }

  /* -------------------------------------------------------------- события */
  function onClick(e) {
    if (e.target.closest('#back-to-course')) { e.preventDefault(); closeEditor(); return; }
    if (e.target.closest('#save-lesson') || e.target.closest('#save-lesson-2')) { saveLesson(); return; }
    if (e.target.closest('#delete-course')) { deleteCourse(); return; }

    const copy = e.target.closest('[data-copy-course]');
    if (copy) { e.preventDefault(); openCopy(copy.dataset.copyCourse, copy.dataset.copyTitle); return; }
    const dup = e.target.closest('[data-duplicate-course]');
    if (dup) { e.preventDefault(); openCopy(dup.dataset.duplicateCourse, course.course.title); return; }

    const edit = e.target.closest('[data-edit-lesson]');
    if (edit) { openEditor(Number(edit.dataset.editLesson)); return; }
    const del = e.target.closest('[data-del-lesson]');
    if (del) { deleteLesson(Number(del.dataset.delLesson), del.dataset.title); return; }

    const add = e.target.closest('[data-add-block]');
    if (add) { addBlock(add.dataset.addBlock); return; }
    const move = e.target.closest('[data-move-block]');
    if (move) { moveBlock(move.dataset.moveBlock, Number(move.dataset.dir)); return; }
    const rm = e.target.closest('[data-del-block]');
    if (rm) { removeBlock(rm.dataset.delBlock); return; }
  }

  async function onSubmit(e) {
    if (e.target.id === 'create-course-form') { e.preventDefault(); await createCourse(e.target); }
    if (e.target.id === 'course-settings-form') { e.preventDefault(); await saveCourse(e.target); }
    if (e.target.id === 'add-lesson-form') { e.preventDefault(); await addLesson(e.target); }
    if (e.target.id === 'copy-course-form') { e.preventDefault(); await doCopy(e.target); }
  }

  function onInput(e) {
    const el = e.target.closest('[data-buid]');
    if (el) {
      const b = work.find(x => x.uid === el.dataset.buid);
      if (!b) return;
      const key = el.dataset.bfield;
      const kind = el.dataset.bkind || 'text';
      if (kind === 'list') b.data[key] = el.value.split('\n').map(s => s.trim()).filter(Boolean);
      else if (kind === 'number') b.data[key] = Number(el.value) || 0;
      else b.data[key] = el.value;
      return;
    }
    const meta = e.target.closest('[data-lmeta]');
    if (meta) {
      const key = meta.dataset.lmeta;
      workMeta[key] = meta.type === 'checkbox' ? meta.checked : meta.value;
    }
  }

  function onChange(e) {
    const meta = e.target.closest('[data-lmeta]');
    if (meta) {
      const key = meta.dataset.lmeta;
      workMeta[key] = meta.type === 'checkbox' ? meta.checked : meta.value;
    }
  }

  function addBlock(type) {
    work.push({ uid: 'b' + (++uidSeq), type, data: defaultData(type) });
    renderEditor();
  }

  function moveBlock(uid, dir) {
    const i = work.findIndex(b => b.uid === uid);
    const j = i + dir;
    if (i < 0 || j < 0 || j >= work.length) return;
    [work[i], work[j]] = [work[j], work[i]];
    renderEditor();
  }

  function removeBlock(uid) {
    work = work.filter(b => b.uid !== uid);
    renderEditor();
  }

  function serializeBlocks() {
    return work.map(b => {
      const data = Object.assign({}, b.data);
      if (b.type === 'quiz_multi') {
        data.correctIdxs = String(data.correctIdxsText || '')
          .split(',').map(s => Number(s.trim())).filter(n => Number.isInteger(n) && n >= 0);
        delete data.correctIdxsText;
      }
      const out = { type: b.type, data };
      if (b.id) out.id = b.id;
      return out;
    });
  }

  /* -------------------------------------------------------------- действия */
  async function createCourse(form) {
    const title = $('#lib-title').value.trim();
    if (title.length < 3) { toast('Название — минимум 3 символа', 'error'); return; }
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      const d = await PQ.post('/api/library/courses', {
        title,
        icon: $('#lib-icon').value.trim(),
        description: $('#lib-desc').value.trim(),
        difficulty: $('#lib-diff').value,
        orgId: Number($('#lib-org').value),
        visibility: $('#lib-vis').value,
      });
      toast('Курс создан 📘', 'gold');
      location.href = '/library/?id=' + d.course.id;
    } catch (err) {
      toast(err.message, 'error');
      btn.disabled = false;
    }
  }

  async function saveCourse(form) {
    const title = $('#cs-title').value.trim();
    if (title.length < 3) { toast('Название — минимум 3 символа', 'error'); return; }
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      await PQ.patch('/api/library/courses/' + course.course.id, {
        title,
        icon: $('#cs-icon').value.trim(),
        description: $('#cs-desc').value.trim(),
        difficulty: $('#cs-diff').value,
        visibility: $('#cs-vis').value,
      });
      toast('Настройки курса сохранены', 'gold');
      await loadCourse(course.course.id);
    } catch (err) {
      toast(err.message, 'error');
      btn.disabled = false;
    }
  }

  async function addLesson(form) {
    const title = $('#al-title').value.trim();
    if (title.length < 2) { toast('Название урока — минимум 2 символа', 'error'); return; }
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      const d = await PQ.post(`/api/library/courses/${course.course.id}/lessons`, {
        title, icon: $('#al-icon').value.trim(),
      });
      toast('Урок добавлен 📖', 'gold');
      await loadCourse(course.course.id);
      openEditor(d.id);
    } catch (err) {
      toast(err.message, 'error');
      btn.disabled = false;
    }
  }

  async function saveLesson() {
    if (!workMeta.title.trim()) { toast('Укажи название урока', 'error'); return; }
    const btns = [$('#save-lesson'), $('#save-lesson-2')].filter(Boolean);
    btns.forEach(b => { b.disabled = true; });
    try {
      await PQ.patch('/api/library/lessons/' + editing, {
        title: workMeta.title.trim(),
        icon: workMeta.icon.trim(),
        description: workMeta.description.trim(),
        difficulty: workMeta.difficulty,
        published: !!workMeta.published,
        blocks: serializeBlocks(),
      });
      toast('Урок сохранён 💾', 'gold');
      const id = course.course.id;
      editing = null; work = []; workMeta = null;
      await loadCourse(id);
    } catch (err) {
      toast(err.message, 'error');
      btns.forEach(b => { b.disabled = false; });
    }
  }

  async function deleteLesson(id, title) {
    if (!await confirm('Удалить урок?', `«${esc(title)}» и прогресс учеников по нему будут удалены.`, 'УДАЛИТЬ')) return;
    try {
      await PQ.del('/api/library/lessons/' + id);
      toast('Урок удалён', 'info');
      await loadCourse(course.course.id);
    } catch (e) { toast(e.message, 'error'); }
  }

  async function deleteCourse() {
    const c = course.course;
    if (!await confirm('Удалить курс?', `«${esc(c.title)}» и все его уроки будут удалены. Это действие необратимо.`, 'УДАЛИТЬ')) return;
    try {
      await PQ.del('/api/library/courses/' + c.id);
      toast('Курс удалён', 'info');
      location.href = '/library/';
    } catch (e) { toast(e.message, 'error'); }
  }

  function openCopy(sourceId, sourceTitle) {
    const orgs = (data && data.orgs) || [];
    if (!orgs.length) { toast('Сначала создай организацию', 'error'); return; }
    const m = overlay(`
      <h2>📄 Скопировать курс</h2>
      <p>Создадим копию «${esc(sourceTitle)}» в твоей библиотеке. Оригинал останется без изменений.</p>
      <form id="copy-course-form" class="lib-create">
        <div class="field"><label for="copy-title">Название копии</label>
          <input class="form-input" id="copy-title" maxlength="100" value="${esc(sourceTitle)} · копия" required></div>
        <div class="field"><label for="copy-org">Пространство</label>
          <select class="form-select" id="copy-org">
            ${orgs.map(o => `<option value="${o.id}">${esc(o.name)}${o.isPersonal ? ' · личный' : ''}</option>`).join('')}
          </select></div>
        <div class="field"><label for="copy-vis">Видимость</label>
          <select class="form-select" id="copy-vis">
            <option value="private">Только я</option>
            <option value="org">Организация</option>
          </select></div>
        <input type="hidden" id="copy-source" value="${sourceId}">
        <div class="row" style="gap:8px">
          <button class="btn btn-ghost" type="button" data-copy-cancel>Отмена</button>
          <button class="btn btn-coral" type="submit">Скопировать</button>
        </div>
      </form>`);
    m.box.querySelector('[data-copy-cancel]').onclick = () => m.close();
    m._close = m.close;
  }

  async function doCopy(form) {
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      const d = await PQ.post('/api/library/courses/' + $('#copy-source').value + '/duplicate', {
        title: $('#copy-title').value.trim(),
        orgId: Number($('#copy-org').value),
        visibility: $('#copy-vis').value,
      });
      toast('Копия готова 📄', 'gold');
      const overlayEl = form.closest('.modal-overlay');
      if (overlayEl) overlayEl.remove();
      location.href = '/library/?id=' + d.course.id;
    } catch (err) {
      toast(err.message, 'error');
      btn.disabled = false;
    }
  }

  function errorCard(message) {
    return `<div class="card"><div class="empty-state"><div class="ico">💀</div>
      <div class="empty-title">Не удалось загрузить библиотеку</div>
      <p>${esc(message)}</p><button class="btn btn-coral" onclick="location.reload()">Попробовать снова</button>
    </div></div>`;
  }
})();
