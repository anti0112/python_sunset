/* Python Quest — песочница: запуск кода, примеры, сниппеты */
(function () {
  const { $, esc, toast, loading, errorBox } = window.UI;
  const PQ = window.PQ;
  const STORAGE_KEY = 'pq_playground_code';
  let running = false;

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    const user = await PQ.requireAuth();
    if (!user) return;
    window.UI.renderShell('playground');

    const ta = $('#code');
    const gutter = $('#gutter');

    const syncGutter = () => {
      const n = ta.value.split('\n').length;
      gutter.textContent = Array.from({ length: n }, (_, i) => i + 1).join('\n');
    };
    const saveLocal = () => localStorage.setItem(STORAGE_KEY, ta.value);

<<<<<<< HEAD
    ta.value = localStorage.getItem(STORAGE_KEY) || '# Добро пожаловать в песочницу Python Quest!\nprint("Привет, герой!")\nfor i in range(1, 4):\n    print("Уровень", i)\n';
=======
    ta.value = localStorage.getItem(STORAGE_KEY) || '# Песочница Python Quest\nprint("Привет, мир!")\nfor i in range(1, 4):\n    print("Строка", i)\n';
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    syncGutter();

    ta.addEventListener('input', () => { syncGutter(); saveLocal(); });
    ta.addEventListener('scroll', () => gutter.scrollTop = ta.scrollTop);
    ta.addEventListener('keydown', e => {
      if (e.key === 'Tab') {
        e.preventDefault();
        const s = ta.selectionStart, en = ta.selectionEnd;
        ta.value = ta.value.slice(0, s) + '    ' + ta.value.slice(en);
        ta.selectionStart = ta.selectionEnd = s + 4;
        syncGutter(); saveLocal();
      }
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); run(); }
    });

    $('#run-btn').onclick = run;
    $('#clear-btn').onclick = () => {
      ta.value = ''; syncGutter(); saveLocal();
      setConsole('> Поле очищено.', 'dim');
      $('#run-time').textContent = '';
      toast('РЕДАКТОР ОЧИЩЕН 🧹', 'info');
    };
    $('#save-btn').onclick = saveSnippet;

    loadExamples();
    loadSnippets();
  }

  function setConsole(html, cls = '') {
    const c = $('#console');
    c.innerHTML = cls ? `<span class="${cls}">${html}</span>` : html;
  }

  async function run() {
    if (running) return;
    running = true;
    const btn = $('#run-btn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> КОЛДУЕМ...';
<<<<<<< HEAD
    setConsole('> Компиляция заклинания...', 'dim');
=======
    setConsole('> Запуск кода...', 'dim');
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    $('#status').textContent = '';
    try {
      const code = $('#code').value;
      const res = await PQ.post('/api/run', { code, stdin: $('#stdin').value });
      const r = res.result;
      $('#run-time').textContent = r.durationMs ? `${r.durationMs} мс` : '';
      let out = '';
      if (r.stdout) out += `<span class="ok">${esc(r.stdout)}</span>`;
      if (r.error) out += (out ? '\n' : '') + `<span class="err">✗ ${esc(r.error)}</span>`;
      if (!out) out = '<span class="dim">(программа ничего не вывела)</span>';
      setConsole(out);
      if (res.rewards?.xp) {
        window.UI.rewardToast(res.rewards, '⚡ ');
      }
      $('#status').textContent = r.success ? '✓ OK' : '✗ ОШИБКА';
      $('#status').style.color = r.success ? 'var(--green)' : 'var(--red)';
      window.UI.sound.play(r.success ? 'ok' : 'bad');
    } catch (e) {
      setConsole(`<span class="err">✗ ${esc(e.message)}</span>`);
      $('#status').textContent = '✗ ОШИБКА';
      $('#status').style.color = 'var(--red)';
    } finally {
      running = false;
      btn.disabled = false;
      btn.textContent = '▶ ЗАПУСТИТЬ';
    }
  }

  async function loadExamples() {
    const box = $('#examples');
    try {
      const d = await PQ.get('/api/examples');
      box.innerHTML = d.examples.map((ex, i) =>
        `<button class="chip" data-example="${i}">${esc(ex.title)}</button>`).join('');
      box.querySelectorAll('[data-example]').forEach(btn => {
        btn.onclick = () => {
          const ex = d.examples[+btn.dataset.example];
          const ta = $('#code');
          ta.value = ex.code;
          ta.dispatchEvent(new Event('input'));
          window.scrollTo({ top: 0, behavior: 'smooth' });
          toast(`ПРИМЕР: ${esc(ex.title)}`, 'info');
        };
      });
    } catch (e) {
      errorBox(box, e, loadExamples);
    }
  }

  async function loadSnippets() {
    const box = $('#snippets');
    try {
      const d = await PQ.get('/api/snippets');
      if (!d.snippets.length) {
        box.innerHTML = '<p class="muted">Сниппетов пока нет. Напиши код и нажми «💾 СОХРАНИТЬ».</p>';
        return;
      }
      box.innerHTML = `<div class="table-wrap"><table class="table">
        <thead><tr><th>Название</th><th>Дата</th><th></th></tr></thead>
        <tbody>${d.snippets.map(s => `<tr>
          <td><b>${esc(s.title)}</b></td>
          <td class="muted" style="font-size:13px">${esc(s.created_at || '')}</td>
          <td style="white-space:nowrap">
            <button class="btn btn-small btn-blue" data-load="${s.id}">ОТКРЫТЬ</button>
            <button class="btn btn-small btn-red" data-del="${s.id}">УДАЛИТЬ</button>
          </td>
        </tr>`).join('')}</tbody></table></div>`;

      box.querySelectorAll('[data-load]').forEach(btn => {
        btn.onclick = () => {
          const s = d.snippets.find(x => String(x.id) === btn.dataset.load);
          if (!s) return;
          const ta = $('#code');
          ta.value = s.code;
          ta.dispatchEvent(new Event('input'));
          window.scrollTo({ top: 0, behavior: 'smooth' });
          toast('СНИППЕТ ОТКРЫТ 💾', 'info');
        };
      });
      box.querySelectorAll('[data-del]').forEach(btn => {
        btn.onclick = async () => {
          const ok = await window.UI.confirm('УДАЛИТЬ СНИППЕТ?', 'Действие необратимо.', 'УДАЛИТЬ');
          if (!ok) return;
          try {
            await PQ.del('/api/snippets/' + btn.dataset.del);
            toast('СНИППЕТ УДАЛЁН', 'info');
            loadSnippets();
          } catch (e) { toast(e.message, 'error'); }
        };
      });
    } catch (e) {
      errorBox(box, e, loadSnippets);
    }
  }

  async function saveSnippet() {
    const code = $('#code').value.trim();
    if (!code) { toast('Сначала напиши код', 'error'); return; }
    const m = window.UI.overlay(`
      <div class="modal-icon">💾</div>
      <h2>СОХРАНИТЬ СНИППЕТ</h2>
      <div class="form-group" style="text-align:left;margin-top:14px">
        <label class="form-label" for="snip-title">НАЗВАНИЕ</label>
        <input class="form-input" id="snip-title" maxlength="60" placeholder="Мой крутой код">
      </div>
      <div class="modal-actions">
        <button class="btn btn-ghost" data-cancel>ОТМЕНА</button>
        <button class="btn" data-save>💾 СОХРАНИТЬ</button>
      </div>`);
    const input = m.box.querySelector('#snip-title');
    input.focus();
    m.box.querySelector('[data-cancel]').onclick = () => m.close();
    m.box.querySelector('[data-save]').onclick = async () => {
      const title = input.value.trim() || 'Без названия';
      try {
        await PQ.post('/api/snippets', { title, code });
        m.close();
        toast('СНИППЕТ СОХРАНЁН 💾', 'gold');
        loadSnippets();
      } catch (e) { toast(e.message, 'error'); }
    };
    input.addEventListener('keydown', e => { if (e.key === 'Enter') m.box.querySelector('[data-save]').click(); });
  }
})();
