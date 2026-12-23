// Museo: aparición al hacer scroll, vitrina con moneda que gira y filtro del glosario.
(function () {
  const mu = document.getElementById('mu');
  if (!mu) return;

  // Reveal
  const els = mu.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    els.forEach((el) => io.observe(el));
  } else {
    mu.classList.add('no-js');
  }

  // Listas de piezas raras: se muestran las primeras y se expanden con un botón
  mu.querySelectorAll('.er-toggle button').forEach((b) => {
    const list = document.getElementById(b.getAttribute('aria-controls'));
    b.addEventListener('click', () => {
      const abrir = list.classList.toggle('cerrada') === false;
      b.setAttribute('aria-expanded', abrir);
      b.textContent = abrir ? b.dataset.menos : b.dataset.mas;
      if (!abrir) list.previousElementSibling.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });

  // Moneda de una serie con las dos caras: se levanta y se da vuelta en 3D,
  // sola cada tanto o al hacer click (mismo giro que la prensa del inicio).
  const motion = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  // Prepara una moneda .sflip: canto en capas y una función que la da vuelta.
  const flipper = (el, onDone, N = 16) => {   // N: capas del canto
    for (let i = 0; i < N; i++) {
      const e = document.createElement('span'); e.className = 'edge';
      e.style.transform = `translateZ(calc(var(--thick) * ${(i / (N - 1) * .94 - .47).toFixed(3)}))`;
      el.prepend(e);
    }
    let ang = 0, busy = false;
    const turn = (dur = 2400) => {
      if (busy) return; busy = true;
      const from = ang; ang += 180;
      const y = (d) => `rotateY(${from + d}deg)`;
      const done = () => { ang %= 360; el.style.transform = `rotateY(${ang}deg)`; busy = false; onDone && onDone(); };
      if (!motion) { done(); return; }
      el.animate([
        { transform: `translate3d(0,0,0) rotateX(0deg) ${y(0)} rotateZ(0deg)` },
        { transform: `translate3d(0,-7%,60px) rotateX(14deg) ${y(70)} rotateZ(-4deg)`, offset: .3 },
        { transform: `translate3d(0,-8%,70px) rotateX(8deg) ${y(130)} rotateZ(3deg)`, offset: .52 },
        { transform: `translate3d(0,1.5%,0) rotateX(-6deg) ${y(188)} rotateZ(0deg)`, offset: .8 },
        { transform: `translate3d(0,-.6%,0) rotateX(2deg) ${y(177)} rotateZ(0deg)`, offset: .91 },
        { transform: `translate3d(0,0,0) rotateX(0deg) ${y(180)} rotateZ(0deg)` }
      ], { duration: dur, easing: 'cubic-bezier(0.45, 0, 0.2, 1)' }).finished.then(done, () => {});
    };
    turn.back = () => ang % 360 === 180;
    turn.busy = () => busy;
    turn.reset = () => { el.getAnimations().forEach((a) => a.cancel()); busy = false; ang = 0; el.style.transform = ''; return true; };
    return turn;
  };
  window.coinFlipper = flipper;   // la ficha de las series de la colección usa el mismo giro

  // Vitrina principal: moneda con grosor que se levanta y da vuelta (como la prensa del inicio); los puntos cambian de pieza.
  const vcoin = document.getElementById('vcoin');
  if (vcoin) {
    const faces = vcoin.querySelectorAll('.face');
    const placas = mu.querySelectorAll('.placa-i');
    const n = placas.length, num = document.getElementById('vNum');
    let cur = 0, timer = null;
    const show = (i) => {
      cur = i;
      faces.forEach((f) => f.classList.toggle('on', +f.dataset.i === i));
      placas.forEach((p) => p.classList.toggle('on', +p.dataset.i === i));
      num.textContent = String(i + 1).padStart(2, '0');
    };
    // Ciclo: anverso → reverso → vuelve al anverso → siguiente pieza.
    // solo el giro automático pasa a la pieza siguiente; si la tocó el usuario, la moneda queda en la cara que eligió
    const FAST = 1300;   // al tocarla gira más rápido que el giro automático
    let autoTurn = false, pending = false;
    const turn = flipper(document.getElementById('vflip'), () => {
      if (pending) { pending = false; autoTurn = false; turn(FAST); return; }
      if (autoTurn && !turn.back()) show((cur + 1) % n);
      autoTurn = false;
      schedule();
    });
    const schedule = () => { clearTimeout(timer); if (motion && n) timer = setTimeout(() => { if (document.visibilityState === 'visible') { autoTurn = true; turn(); } else schedule(); }, 3200); };
    vcoin.addEventListener('click', () => {
      clearTimeout(timer);
      if (turn.busy()) { if (!autoTurn) pending = true; autoTurn = false; return; }   // ya está girando: se queda en la cara nueva
      autoTurn = false; turn(FAST);
    });
    // tocar la placa abre la historia completa de la pieza
    const dlg = document.getElementById('pzDlg');
    if (dlg) {
      placas.forEach((pl) => pl.addEventListener('click', () => {
        clearTimeout(timer);
        dlg.querySelectorAll('.pz-dlg-i').forEach((a) => { a.hidden = +a.dataset.i !== cur; });
        dlg.showModal(); dlg.scrollTop = 0;
      }));
      dlg.addEventListener('close', schedule);
      dlg.addEventListener('click', (e) => { const r = dlg.getBoundingClientRect(); if (e.target === dlg && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)) dlg.close(); });   // tocar fuera cierra
    }
    const go = (d) => { pending = false; autoTurn = false; if (turn.reset()) { show((cur + d + n) % n); schedule(); } };
    document.getElementById('vPrev').addEventListener('click', () => go(-1));
    document.getElementById('vNext').addEventListener('click', () => go(1));
    schedule();
  }

  // Moneda de una serie con las dos caras: se da vuelta sola cada tanto o al hacer click.
  const sflip = document.getElementById('sflip');
  if (sflip) {
    const turn = flipper(sflip);
    let t = 0;
    const auto = () => { clearTimeout(t); if (motion) t = setTimeout(() => { if (document.visibilityState === 'visible') turn(3000); auto(); }, 3000); };
    sflip.parentElement.addEventListener('click', () => { turn(2400); auto(); });
    auto();
  }

  // Monedas de variantes con foto propia: mismo giro, sola cada tanto mientras se ven.
  document.querySelectorAll('.vsflip').forEach((el, k) => {
    const turn = flipper(el);
    let t = 0, vis = false;
    const auto = () => { clearTimeout(t); if (motion) t = setTimeout(() => { if (vis && document.visibilityState === 'visible') turn(3000); auto(); }, 3000 + k * 700); };
    el.parentElement.addEventListener('click', () => { turn(2400); auto(); });
    if ('IntersectionObserver' in window) new IntersectionObserver((es) => { vis = es[0].isIntersecting; }).observe(el); else vis = true;
    auto();
  });

  // Carrusel de piezas destacadas: miniaturas, flechas, teclado y deslizar.
  const car = document.getElementById('pzCar');
  if (car) {
    const track = car.querySelector('#pzTrack');
    const slides = [...track.querySelectorAll('.pz-slide')];
    const tabs = [...car.querySelectorAll('.pz-tab')];
    const bar = car.querySelector('#pzBar');
    slides.forEach((sl) => {
      const turn = flipper(sl.querySelector('.sflip'));
      sl.querySelector('.pz-coin').addEventListener('click', () => turn());
    });
    let cur = -1;
    const mark = (i) => {
      if (i === cur) return; cur = i;
      slides.forEach((sl, k) => { sl.classList.toggle('on', k === i); sl.toggleAttribute('inert', k !== i); });
      slides[i].querySelector('.pz-copy').scrollTop = 0;
      tabs.forEach((tb, k) => { tb.classList.toggle('on', k === i); tb.setAttribute('aria-selected', k === i); });
      const row = tabs[i].parentElement;
      row.scrollTo({ left: tabs[i].offsetLeft - row.offsetLeft - (row.clientWidth - tabs[i].offsetWidth) / 2, behavior: motion ? 'smooth' : 'auto' });
      car.querySelector('#pzNum').textContent = String(i + 1).padStart(2, '0');
      bar.style.width = `${((i + 1) / slides.length) * 100}%`;
    };
    let auto = 0;  // mientras el carrusel se desliza por código, el scroll no cambia la pieza
    const go = (i) => {
      i = (i + slides.length) % slides.length;
      clearTimeout(auto); auto = setTimeout(() => { auto = 0; }, 900);
      track.scrollTo({ left: slides[i].offsetLeft - slides[0].offsetLeft, behavior: motion ? 'smooth' : 'auto' });
      mark(i);
    };
    let raf = 0;
    track.addEventListener('scroll', () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => { if (!auto) mark(Math.round(track.scrollLeft / track.clientWidth)); });
    }, { passive: true });
    window.addEventListener('resize', () => { track.scrollLeft = slides[cur].offsetLeft - slides[0].offsetLeft; });
    tabs.forEach((tb, k) => tb.addEventListener('click', () => { go(k); }));
    car.querySelector('#pzPrev').addEventListener('click', () => go(cur - 1));
    car.querySelector('#pzNext').addEventListener('click', () => go(cur + 1));
    car.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight') { e.preventDefault(); go(cur + 1); }
      else if (e.key === 'ArrowLeft') { e.preventDefault(); go(cur - 1); }
    });
    // arrastrar con el mouse
    let dx = null, sx = 0;
    track.addEventListener('pointerdown', (e) => { if (e.pointerType === 'mouse' && !e.target.closest('button, .pz-copy')) { dx = e.clientX; sx = track.scrollLeft; track.style.scrollSnapType = 'none'; } });
    window.addEventListener('pointermove', (e) => { if (dx !== null) track.scrollLeft = sx - (e.clientX - dx); });
    window.addEventListener('pointerup', (e) => {
      if (dx === null) return;
      const d = e.clientX - dx; dx = null; track.style.scrollSnapType = '';
      go(Math.abs(d) > 60 ? cur + (d < 0 ? 1 : -1) : cur);
    });
    mark(0);
  }

  // Glosario: filtra y resalta lo buscado.
  const q = document.getElementById('glosQ');
  if (q) {
    const terms = [...mu.querySelectorAll('#glos .term')].map((el) => ({
      el, dt: el.querySelector('dt'), dd: el.querySelector('dd'),
      t: el.querySelector('dt').textContent, d: el.querySelector('dd').textContent,
    }));
    const empty = document.getElementById('glosEmpty');
    // Por palabras (js/busqueda.js): "resellos potosi" encuentra "resello" en Potosí.
    q.addEventListener('input', () => {
      const r = Busqueda.filtrar(q.value, terms.map((x) => x.el), (el) => {
        const x = terms.find((t) => t.el === el);
        return x.t + ' ' + x.d;
      });
      terms.forEach((x) => {
        if (x.el.hidden) return;
        x.el.classList.add('in');
        x.dt.innerHTML = Busqueda.resaltar(x.t, r.tokens, r.aprox);
        x.dd.innerHTML = Busqueda.resaltar(x.d, r.tokens, r.aprox);
      });
      empty.hidden = r.visibles > 0;
    });
  }
})();

/* Móvil (portada del museo): un deslizamiento corto lleva al bloque siguiente o al anterior, igual que la home. */
(function () {
  var vit = document.getElementById('vitrina');
  if (!vit) return;
  var mq = matchMedia('(max-width: 920px) and (pointer: coarse)');
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var root = document.documentElement, HDR = 64, copy = document.querySelector('.mu-hero-copy');
  var busy = false, y0 = null, x0 = 0, handled = false, skip = false;
  function docTop(el) {
    // la vitrina se anima al aparecer (transform): su lugar real es donde termina el texto del hero
    if (el === vit && copy) return copy.getBoundingClientRect().bottom + window.scrollY;
    return el.getBoundingClientRect().top + window.scrollY;
  }
  function stops() {
    var h = document.querySelector('.navbar, header'); HDR = h ? h.offsetHeight : 64;
    var s = [[0, 0]];
    [vit].concat([].slice.call(document.querySelectorAll('.mu .mu-sec'))).forEach(function (el) {
      var t = docTop(el); s.push([Math.max(0, t - HDR), t, el]);
    });
    var f = document.querySelector('.footer');
    if (f) { var t = docTop(f); s.push([Math.max(0, Math.min(t - HDR, root.scrollHeight - innerHeight)), t]); }
    return s.sort(function (a, b) { return a[0] - b[0]; });
  }
  function ease(t) { return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
  function animateTo(target, el) {
    var from = window.scrollY, dist = target - from;
    if (reduce || Math.abs(dist) < 2) { window.scrollTo(0, target); return; }
    busy = true;
    var ps = root.style.scrollSnapType, pb = root.style.scrollBehavior;
    root.style.scrollSnapType = 'none'; root.style.scrollBehavior = 'auto'; root.style.overflowAnchor = 'none';
    var dur = Math.min(900, 520 + Math.abs(dist) * .25), t0 = performance.now();
    (function step(now) {
      var t = Math.min(1, (now - t0) / dur);
      if (el) { var h = document.querySelector('.navbar'); dist = Math.max(0, docTop(el) - (h ? h.offsetHeight : HDR)) - from; }   // la página puede reacomodarse mientras anima
      window.scrollTo(0, from + dist * ease(t));
      if (t < 1) requestAnimationFrame(step);
      else {
        // corrección final: el navbar o imágenes que cargan pueden mover la página durante el salto
        function fix() { if (!el || y0 !== null) return; var hh = document.querySelector('.navbar'); var fin = Math.max(0, docTop(el) - (hh ? hh.offsetHeight : HDR)); if (Math.abs(fin - window.scrollY) > 2) window.scrollTo(0, fin); }
        fix(); setTimeout(fix, 450);   // el navbar se achica con transición: volver a ajustar cuando termina
        root.style.scrollSnapType = ps; root.style.scrollBehavior = pb; root.style.overflowAnchor = ''; setTimeout(function () { busy = false; }, 120);
      }
    })(t0);
  }
  document.addEventListener('touchstart', function (e) {
    if (e.touches.length === 1) { y0 = e.touches[0].clientY; x0 = e.touches[0].clientX; } else y0 = null;
    handled = false;
    skip = !!(e.target.closest && e.target.closest('.pz-track, .pz-tabs, .pz-dlg, input, select, textarea'));
  }, { passive: true });
  document.addEventListener('touchend', function () { y0 = null; }, { passive: true });
  document.addEventListener('touchmove', function (e) {
    if (!mq.matches || y0 === null) return;
    if (busy || handled) { if (e.cancelable) e.preventDefault(); return; }
    var dy = e.touches[0].clientY - y0, dx = e.touches[0].clientX - x0, y = window.scrollY;
    if (Math.abs(dy) < 4 || Math.abs(dy) < Math.abs(dx) || skip) return;
    var st = stops(), target = null, tel = null, i;
    if (dy < 0) {
      // bajar: saltar solo si el bloque siguiente ya asoma (no se saltea contenido de un bloque largo)
      for (i = 0; i < st.length; i++) if (st[i][0] > y + 60) { if (st[i][1] - y <= innerHeight + 140) { target = st[i][0]; tel = st[i][2]; } break; }
    } else {
      // subir: solo si estamos al inicio de un bloque; si el anterior es largo, ir a su final
      for (i = st.length - 1; i > 0; i--) if (Math.abs(y - st[i][0]) <= 24) {
        if (i > 1 && st[i][1] - st[i - 1][0] > innerHeight + 140) target = st[i][1] - innerHeight; else { target = st[i - 1][0]; tel = st[i - 1][2]; }
        if (target >= y - 8) target = null;
        break;
      }
    }
    if (target !== null) { handled = true; if (e.cancelable) e.preventDefault(); animateTo(target, tel); }
  }, { passive: false });
})();

/* Táctil (sin hover): las monedas de las vitrinas visibles se dan vuelta solas cada tanto, escalonadas. */
(function () {
  if (matchMedia('(hover: hover)').matches || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  if (!('IntersectionObserver' in window)) return;
  var cards = document.querySelectorAll('.vit');
  if (!cards.length) return;
  var vis = new Set();
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.intersectionRatio >= 0.6) vis.add(e.target); else vis.delete(e.target); });
  }, { threshold: [0, 0.6] });
  cards.forEach(function (c) { if (c.querySelector('.vit-flip')) io.observe(c); });
  function tick() {
    if (!document.hidden) {
      var i = 0;
      vis.forEach(function (c) { setTimeout(function () { c.classList.toggle('girada'); }, i++ * 350); });
    }
  }
  setTimeout(function () { tick(); setInterval(tick, 3000); }, 300);
})();

/* "Volver" en la ficha de una serie o en una sala: vuelve atrás en el historial hasta
   la página del museo desde donde se entró (aunque se haya pasado por varias
   series con Anterior/Siguiente), para quedar en el mismo lugar del scroll.
   Si se llegó desde fuera del museo, el enlace va a /museo como siempre. */
(function () {
  const links = document.querySelectorAll('.mu-volver, .mu-volver-fin a');
  if (!links.length) return;
  const KEY = 'muSerieDepth';
  const store = (d) => { try { sessionStorage.setItem(KEY, JSON.stringify({ path: location.pathname, d })); } catch (e) {} };
  let depth = history.state && history.state.muDepth;
  if (depth == null) {
    depth = 0;
    let ref = null;
    try { ref = new URL(document.referrer); } catch (e) {}
    if (ref && ref.origin === location.origin && ref.pathname.startsWith('/museo')) {
      const kind = (p) => p.split('/').slice(0, 3).join('/');   // /museo/serie o /museo/sala
      if (kind(ref.pathname) === kind(location.pathname) && /^\/museo\/(serie|sala)$/.test(kind(ref.pathname))) {
        let prev = null;
        try { prev = JSON.parse(sessionStorage.getItem(KEY)); } catch (e) {}
        depth = prev && prev.path === ref.pathname && prev.d ? prev.d + 1 : 0;
      } else {
        depth = 1;
      }
    }
    try { history.replaceState(Object.assign({}, history.state, { muDepth: depth }), ''); } catch (e) {}
  }
  store(depth);
  window.addEventListener('pageshow', () => store((history.state && history.state.muDepth) || 0));
  links.forEach((a) => a.addEventListener('click', (ev) => {
    const d = history.state && history.state.muDepth;
    if (d > 0) { ev.preventDefault(); history.go(-d); }
  }));
})();


/* Sala de curiosidades: la barra de categorías muestra una sola (o todas). La
   categoría va en el # de la dirección, así se puede compartir el enlace; sin
   JavaScript los mismos enlaces bajan hasta cada grupo. */
(function () {
  const nav = document.getElementById('cur-nav');
  if (!nav) return;
  const lista = document.getElementById('todas');
  const grupos = [...lista.querySelectorAll('.cur-grupo')];
  const tabs = [...nav.querySelectorAll('a[data-cat]')];
  const fila = nav.querySelector('.cur-tabs');
  const menu = document.querySelector('body > header, body > nav, .navbar');
  const medir = () => {
    const pegado = menu && /sticky|fixed/.test(getComputedStyle(menu).position);
    nav.parentNode.style.setProperty('--nav-h', (pegado ? Math.floor(menu.getBoundingClientRect().height) : 0) + 'px');
  };
  medir();
  if (menu && 'ResizeObserver' in window) new ResizeObserver(medir).observe(menu);   // el menú se achica al bajar
  window.addEventListener('resize', medir);

  function mostrar(cat, subir) {
    grupos.forEach((g) => { g.hidden = !!cat && g.id !== cat; });
    lista.classList.add('al-toque');   // al elegir, las piezas aparecen ya, sin esperar la animación
    tabs.forEach((t) => {
      if (t.dataset.cat !== cat) { t.removeAttribute('aria-current'); return; }
      t.setAttribute('aria-current', 'true');
      fila.scrollLeft = t.offsetLeft - fila.offsetLeft - (fila.clientWidth - t.offsetWidth) / 2;
    });
    if (subir) {   // la barra queda justo bajo el menú y la lista empieza debajo
      const alto = parseFloat(nav.parentNode.style.getPropertyValue('--nav-h')) || 0;
      const hueco = parseFloat(getComputedStyle(nav).marginBottom) || 0;
      window.scrollTo({ behavior: 'instant', top: lista.getBoundingClientRect().top + window.scrollY - alto - nav.offsetHeight - hueco + 1 });
    }
  }
  const delHash = () => {
    const h = location.hash.slice(1);
    return grupos.some((g) => g.id === h) ? h : '';
  };
  tabs.forEach((t) => t.addEventListener('click', (e) => {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    const cat = t.dataset.cat;
    // Si ya se había bajado, la categoría nueva arranca desde su principio.
    const bajo = lista.getBoundingClientRect().top < nav.getBoundingClientRect().bottom;
    try { history.replaceState(history.state, '', cat ? '#' + cat : location.pathname + location.search); } catch (err) {}
    mostrar(cat, bajo);
  }));
  window.addEventListener('hashchange', () => mostrar(delHash(), true));
  if (delHash()) mostrar(delHash(), true);
})();

/* Zoom: las fotos de detalle (encapsulados, errores) y las monedas de las fichas se abren grandes al hacer clic. */
(function () {
  const imgs = document.querySelectorAll('.vdetalle img, .ficha-img img');
  if (!imgs.length) return;
  let box = null;
  function cerrar() { if (box) { box.remove(); box = null; document.body.style.overflow = ''; } }
  function abrir(src, alt) {
    cerrar();
    box = document.createElement('div');
    box.className = 'mu-zoom';
    box.setAttribute('role', 'dialog');
    box.setAttribute('aria-label', alt || 'Imagen ampliada');
    box.innerHTML = '<button type="button" class="mu-zoom-x" aria-label="Cerrar">×</button><img alt="">';
    const im = box.querySelector('img');
    im.src = src; im.alt = alt || '';
    im.addEventListener('click', (e) => { e.stopPropagation(); box.classList.toggle('full'); });
    box.addEventListener('click', cerrar);
    document.body.appendChild(box);
    document.body.style.overflow = 'hidden';
  }
  imgs.forEach((i) => {
    i.addEventListener('click', () => abrir(i.currentSrc || i.src, i.alt));
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') cerrar(); });
})();

/* Series (táctil): las monedas que giran solas se pausan cuando la vitrina sale de la pantalla. */
(function () {
  if (!('IntersectionObserver' in window)) return;
  var cards = document.querySelectorAll('.cs-vit');
  if (!cards.length) return;
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) { e.target.classList.toggle('fuera', !e.isIntersecting); });
  }, { rootMargin: '80px 0px' });
  cards.forEach(function (c) { io.observe(c); });
})();
