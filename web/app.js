const SEGMENT_MAP = [
  0x4E4F0E8E8F8D4D0Dn,
  0x0C8C4C4C8B4B4B0Bn,
  0xC049C00A49890949n,
  0xC048088886874707n,
  0xC053921252139352n,
  0xC054511415559594n,
  0xC057965616179716n,
  0xC041804000018A81n,
  0xC043420203048382n,
  0xC045440506468584n,
];

const INDICATORS = {
  signal: [0, 17],
  bell: [0, 16],
  PM: [2, 17],
  '24H': [2, 16],
  LAP: [1, 10],
  colon: [1, 16],
};

const CHAR_BITS = {
  ' ': 0x00, '0': 0x3f, '1': 0x06, '2': 0x5b, '3': 0x4f, '4': 0x66,
  '5': 0x6d, '6': 0x7d, '7': 0x07, '8': 0x7f, '9': 0x6f,
  A: 0x77, B: 0x7f, C: 0x39, D: 0x3f, E: 0x79, F: 0x71, G: 0x3d,
  H: 0x76, I: 0x89, J: 0x0e, K: 0x75, L: 0x38, M: 0xb7, N: 0x37,
  O: 0x3f, P: 0x73, Q: 0x67, R: 0xf7, S: 0x6d, T: 0x81, U: 0x3e,
  V: 0x3e, W: 0xbe, X: 0x7e, Y: 0x6e, Z: 0x1b,
};

const POS_LAYOUT = [
  { x: 58, y: 44, w: 22, h: 34 },
  { x: 86, y: 44, w: 22, h: 34 },
  { x: 360, y: 44, w: 22, h: 34 },
  { x: 388, y: 44, w: 22, h: 34 },
  { x: 104, y: 92, w: 62, h: 94 },
  { x: 176, y: 92, w: 62, h: 94 },
  { x: 274, y: 92, w: 62, h: 94 },
  { x: 346, y: 92, w: 62, h: 94 },
  { x: 216, y: 194, w: 22, h: 32 },
  { x: 244, y: 194, w: 22, h: 32 },
];

const FACES = ['clock', 'date', 'alarm', 'message', 'test'];
const FACE_CAPTIONS = {
  clock: 'Clock fixture · 12:34:56, MO 25 · BU97930 glass map',
  date: 'Date fixture · wednesday 25 · same glass map',
  alarm: 'Alarm fixture · 06:30 with bell indicator',
  message: 'Message fixture · H E L L O on the 10 positions',
  test: 'All-segment test · every reachable glass segment on',
};

const glassSvg = document.getElementById('glass');
const lcdEl = document.getElementById('lcd');
const rawMatrix = document.getElementById('rawMatrix');
const stDisplay = document.getElementById('stDisplay');
const stDuty = document.getElementById('stDuty');
const stInv = document.getElementById('stInv');
const caption = document.getElementById('caption');
const faceSelect = document.getElementById('faceSelect');

const segmentEls = [];
const indicatorEls = {};
const rawCells = [];
let overlayMatrix = null;

function makeGlass() {
  return [new Array(24).fill(false), new Array(24).fill(false), new Array(24).fill(false)];
}

function positionSegments(pos) {
  const entry = SEGMENT_MAP[pos];
  const out = [];
  for (let i = 0; i < 8; i++) {
    const byte = Number((entry >> BigInt(8 * i)) & 0xffn);
    out.push([byte >> 6, byte & 0x3f]);
  }
  return out;
}

function setChar(glass, pos, ch) {
  const bits = CHAR_BITS[ch] ?? 0;
  positionSegments(pos).forEach(([com, seg], index) => {
    if ((bits & (1 << index)) && com < 3 && seg < 24) glass[com][seg] = true;
  });
}

function setIndicator(glass, name, on) {
  if (!(name in INDICATORS)) return;
  const [com, seg] = INDICATORS[name];
  glass[com][seg] = on;
}

function fixture(name) {
  const g = makeGlass();
  if (name === 'clock') {
    setChar(g, 0, 'M'); setChar(g, 1, 'O');
    setChar(g, 2, '2'); setChar(g, 3, '5');
    setChar(g, 4, '1'); setChar(g, 5, '2');
    setChar(g, 6, '3'); setChar(g, 7, '4');
    setChar(g, 8, '5'); setChar(g, 9, '6');
    setIndicator(g, '24H', true);
  } else if (name === 'date') {
    setChar(g, 0, 'W'); setChar(g, 1, 'E');
    setChar(g, 2, '2'); setChar(g, 3, '5');
    setChar(g, 4, '1'); setChar(g, 5, '2');
    setChar(g, 6, '3'); setChar(g, 7, '4');
    setChar(g, 8, '5'); setChar(g, 9, '6');
    setIndicator(g, '24H', true);
  } else if (name === 'alarm') {
    setChar(g, 0, 'A'); setChar(g, 1, 'L');
    setChar(g, 4, '0'); setChar(g, 5, '6');
    setChar(g, 6, '3'); setChar(g, 7, '0');
    setChar(g, 8, '0'); setChar(g, 9, '0');
    setIndicator(g, 'bell', true);
    setIndicator(g, 'PM', true);
  } else if (name === 'message') {
    ['H', 'E', 'L', 'L', 'O'].forEach((ch, i) => setChar(g, 4 + i, ch));
    setIndicator(g, 'signal', true);
  } else if (name === 'test') {
    for (let com = 0; com < 3; com++) g[com].fill(true);
    Object.keys(INDICATORS).forEach((k) => setIndicator(g, k, true));
  }
  return g;
}

function segmentPath(layout, index) {
  const { x, y, w, h } = layout;
  const th = Math.max(3.2, Math.min(w, h) * 0.115);
  const g = th * 0.4;
  const half = h / 2;
  const poly = (pts) => pts.map(([px, py]) => `${px.toFixed(2)},${py.toFixed(2)}`).join(' ');

  const H = (x0, y0, len) => poly([
    [x0 + g, y0], [x0 + len - g, y0], [x0 + len, y0 + th / 2],
    [x0 + len - g, y0 + th], [x0 + g, y0 + th], [x0, y0 + th / 2],
  ]);
  const V = (x0, y0, len) => poly([
    [x0, y0 + g], [x0 + th / 2, y0], [x0 + th, y0 + g],
    [x0 + th, y0 + len - g], [x0 + th / 2, y0 + len], [x0, y0 + len - g],
  ]);

  switch (index) {
    case 0: return H(x + th, y, w - 2 * th);
    case 1: return V(x + w - th, y + th, half - th * 1.2);
    case 2: return V(x + w - th, y + half + th * 0.15, half - th * 1.2);
    case 3: return H(x + th, y + h - th, w - 2 * th);
    case 4: return V(x, y + half + th * 0.15, half - th * 1.2);
    case 5: return V(x, y + th, half - th * 1.2);
    case 6: return H(x + th, y + half - th / 2, w - 2 * th);
    case 7: {
      // Extra segment X: shaped as a short foot at the lower right.
      const x0 = x + w - th;
      return poly([
        [x0, y + h - th * 0.15], [x0 + th * 0.5, y + h - th * 0.5],
        [x0 + th * 0.5, y + h + th * 0.25], [x0, y + h + th * 0.6],
      ]);
    }
    default: return '';
  }
}

function buildSvg() {
  const ns = 'http://www.w3.org/2000/svg';
  const add = (tag, attrs = {}, parent = glassSvg) => {
    const el = document.createElementNS(ns, tag);
    Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, v));
    parent.appendChild(el);
    return el;
  };

  add('rect', { x: 0, y: 0, width: 480, height: 250, fill: '#b6c5a8' });
  add('rect', { x: 12, y: 10, width: 456, height: 230, rx: 8, fill: 'none', stroke: 'rgba(35,46,34,.28)', 'stroke-width': 1.5 });

  const icons = add('g', { class: 'icons' });
  // Signal indicator.
  const sig = add('g', { class: 'indicator', fill: 'none', stroke: '#1c2419', 'stroke-width': 2.4, 'stroke-linecap': 'round' }, icons);
  add('circle', { cx: 50, cy: 31, r: 2.2, fill: '#1c2419', stroke: 'none' }, sig);
  add('path', { d: 'M46 27 Q42 31 46 35', opacity: 0.16 }, sig);
  add('path', { d: 'M42.5 24.5 Q36 31 42.5 37.5', opacity: 0.16 }, sig);
  add('path', { d: 'M54 27 Q58 31 54 35', opacity: 0.16 }, sig);
  add('path', { d: 'M57.5 24.5 Q64 31 57.5 37.5', opacity: 0.16 }, sig);
  indicatorEls.signal = sig;

  // Bell indicator.
  const bell = add('g', { class: 'indicator', fill: 'none', stroke: '#1c2419', 'stroke-width': 2.4, 'stroke-linejoin': 'round' }, icons);
  add('path', { d: 'M76 35 C76 25 82 22 86 22 C90 22 96 25 96 35 L98 37 L74 37 Z', opacity: 0.16 }, bell);
  add('circle', { cx: 86, cy: 40, r: 2.2, fill: '#1c2419', stroke: 'none', opacity: 0.16 }, bell);
  indicatorEls.bell = bell;

  // Text indicators.
  const mkText = (key, text, x, y) => {
    const el = add('text', { x, y, 'font-size': 14, 'font-family': 'ui-monospace, monospace', 'font-weight': 800, fill: '#1c2419', opacity: 0.16, 'letter-spacing': '0.5' }, icons);
    el.textContent = text;
    indicatorEls[key] = el;
  };
  mkText('LAP', 'LAP', 128, 35);
  mkText('PM', 'PM', 422, 35);
  mkText('24H', '24H', 408, 56);

  // Colon dots.
  const colon = add('g', { class: 'indicator', fill: '#1c2419' }, icons);
  add('circle', { cx: 256, cy: 125, r: 5.5, opacity: 0.16 }, colon);
  add('circle', { cx: 256, cy: 153, r: 5.5, opacity: 0.16 }, colon);
  indicatorEls.colon = colon;

  POS_LAYOUT.forEach((layout, pos) => {
    segmentEls[pos] = [];
    const group = add('g', { class: 'digit', 'data-position': pos });
    for (let i = 0; i < 8; i++) {
      const el = add('polygon', {
        points: segmentPath(layout, i),
        fill: '#1c2419',
        opacity: 0.13,
      }, group);
      segmentEls[pos].push(el);
    }
  });

  // Overlay raw matrix inside LCD.
  overlayMatrix = document.createElement('div');
  overlayMatrix.className = 'raw-matrix overlay';
  lcdEl.appendChild(overlayMatrix);

  // Panel raw matrix.
  rawMatrix.innerHTML = '';
  for (let i = 0; i < 72; i++) {
    const cell = document.createElement('div');
    cell.className = 'raw-cell';
    rawMatrix.appendChild(cell);
    rawCells.push(cell);
  }
  for (let i = 0; i < 72; i++) {
    const cell = document.createElement('div');
    cell.className = 'raw-cell';
    overlayMatrix.appendChild(cell);
    rawCells.push({ overlay: cell });
  }
}

function setIndicatorOpacity(el, on) {
  if (!el) return;
  if (el.tagName === 'g') {
    el.querySelectorAll('path, circle').forEach((node) => node.setAttribute('opacity', on ? 1 : 0.16));
  } else if (el.dataset?.key) {
    el.setAttribute('opacity', on ? 1 : 0.16);
  } else {
    el.setAttribute('opacity', on ? 1 : 0.16);
  }
}

function render(glass) {
  for (let pos = 0; pos < 10; pos++) {
    const segs = positionSegments(pos);
    segs.forEach(([com, seg], index) => {
      const on = com < 3 && seg < 24 && glass[com]?.[seg];
      const el = segmentEls[pos][index];
      el.setAttribute('opacity', on ? 1 : 0.13);
    });
  }
  for (const [name, [com, seg]] of Object.entries(INDICATORS)) {
    const el = indicatorEls[name];
    const on = !!glass[com]?.[seg];
    if (name === 'colon') {
      el.querySelectorAll('circle').forEach((node) => node.setAttribute('opacity', on ? 1 : 0.16));
    } else if (name === 'signal' || name === 'bell') {
      setIndicatorOpacity(el, on);
    } else {
      el.setAttribute('opacity', on ? 1 : 0.16);
    }
  }
  const flat = [];
  for (let row = 0; row < 3; row++) for (let seg = 0; seg < 24; seg++) flat.push(!!glass[row][seg]);
  const panelCells = rawCells.filter((c) => c instanceof HTMLElement);
  const overlayCells = rawCells.filter((c) => c && !(c instanceof HTMLElement));
  panelCells.forEach((el, i) => el.classList.toggle('on', flat[i]));
  overlayCells.forEach((c, i) => c.overlay.classList.toggle('on', flat[i]));
}

function updateStatePanel() {
  const enabled = document.getElementById('lightEnabled').checked;
  stDisplay.textContent = 'on';
  stDisplay.style.color = '#b6e8c3';
  stDuty.textContent = '1/3';
  stInv.textContent = 'frame';
}

function applyBacklight() {
  const on = document.getElementById('lightEnabled').checked;
  const intensity = Number(document.getElementById('lightIntensity').value) / 100;
  const colour = document.getElementById('lightColour').value;
  const bl = document.getElementById('backlight');
  bl.style.setProperty('--bl', colour);
  bl.style.setProperty('--bl-opacity', String(Math.min(0.95, intensity * 0.85)));
  bl.classList.toggle('on', on && intensity > 0.01);
}

const state = {
  face: 'clock',
  alarm: false,
  light: false,
};

function showFace(name) {
  state.face = name;
  const glass = fixture(name);
  if (name === 'test' || name === 'alarm' || name === 'clock') {
    if (state.alarm && name !== 'test') {
      setIndicator(glass, 'bell', true);
    }
  }
  render(glass);
  caption.textContent = FACE_CAPTIONS[name] || name;
  document.querySelectorAll('#faceSelect button').forEach((b) => b.classList.toggle('active', b.dataset.face === name));
}

function handleKey(key) {
  if (key === 'L') {
    state.light = !state.light;
    document.getElementById('lightEnabled').checked = state.light;
    applyBacklight();
    caption.textContent = state.light ? 'LIGHT pressed · backlight on' : 'LIGHT pressed · backlight off';
  } else if (key === 'M') {
    const idx = FACES.indexOf(state.face);
    showFace(FACES[(idx + 1) % FACES.length]);
  } else if (key === 'A') {
    state.alarm = !state.alarm;
    showFace(state.face);
    caption.textContent = state.alarm ? 'ALARM pressed · bell/indicator on' : 'ALARM pressed · bell/indicator off';
  }
}

function bindInputs() {
  document.querySelectorAll('[data-key]').forEach((btn) => {
    const key = btn.dataset.key;
    const press = (ev) => {
      ev.preventDefault();
      btn.classList.add('pressed');
      handleKey(key);
    };
    const release = (ev) => {
      ev.preventDefault();
      btn.classList.remove('pressed');
    };
    btn.addEventListener('pointerdown', press);
    btn.addEventListener('pointerup', release);
    btn.addEventListener('pointerleave', release);
    btn.addEventListener('pointercancel', release);
  });

  document.querySelectorAll('#faceSelect button').forEach((btn) => {
    btn.addEventListener('click', () => showFace(btn.dataset.face));
  });

  document.getElementById('lightEnabled').addEventListener('change', () => {
    state.light = document.getElementById('lightEnabled').checked;
    applyBacklight();
  });
  document.getElementById('lightIntensity').addEventListener('input', applyBacklight);
  document.getElementById('lightColour').addEventListener('input', applyBacklight);

  const raw = document.getElementById('showRaw');
  raw.addEventListener('change', () => {
    overlayMatrix.classList.toggle('overlay', raw.checked);
    overlayMatrix.style.display = raw.checked ? 'grid' : 'none';
  });

  window.addEventListener('keydown', (ev) => {
    if (ev.repeat) return;
    const key = ev.key.toUpperCase();
    if (key === 'L' || key === 'M' || key === 'A') {
      const btn = document.querySelector(`.watch-btn[data-key="${key}"]`);
      if (btn) btn.classList.add('pressed');
      handleKey(key);
      setTimeout(() => btn?.classList.remove('pressed'), 140);
    }
  });

  // Optional host/bridge hook for later Renode integration.
  window.addEventListener('message', (ev) => {
    const msg = ev.data;
    if (msg && msg.type === 'cobalt-emu-state' && Array.isArray(msg.glass)) {
      render(msg.glass);
      if (msg.raw) stDisplay.textContent = 'on (live bridge)';
      if (msg.backlight) {
        document.getElementById('lightEnabled').checked = !!msg.backlight.enabled;
        document.getElementById('lightIntensity').value = Math.round((msg.backlight.intensity ?? 0) * 100);
        if (msg.backlight.colour) document.getElementById('lightColour').value = msg.backlight.colour;
        applyBacklight();
      }
    }
  });
}

buildSvg();
bindInputs();
showFace('clock');
updateStatePanel();
applyBacklight();
