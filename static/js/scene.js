/* Python Quest — визуальные сцены: холст с фигурами и робот-лабиринт */
(function () {
  const W = 320, H = 200;
  const NS = 'http://www.w3.org/2000/svg';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, ch => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]
  ));

  function el(name, attrs, text) {
    const node = document.createElementNS(NS, name);
    Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, v));
    if (text != null) node.textContent = text;
    return node;
  }

  function shapeEl(s) {
    if (!s || !s.op) return null;
    if (s.op === 'rect') {
      return el('rect', { x: s.x, y: s.y, width: Math.max(0, s.w), height: Math.max(0, s.h),
        fill: s.color, rx: 2 });
    }
    if (s.op === 'circle') {
      return el('circle', { cx: s.x, cy: s.y, r: Math.max(0, s.r), fill: s.color });
    }
    if (s.op === 'line') {
      return el('line', { x1: s.x1, y1: s.y1, x2: s.x2, y2: s.y2, stroke: s.color,
        'stroke-width': s.width, 'stroke-linecap': 'round' });
    }
    if (s.op === 'text') {
      const node = el('text', { x: s.x, y: s.y, fill: s.color, 'font-size': s.size,
        'font-weight': '700', 'text-anchor': 'middle', 'dominant-baseline': 'middle' }, s.text);
      return node;
    }
    if (s.op === 'emoji') {
      return el('text', { x: s.x, y: s.y, 'font-size': s.size, 'text-anchor': 'middle',
        'dominant-baseline': 'central' }, s.symbol);
    }
    return null;
  }

  function shell(host, cls) {
    host.innerHTML = `
      <div class="scene ${cls}">
        <svg class="scene-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Визуальный результат кода"></svg>
        <div class="scene-caption"></div>
      </div>`;
    return { svg: host.querySelector('.scene-svg'), caption: host.querySelector('.scene-caption') };
  }

  /* ---------------- холст ---------------- */
  function canvas(host, data) {
    const { svg, caption } = shell(host, 'scene-canvas');
    svg.innerHTML = `
      <defs>
        <pattern id="pq-grid" width="16" height="16" patternUnits="userSpaceOnUse">
          <path d="M 16 0 L 0 0 0 16" fill="none" stroke="#efe6da" stroke-width="1"/>
        </pattern>
      </defs>
      <rect x="0" y="0" width="${W}" height="${H}" fill="#fffdf8"/>
      <rect x="0" y="0" width="${W}" height="${H}" fill="url(#pq-grid)"/>`;
    const layer = el('g', { class: 'scene-shapes' });
    svg.appendChild(layer);
    let timers = [];

    function clear() {
      timers.forEach(clearTimeout);
      timers = [];
      layer.innerHTML = '';
    }

    return {
      setCaption(text) { caption.textContent = text || ''; },
      clear,
      draw(shapes) {
        clear();
        const list = Array.isArray(shapes) ? shapes : [];
        list.forEach((shape, i) => {
          const node = shapeEl(shape);
          if (!node) return;
          node.style.opacity = '0';
          layer.appendChild(node);
          timers.push(setTimeout(() => {
            node.style.transition = 'opacity .2s ease-out, transform .2s ease-out';
            node.style.transformOrigin = `${shape.x == null ? shape.x1 : shape.x}px ${shape.y == null ? shape.y1 : shape.y}px`;
            node.style.opacity = '1';
          }, Math.min(i * 14, 420)));
        });
        return new Promise(resolve => {
          timers.push(setTimeout(resolve, Math.min(180 + list.length * 14, 620)));
        });
      },
      preview() { caption.textContent = 'Здесь появится твой рисунок'; },
    };
  }

  /* ---------------- лабиринт ---------------- */
  function maze(host, data) {
    const { svg, caption } = shell(host, 'scene-maze');
    const rows = (data.grid || []).map(r => String(r));
    const w = Math.max(1, ...rows.map(r => r.length));
    const h = Math.max(1, rows.length);
    const cell = Math.floor(Math.min((W - 16) / w, (H - 16) / h) * 10) / 10;
    const ox = (W - cell * w) / 2, oy = (H - cell * h) / 2;

    const bg = el('rect', { x: 0, y: 0, width: W, height: H, fill: '#fffdf8' });
    svg.appendChild(bg);
    const board = el('g');
    svg.appendChild(board);

    let start = { x: 0, y: 0 };
    const starEls = new Map();
    rows.forEach((row, y) => {
      for (let x = 0; x < w; x++) {
        const ch = row[x] || '#';
        const px = ox + x * cell, py = oy + y * cell;
        if (ch === '#') {
          board.appendChild(el('rect', { x: px + .5, y: py + .5, width: Math.max(0, cell - 1),
            height: Math.max(0, cell - 1), fill: '#3a3350', rx: Math.min(3, cell / 4) }));
        } else {
          board.appendChild(el('rect', { x: px + .5, y: py + .5, width: Math.max(0, cell - 1),
            height: Math.max(0, cell - 1), fill: '#f7ecd9', rx: Math.min(3, cell / 4) }));
        }
        if (ch === 'S') start = { x, y };
        if (ch === '*') {
          const star = el('text', { x: px + cell / 2, y: py + cell / 2, 'font-size': cell * .72,
            'text-anchor': 'middle', 'dominant-baseline': 'central', class: 'maze-star' }, '⭐');
          board.appendChild(star);
          starEls.set(`${x},${y}`, star);
        }
        if (ch === 'G') {
          board.appendChild(el('text', { x: px + cell / 2, y: py + cell / 2, 'font-size': cell * .78,
            'text-anchor': 'middle', 'dominant-baseline': 'central' }, '🚩'));
        }
      }
    });

    const robot = el('g', { class: 'maze-robot' });
    const ring = el('circle', { r: Math.max(6, cell * .38), fill: '#ef6a4c', stroke: '#ffffff', 'stroke-width': 2 });
    const arrow = el('g');
    const nose = el('polygon', { points: `${Math.max(7, cell * .34)},0 ${Math.max(2, cell * .12)},4 ${Math.max(2, cell * .12)},-4`,
      fill: '#ffffff' });
    arrow.appendChild(nose);
    robot.appendChild(ring);
    robot.appendChild(arrow);
    board.appendChild(robot);

    const cx = (x) => ox + (x + .5) * cell;
    const cy = (y) => oy + (y + .5) * cell;

    function setFrame(f) {
      if (!f) return;
      robot.style.transform = `translate(${cx(f.x)}px, ${cy(f.y)}px)`;
      arrow.setAttribute('transform', `rotate(${(f.d || 0) * 90})`);
      const got = new Set(f.stars || []);
      starEls.forEach((node, key) => node.classList.toggle('collected', got.has(key)));
      robot.classList.toggle('hit', !!f.hit);
    }

    setFrame({ x: start.x, y: start.y, d: 0, stars: [] });
    let timer = null;

    return {
      setCaption(text) { caption.textContent = text || ''; },
      preview() { caption.textContent = 'Запусти код — робот поедет по лабиринту'; },
      play(frames) {
        clearInterval(timer);
        const list = Array.isArray(frames) && frames.length ? frames : [{ x: start.x, y: start.y, d: 0, stars: [] }];
        return new Promise(resolve => {
          let i = 0;
          setFrame(list[0]);
          if (list.length === 1) { resolve(); return; }
          const delay = Math.max(45, Math.min(150, 2600 / list.length));
          timer = setInterval(() => {
            i++;
            setFrame(list[i]);
            if (i >= list.length - 1) {
              clearInterval(timer);
              timer = null;
              resolve();
            }
          }, delay);
        });
      },
      stop() { clearInterval(timer); timer = null; },
    };
  }

  window.Scene = { mountCanvas: canvas, mountMaze: maze };
})();
