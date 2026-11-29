/* Python Quest — админка: CRUD курсов */
(function () {
  const { $, esc, fmt, toast, loading, errorBox, overlay, diffTag } = window.UI;
  const PQ = window.PQ;
  const DIFFS = ['EASY', 'MEDIUM', 'HARD'];

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    const user = await AdminUI.boot('courses.html');
    if (!user) return;
    load();
    $('#add-course').onclick = () => openForm(null);
    $('#courses-content').addEventListener('click', e => {
      const edit = e.target.closest('[data-edit]');
      const del = e.target.closest('[data-del]');
      const lessons = e.target.closest('[data-lessons]');
      if (edit) openForm(Number(edit.dataset.edit));
      if (del) removeCourse(Number(del.dataset.del));
      if (lessons) location.href = 'lessons.html?course=' + lessons.dataset.lessons;
    });
  }

  let courses = [];

  async function load() {
    const box = $('#courses-content');
    loading(box, 'Загрузка курсов...');
    try {
      const d = await PQ.get('/api/admin/courses');
      courses = d.courses;
      render();
    } catch (e) { errorBox(box, e, load); }
  }

  function render() {
    const box = $('#courses-content');
    if (!courses.length) {
      box.innerHTML = '<div class="card"><div class="empty-state"><span class="ico">📚</span><div class="pixel mb">КУРСОВ НЕТ</div><p>Создай первый курс кнопкой «＋ НОВЫЙ КУРС».</p></div></div>';
      return;
    }
    box.innerHTML = `<div class="table-wrap"><table class="table">
      <thead><tr><th>ID</th><th>Курс</th><th>Сложность</th><th>Ур.</th><th>Уроки</th><th>Прогресс</th><th>Статус</th><th></th></tr></thead>
      <tbody>${courses.map(c => `<tr>
        <td>${c.id}</td>
        <td><div style="font-size:26px">${c.icon}</div><b>${esc(c.title)}</b><div class="muted" style="font-size:13px">${esc(c.description || '')}</div></td>
        <td>${diffTag(c.difficulty)}</td>
        <td>${c.requiredLevel}+</td>
        <td><b>${c.lessonsCount}</b></td>
        <td><div class="dungeon-progress" style="min-width:80px"><div style="width:${c.pct}%"></div></div><span class="muted" style="font-size:12px">${c.completedCount}/${c.lessonsCount}</span></td>
        <td>${c.published ? '✅ ОПУБЛИКОВАН' : '🚫 СКРЫТ'}</td>
        <td style="white-space:nowrap">
          <button class="btn btn-small btn-blue" data-lessons="${c.id}">📖 УРОКИ</button>
          <button class="btn btn-small btn-yellow" data-edit="${c.id}">✎</button>
          <button class="btn btn-small btn-red" data-del="${c.id}">🗑</button>
        </td>
      </tr>`).join('')}</tbody>
    </table></div>`;
  }

  function openForm(course) {
    const c = course || { title: '', icon: '📚', description: '', difficulty: 'EASY', requiredLevel: 1, published: true, orderIdx: courses.length + 1 };
    const m = overlay(`
      <div class="modal-icon">${course ? '✏️' : '📚'}</div>
      <h2>${course ? 'РЕДАКТИРОВАТЬ КУРС' : 'НОВЫЙ КУРС'}</h2>
      <div class="form-row" style="text-align:left">
        <div class="form-group"><label class="form-label">НАЗВАНИЕ</label><input class="form-input" id="c-title" value="${esc(c.title)}"></div>
        <div class="form-group"><label class="form-label">ИКОНКА</label><input class="form-input" id="c-icon" maxlength="4" value="${esc(c.icon)}"></div>
      </div>
      <div class="form-group" style="text-align:left"><label class="form-label">ОПИСАНИЕ</label><textarea class="form-textarea" id="c-desc" rows="3">${esc(c.description || '')}</textarea></div>
      <div class="form-row" style="text-align:left">
        <div class="form-group"><label class="form-label">СЛОЖНОСТЬ</label><select class="form-select" id="c-diff">${DIFFS.map(d => `<option ${d === c.difficulty ? 'selected' : ''}>${d}</option>`).join('')}</select></div>
        <div class="form-group"><label class="form-label">МИН. УРОВЕНЬ</label><input class="form-input" id="c-level" type="number" min="1" max="99" value="${c.requiredLevel}"></div>
      </div>
      <div class="form-group" style="text-align:left"><label class="form-check"><input type="checkbox" id="c-pub" ${c.published ? 'checked' : ''}> Опубликован</label></div>
      <div class="modal-actions">
        <button class="btn btn-ghost" data-cancel>ОТМЕНА</button>
        <button class="btn" data-save>💾 СОХРАНИТЬ</button>
      </div>`, 'modal-wide');
    m.box.querySelector('[data-cancel]').onclick = () => m.close();
    m.box.querySelector('[data-save]').onclick = async () => {
      const body = {
        title: m.box.querySelector('#c-title').value.trim(),
        icon: m.box.querySelector('#c-icon').value.trim() || '📚',
        description: m.box.querySelector('#c-desc').value.trim(),
        difficulty: m.box.querySelector('#c-diff').value,
        requiredLevel: Number(m.box.querySelector('#c-level').value) || 1,
        published: m.box.querySelector('#c-pub').checked ? 1 : 0,
      };
      if (!body.title) { toast('Название обязательно', 'error'); return; }
      try {
        if (course) await PQ.patch('/api/admin/courses/' + course.id, body);
        else await PQ.post('/api/admin/courses', body);
        m.close();
        toast('КУРС СОХРАНЁН 💾', 'gold');
        load();
      } catch (e) { toast(e.message, 'error'); }
    };
  }

  async function removeCourse(id) {
    const c = courses.find(x => x.id === id);
    const ok = await window.UI.confirm('УДАЛИТЬ КУРС?', `Курс «${esc(c?.title || id)}» и все его уроки будут удалены вместе с прогрессом.`, 'УДАЛИТЬ');
    if (!ok) return;
    try {
      const res = await PQ.del('/api/admin/courses/' + id);
      toast(`УДАЛЕНО: курс и ${res.deletedLessons} уроков`, 'info');
      load();
    } catch (e) { toast(e.message, 'error'); }
  }
})();
