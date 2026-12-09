/* Python Quest — клиент виджетов: cookie-сессия Django и CSRF. */
(function () {
  const listeners = [];

  function csrf() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    if (meta && meta.content) return meta.content;
    const m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : '';
  }

  const PQ = {
    user: null,

    async request(method, path, body) {
      const headers = { 'Content-Type': 'application/json' };
      if (method !== 'GET' && method !== 'HEAD') headers['X-CSRFToken'] = csrf();
      let res;
      try {
        res = await fetch(path, {
          method,
          headers,
          credentials: 'same-origin',
          body: body !== undefined ? JSON.stringify(body) : undefined,
        });
      } catch (e) {
        throw new Error('Сервер недоступен. Проверь соединение.');
      }
      let data = null;
      try { data = await res.json(); } catch (e) { data = null; }
      if (!res.ok) {
        const msg = (data && (data.error || data.detail)) || `Ошибка ${res.status}`;
        if (res.status === 401) PQ.user = null;
        const err = new Error(msg);
        err.status = res.status;
        throw err;
      }
      if (data && data.user) PQ.setUser(data.user);
      return data;
    },
    get(p) { return PQ.request('GET', p); },
    post(p, b) { return PQ.request('POST', p, b || {}); },
    patch(p, b) { return PQ.request('PATCH', p, b || {}); },
    del(p) { return PQ.request('DELETE', p); },

    setUser(u) {
      PQ.user = u;
      listeners.forEach(fn => { try { fn(u); } catch (e) { console.error(e); } });
      document.dispatchEvent(new CustomEvent('pq:user', { detail: u }));
    },
    onUser(fn) { listeners.push(fn); if (PQ.user) fn(PQ.user); },

    async loadUser() {
      try {
        const d = await PQ.get('/api/me');
        PQ.setUser(d.user);
        return d.user;
      } catch (e) {
        return null;
      }
    },
    async requireAuth() {
      const u = await PQ.loadUser();
      if (!u) {
        const back = encodeURIComponent(location.pathname + location.search);
        location.href = '/login/?next=' + back;
        return null;
      }
      return u;
    },
    async requireAdmin() {
      const u = await PQ.requireAuth();
      if (!u) return null;
      if (!u.isAdmin) {
        alert('Эта страница только для администраторов.');
        location.href = '/dashboard/';
        return null;
      }
      return u;
    },
    async logout() {
      try { await PQ.post('/api/auth/logout'); } catch (e) { /* игнорируем */ }
      location.href = '/';
    },
    params() { return new URLSearchParams(location.search); },
    csrf,
  };

  window.PQ = PQ;
})();
