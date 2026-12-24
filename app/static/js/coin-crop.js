/* Recorte circular de fotos de monedas.
   Uso: <input type="file" data-coin-crop>. Al elegir una foto detecta la moneda,
   muestra un círculo ajustable y reemplaza el archivo del input por el recorte
   (WebP con fondo transparente). El servidor comprime de todas formas.
   Necesita js/fotos.js. */
(function () {
  'use strict';

  const OUT_MAX = 1200;      // lado máximo del recorte final
  const VIEW_MAX = 720;      // resolución interna del lienzo de ajuste
  const Fotos = window.Fotos;
  const DET = 220;           // resolución para detectar la moneda

  /* Detección por bordes (transformada de Hough con dirección del gradiente):
     cada punto de borde vota por centros a distancia r en la dirección de su
     gradiente; gana el círculo con más votos en proporción a su perímetro.
     Si no aparece un círculo claro, se propone uno centrado. */
  function detect(img) {
    const W = img.width, H = img.height;
    const s = DET / Math.max(W, H);
    const w = Math.max(16, Math.round(W * s)), h = Math.max(16, Math.round(H * s));
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.filter = 'blur(1px)';
    ctx.drawImage(img, 0, 0, w, h);
    const px = ctx.getImageData(0, 0, w, h).data;
    const fallback = { cx: W / 2, cy: H / 2, r: Math.min(W, H) * 0.45 };
    const N = w * h;

    const g = new Float32Array(N);
    for (let i = 0; i < N; i++) g[i] = px[i * 4] * 0.299 + px[i * 4 + 1] * 0.587 + px[i * 4 + 2] * 0.114;
    const gx = new Float32Array(N), gy = new Float32Array(N), mag = new Float32Array(N);
    for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
      const i = y * w + x;
      const a = g[i - w - 1], b = g[i - w], cc = g[i - w + 1], d = g[i - 1], f = g[i + 1], k = g[i + w - 1], l = g[i + w], m = g[i + w + 1];
      const X = (cc + 2 * f + m) - (a + 2 * d + k), Y = (k + 2 * l + m) - (a + 2 * b + cc);
      gx[i] = X; gy[i] = Y; mag[i] = Math.hypot(X, Y);
    }
    const sorted = Float32Array.from(mag).sort();
    const thr = Math.max(30, sorted[Math.floor(N * 0.88)]);

    const rMin = Math.max(6, Math.round(Math.min(w, h) * 0.15));
    const rMax = Math.round(Math.max(w, h) * 0.55);
    const nR = rMax - rMin + 1;
    const acc = new Uint16Array(N * nR);
    for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
      const i = y * w + x;
      if (mag[i] < thr) continue;
      const ux = gx[i] / mag[i], uy = gy[i] / mag[i];
      for (let r = rMin; r <= rMax; r++) {
        for (const sg of [1, -1]) {
          const cx = Math.round(x + sg * r * ux), cy = Math.round(y + sg * r * uy);
          if (cx < 0 || cy < 0 || cx >= w || cy >= h) continue;
          acc[(r - rMin) * N + cy * w + cx]++;
        }
      }
    }
    // suma en una ventana 3x3 del centro y ±1 de radio (tolera monedas algo ovaladas)
    let best = 0, bc = -1, br = 0;
    const perR = [];   // mejor centro para cada radio
    for (let ri = 1; ri < nR - 1; ri++) {
      const r = ri + rMin;
      let rb = 0, rc = -1;
      for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
        const base = y * w + x;
        if (acc[ri * N + base] < 3) continue;
        let v = 0;
        for (let dr = -1; dr <= 1; dr++) { const o = (ri + dr) * N + base;
          v += acc[o - w - 1] + acc[o - w] + acc[o - w + 1] + acc[o - 1] + acc[o] + acc[o + 1] + acc[o + w - 1] + acc[o + w] + acc[o + w + 1]; }
        const score = v / (2 * Math.PI * r);
        if (score > rb) { rb = score; rc = base; }
      }
      perR.push({ r, score: rb, c: rc });
      if (rb > best) { best = rb; bc = rc; br = r; }
    }
    if (bc < 0 || best < 0.35) return fallback;
    let cx = bc % w, cy = (bc / w) | 0;
    // un círculo mayor, bien marcado y que contiene al ganador es el canto
    // (el ganador era un anillo interior o un medallón incrustado)
    for (const p of perR) {
      if (p.r <= br * 1.15 || p.c < 0 || p.score < best * 0.6) continue;
      const px2 = p.c % w, py2 = (p.c / w) | 0;
      if (Math.hypot(px2 - cx, py2 - cy) + br > p.r * 1.02) continue;
      cx = px2; cy = py2; br = p.r;   // perR va de menor a mayor: queda el más grande
    }
    return { cx: (cx + 0.5) / s, cy: (cy + 0.5) / s, r: (br + 1) / s };
  }

  function setup(input) {
    const box = document.createElement('div');
    box.className = 'coin-crop';
    box.hidden = true;
    box.innerHTML =
      '<canvas class="coin-crop-canvas"></canvas>' +
      '<div class="coin-crop-tools">' +
      '  <label class="coin-crop-size">Tamaño <input type="range" min="10" max="100" step="0.5"></label>' +
      '  <label class="coin-crop-off"><input type="checkbox"> Sin recorte</label>' +
      '</div>' +
      '<small class="coin-crop-help">Arrastrá el círculo para centrarlo sobre la moneda.' + (matchMedia('(pointer: coarse)').matches ? ' Con dos dedos cambiás el tamaño.' : '') + '</small>';
    input.insertAdjacentElement('afterend', box);
    const form = input.form;
    const canvas = box.querySelector('canvas');
    const slider = box.querySelector('input[type=range]');
    const off = box.querySelector('input[type=checkbox]');
    const ctx = canvas.getContext('2d');

    let original = null, img = null, vs = 1, circ = null, busy = 0;
    let vista = null;   // la foto ya achicada: arrastrar no redibuja los 12 MP cada vez

    function draw() {
      const w = canvas.width, h = canvas.height;
      ctx.clearRect(0, 0, w, h);
      ctx.drawImage(vista, 0, 0);
      if (off.checked) return;
      const cx = circ.cx * vs, cy = circ.cy * vs, r = circ.r * vs;
      ctx.save();
      ctx.fillStyle = 'rgba(0,0,0,.6)';
      ctx.beginPath(); ctx.rect(0, 0, w, h); ctx.arc(cx, cy, r, 0, Math.PI * 2, true); ctx.fill('evenodd');
      ctx.lineWidth = Math.max(2, w / 240); ctx.strokeStyle = '#e0b85a';
      ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
      ctx.restore();
    }

    function syncSlider() {
      slider.value = Math.round(circ.r / (Math.max(img.width, img.height) / 2) * 200) / 2;
    }

    const commit = () => Fotos.esperar(form, recortar());
    async function recortar() {
      const my = ++busy;
      if (off.checked) {
        const chica = await Fotos.achicar(original, OUT_MAX);
        if (my === busy) Fotos.poner(input, [chica]);
        return;
      }
      const side = Math.min(OUT_MAX, Math.round(circ.r * 2));
      const k = side / (circ.r * 2);
      const c = document.createElement('canvas'); c.width = c.height = side;
      const o = c.getContext('2d');
      o.imageSmoothingQuality = 'high';
      o.beginPath(); o.arc(side / 2, side / 2, side / 2, 0, Math.PI * 2); o.clip();
      o.drawImage(img, (side / 2) - circ.cx * k, (side / 2) - circ.cy * k, img.width * k, img.height * k);
      const blob = await Fotos.exportar(c, 0.9);
      if (my !== busy || !blob) return;
      Fotos.poner(input, [Fotos.archivo(blob, original.name, '-recorte')]);
    }

    // arrastre (un dedo) y pellizco (dos dedos: agranda o achica el círculo)
    let drag = null;
    const dedos = new Map();
    const abertura = () => { const [a, b] = [...dedos.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
    function pos(e) {
      const b = canvas.getBoundingClientRect();
      return { x: (e.clientX - b.left) / b.width * canvas.width / vs, y: (e.clientY - b.top) / b.height * canvas.height / vs };
    }
    // px de la foto que ocupan 18 px de pantalla: margen para agarrar el borde
    const borde = () => 18 / (canvas.getBoundingClientRect().width / img.width);
    // Tocar fuera del círculo desliza la página; adentro, mueve el círculo.
    canvas.addEventListener('touchstart', e => {
      if (!img || off.checked) return;
      const p = pos(e.touches[0]);
      if (e.touches.length > 1 || Math.hypot(p.x - circ.cx, p.y - circ.cy) < circ.r + borde()) e.preventDefault();
    }, { passive: false });
    canvas.addEventListener('pointerdown', e => {
      if (!img || off.checked) return;
      const p = pos(e);
      const d = Math.hypot(p.x - circ.cx, p.y - circ.cy);
      const edge = borde();
      if (e.pointerType === 'touch') {
        dedos.set(e.pointerId, { x: e.clientX, y: e.clientY });
        if (dedos.size === 2) { drag = { mode: 'pinch', ab: abertura() || 1, r: circ.r }; return; }
        if (d > circ.r + edge) return;
      }
      drag = Math.abs(d - circ.r) < edge ? { mode: 'size' } : { mode: 'move', dx: p.x - circ.cx, dy: p.y - circ.cy };
      if (drag.mode === 'move' && d > circ.r) { circ.cx = p.x; circ.cy = p.y; drag.dx = drag.dy = 0; draw(); }
      canvas.setPointerCapture(e.pointerId);
      e.preventDefault();
    });
    canvas.addEventListener('pointermove', e => {
      if (dedos.has(e.pointerId)) dedos.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (!drag) return;
      const p = pos(e);
      if (drag.mode === 'pinch') {
        if (dedos.size < 2) return;
        circ.r = Math.min(Math.max(img.width, img.height) / 2, Math.max(20, drag.r * abertura() / drag.ab)); syncSlider();
      }
      else if (drag.mode === 'move') { circ.cx = p.x - drag.dx; circ.cy = p.y - drag.dy; }
      else { circ.r = Math.max(20, Math.hypot(p.x - circ.cx, p.y - circ.cy)); syncSlider(); }
      draw();
    });
    const end = e => { dedos.delete(e.pointerId); if (drag) { drag = null; commit(); } };
    canvas.addEventListener('pointerup', end);
    canvas.addEventListener('pointercancel', end);

    slider.addEventListener('input', () => {
      circ.r = slider.value / 100 * Math.max(img.width, img.height) / 2; draw();
    });
    slider.addEventListener('change', commit);
    const setOff = v => { off.checked = v; box.classList.toggle('is-off', v); if (img) { draw(); commit(); } };
    off.addEventListener('change', () => setOff(off.checked));

    // los billetes no se recortan en círculo
    const esBillete = () => { const b = form && form.querySelector('.tipo-btn.active'); return !!b && b.dataset.tipo === 'billete'; };
    if (form) form.querySelectorAll('.tipo-btn').forEach(b => b.addEventListener('click', () => setTimeout(() => setOff(esBillete()), 0)));

    input.addEventListener('change', () => {
      const f = input.files && input.files[0];
      const my = ++busy;
      Fotos.avisar(input, '');
      box.hidden = true;
      if (img) { URL.revokeObjectURL(img.src); img = null; }
      if (!f) return;
      original = f;
      Fotos.esperar(form, Fotos.abrir(f).then((abierta) => {
        if (my !== busy) return;
        img = abierta;
        vs = Math.min(1, VIEW_MAX / Math.max(img.width, img.height));
        vista = Fotos.lienzo(img, img.width * vs, img.height * vs);
        canvas.width = vista.width; canvas.height = vista.height;
        const d = detect(vista);
        circ = { cx: d.cx / vs, cy: d.cy / vs, r: d.r / vs };
        syncSlider(); box.hidden = false; setOff(esBillete());
      }, () => {
        if (my !== busy) return;
        input.value = '';
        Fotos.avisar(input, Fotos.NO_ABRE);
      }));
    });
  }

  document.querySelectorAll('input[type=file][data-coin-crop]').forEach(setup);
})();
