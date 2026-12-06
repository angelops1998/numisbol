// Inicio "Casa de Moneda": prensa, cinta, contadores, capítulos, pila de
// tarjetas y vitrina giratoria. Todo vive dentro de #cm.
(() => {
  const cm = document.getElementById('cm');
  if (!cm) return;
  const motion = !matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const $ = s => cm.querySelector(s), $$ = s => [...cm.querySelectorAll(s)];
  const IMG = name => cm.dataset['img-' + name] || cm.getAttribute('data-img-' + name);

  /* Brillo que sigue al cursor en paneles */
  $$('.glow').forEach(el => el.addEventListener('pointermove', e => {
    const b = el.getBoundingClientRect();
    el.style.setProperty('--mx', (e.clientX - b.left) + 'px');
    el.style.setProperty('--my', (e.clientY - b.top) + 'px');
  }));

  /* Botones magnéticos */
  if (fine && motion) $$('.magnet').forEach(el => {
    el.addEventListener('pointermove', e => {
      const b = el.getBoundingClientRect();
      const x = (e.clientX - b.left - b.width / 2) * 0.22, y = (e.clientY - b.top - b.height / 2) * 0.35;
      el.style.transition = 'transform 120ms linear'; el.style.transform = `translate(${x}px, ${y}px)`;
    });
    el.addEventListener('pointerleave', () => { el.style.transition = ''; el.style.transform = ''; });
  });

  /* ── Prensa: acuñación ─────────────────────── */
  // Piezas de la prensa: { img: 'clave data-img-*', alt, den, year, mint, note }.
  // Vacía mientras llegan las fotos nuevas: la prensa muestra solo el cospel liso.
  const COINS = [
    { img: 'fao1968_a', back: 'fao1968_r', alt: '1 Peso boliviano 1968, anverso con el escudo de Bolivia', altBack: '1 Peso boliviano 1968, reverso FAO: Guerra contra el hambre', den: '1 Peso boliviano', year: '1968', mint: 'Stuttgart', note: 'Serie FAO',
      title: 'Guerra contra el Hambre', source: 'Autor: Círculo Numismático Cochabamba',
      info: [
        "La moneda \"Guerra contra el Hambre\" de 1 Peso Boliviano (emitida en 1968 bajo el programa de la FAO) es extremadamente escasa debido principalmente a su bajísima tirada de producción y a su distribución limitada, lo que la convierte en una de las piezas más codiciadas de la numismática contemporánea en Bolivia.",
        "A diferencia de las monedas comunes de circulación masiva de esa época, la moneda de la FAO de 1968 solo se acuñaron 25,000 ejemplares con los grabados del eximio talla Wolfgang Theodore Döehm en la ceca de Stuttgart, Alemania.",
        "De ese total, unas 10,000 piezas fueron destinadas exclusivamente a los álbumes internacionales y paneles monetarios oficiales de la FAO (FAO Money Panels), quedando solo una fracción muy pequeña (unas 15,000) para distribución en Bolivia. Estas piezas nunca llegaron a circular de mano en mano en los mercados bolivianos.",
        "Esta fue la única ocasión en la que Bolivia acuñó una moneda específica integrándose activamente a este programa global de la Food and Agriculture Organization."
      ] },
    { img: 'cincuenta1937_a', back: 'cincuenta1937_r', alt: '50 Centavos 1937, anverso con el escudo de Bolivia', altBack: '50 Centavos 1937, reverso Art Déco con la mano y la antorcha', den: '50 Centavos', year: '1937', mint: 'Viena', note: 'Art Déco',
      title: 'Una joya Art Déco', source: 'Autor: William Camacho Mendoza – Token King',
      info: [
        "Acuñada en 1937, en el ocaso del Art Déco (1920–1939), es considerada una de las monedas mejor diseñadas de Bolivia: figura en el top 10 de la numismática boliviana y entre las grandes monedas Art Déco del mundo.",
        "El anverso muestra REPÚBLICA DE BOLIVIA en letras cilíndricas, rectas y triangulares, nueve estrellas y, dentro de un ribete de puntos, el Cerro Rico, una capilla, una alpaca, una espiga de trigo, una palmera y un sol con rostro humano.",
        "El reverso alude a los gobiernos socialistas de David Toro y Germán Busch: una mano empuña una antorcha entre tenazas, rodeada por CINCUENTA CENTAVOS. Ambas caras están en altorrelieve, y sus letras P, A y C son idénticas a las que usaría Pac-Man en 1980.",
        "Su grabador fue Richard Placht, alemán de los Sudetes nacido en Bohemia, formado en Gablonz, Praga y Viena, y director del grabado de la Ceca de Viena desde 1916."
      ] },
    { img: 'veinte1907_a', back: 'veinte1907_r', alt: '20 Centavos 1907, anverso con el escudo de Bolivia', altBack: '20 Centavos 1907, reverso con la leyenda La unión es la fuerza', den: '20 Centavos', year: '1907', mint: 'Potosí', note: 'Mega rara',
      title: 'Los 20 centavos de 1907', source: 'Colección: Círculo Numismático Cochabamba · Fuente: Brian R. Stickney',
      info: [
        "Una de las grandes rarezas de la numismática boliviana: de las 41.905 monedas de 20 centavos acuñadas en Potosí en 1907, solo sobrevive poco más de una decena.",
        "Durante años su tirada fue un misterio, hasta que la investigación de Brian R. Stickney (Bolivian Silver Coinage 1870–1909) la reveló. El catálogo Monedas de Bolivia 1825 – actualidad, de Tito Ronald Medrano Araúz, será el primero en publicarla.",
        "Este ejemplar, en un estado de conservación excepcional, muestra además un repinte en el reverso. Pocos monetarios en Bolivia incluyen esta pieza, y cuando aparece una a la venta alcanza precios muy elevados.",
        "Plata · 4,6 g · 24 mm · canto estriado · giro moneda."
      ] },
    { img: 'soles1827_8_b', back: 'soles1827_8_a', alt: '8 Soles 1827, anverso con el busto de Bolívar', altBack: '8 Soles 1827, reverso con el árbol y las llamas', den: '8 Soles', year: '1827', mint: 'Potosí', note: 'Primer sol',
      title: 'La primera moneda con Bolívar', source: 'Fuentes: Víctor Torrealba, Monedas de Venezuela · Arnaldo Cunietti-Ferrando, La Casa de la Moneda de Potosí durante las Guerras de la Independencia (2016)',
      info: [
        "El 8 soles de 1827 es la primera moneda del mundo con la efigie de Simón Bolívar. Venezuela, su patria, recién lo pondría en una moneda en 1873, casi medio siglo después. También es una de las primeras monedas propiamente bolivianas: hasta entonces Potosí seguía acuñando reales con el busto de Fernando VII.",
        "La ley del 20 de noviembre de 1826 ordenó acuñar desde enero de 1827 con el busto del Libertador a la heroica. Como no existía un retrato oficial, Sucre pidió cambiar el manto real por el uniforme militar, con corona de laurel recogida por un pequeño lazo y el nombre BOLÍVAR integrado al pie del busto.",
        "El Talla Mayor Pedro Venavides y sus ayudantes terminaron los punzones y matrices el 19 de diciembre de 1826. Antes había grabado ensayos de 8 y 4 soles con un busto imaginario que no fueron aprobados.",
        "Anverso: LIBRE POR LA CONSTITUCION. Reverso: el árbol de la libertad entre dos llamas, REPUBLICA BOLIVIANA y estrellas que representan a los departamentos. En el canto, la leyenda AYACUCHO SUCRE 1824, grabada en hueco para que se leyera mejor con el uso.",
        "Plata de 10 dineros 20 granos · 27 g. Las primeras piezas salieron a circular en febrero de 1827."
      ] },
    { img: 'reales1825_a', back: 'reales1825_r', alt: '8 Reales 1825, anverso con el busto de Fernando VII', altBack: '8 Reales 1825, reverso con el escudo español', den: '8 Reales', year: '1825', mint: 'Potosí', note: 'Busto de Fernando VII',
      title: 'Una república con cara de rey', source: 'Fuente: Arnaldo Cunietti-Ferrando, La Casa de la Moneda de Potosí durante las Guerras de la Independencia (2016)',
      info: [
        "La ley del 17 de agosto de 1825 creó los soles con el Cerro de Potosí, un sol naciente, el árbol de la libertad y dos alpacas. Nunca llegó a cumplirse: la guerra había vaciado la Casa de Moneda de funcionarios con experiencia y no había quien abriera cuños nuevos.",
        "En enero de 1826 el prefecto Pérez de Urdininea informó a Sucre que no se había cambiado el sello ni el año. Así, Potosí siguió acuñando con el busto de Fernando VII y la fecha 1825 inmovilizada: las primeras monedas de la república llevaban la cara del rey de España.",
        "Una ley de julio de 1826 quiso poner a Bolívar en el oro y a Sucre en la plata. Sucre se negó a aparecer en las monedas, y recién el 20 de noviembre se aprobó la ley que puso a Bolívar en todas las piezas desde 1827.",
        "Las monedas menores siguieron saliendo con Fernando VII y 1825 hasta mediados de enero de 1827, cuando por fin estuvieron listos sus cuños republicanos."
      ] }
  ];
  const die = $('#die'), blank = $('#blank'), img = $('#coinImg'), back = $('#coinBack'), flash = $('#flash'), ring = $('#ring');
  const mover = $('#mover'), flip = $('#flip'), shine = $('#press .shine'), shadow = $('#press .anvil');
  const wrap = $('#coinwrap'), coin3d = $('#coin3d'), stage = $('#stage');
  if (stage) {
    $('#dots').innerHTML = '<i></i>'.repeat(COINS.length);
    // canto: discos apilados entre las dos caras
    const N = 16;
    for (let i = 0; i < N; i++) {
      const e = document.createElement('span'); e.className = 'edge';
      e.style.transform = `translateZ(calc(var(--thick) * ${(i / (N - 1) * .94 - .47).toFixed(3)}))`;
      flip.prepend(e);
    }
  }
  const dots = $$('#dots i');
  let idx = 0, busy = false, autoTimer = null, pressVisible = true, shown = false, turning = false, run = 0;

  function scramble(el, text) {
    if (!motion) { el.textContent = text; return; }
    const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789·';
    let f = 0; const total = 14;
    const tick = () => {
      f++;
      el.textContent = text.split('').map((c, i) => c === ' ' || i < (f / total) * text.length ? c : chars[(Math.random() * chars.length) | 0]).join('');
      if (f < total) requestAnimationFrame(tick); else el.textContent = text;
    };
    tick();
  }
  function setDots() {
    dots.forEach((d, i) => { d.classList.toggle('done', i < idx); d.classList.remove('on'); });
    void dots[idx].offsetWidth; dots[idx].classList.add('on');
  }
  function sparks() {
    for (let i = 0; i < 10; i++) {
      const s = document.createElement('span'); s.className = 'spark';
      stage.appendChild(s);
      const a = (Math.PI * 2 * i) / 10 + Math.random() * .4, d = 120 + Math.random() * 70;
      s.animate([
        { opacity: 1, transform: 'translate(-50%,-50%) scale(1)' },
        { opacity: 0, transform: `translate(calc(-50% + ${Math.cos(a) * d}px), calc(-50% + ${Math.sin(a) * d * .6 + 20}px)) scale(.4)` }
      ], { duration: 650 + Math.random() * 250, easing: 'cubic-bezier(0.23, 1, 0.32, 1)' }).onfinish = () => s.remove();
    }
  }
  function setFaces(c) {
    img.src = IMG(c.img); img.alt = c.alt;
    back.src = IMG(c.back || c.img); back.alt = c.altBack || c.alt;
  }
  const wait = ms => new Promise(r => setTimeout(r, ms));
  // se levanta, gira media vuelta con un leve cabeceo y cae mostrando la otra cara
  function turnOver(from = 0) {
    const y = d => `rotateY(${from + d}deg)`;
    const E = 'cubic-bezier(0.45, 0, 0.2, 1)', D = 2400;
    shine.animate([{ opacity: 1 }, { opacity: 0, offset: .15 }, { opacity: 0, offset: .85 }, { opacity: 1 }], { duration: D });
    shadow.animate([
      { transform: 'scale(1)', opacity: 1 },
      { transform: 'scale(.62)', opacity: .45, offset: .45 },
      { transform: 'scale(1.06)', opacity: 1, offset: .82 },
      { transform: 'scale(1)', opacity: 1 }
    ], { duration: D, easing: E });
    return flip.animate([
      { transform: `translate3d(0,0,0) rotateX(0deg) ${y(0)} rotateZ(0deg)` },
      { transform: `translate3d(0,-7%,60px) rotateX(14deg) ${y(70)} rotateZ(-4deg)`, offset: .3 },
      { transform: `translate3d(0,-8%,70px) rotateX(8deg) ${y(130)} rotateZ(3deg)`, offset: .52 },
      { transform: `translate3d(0,1.5%,0) rotateX(-6deg) ${y(188)} rotateZ(0deg)`, offset: .8 },
      { transform: `translate3d(0,-.6%,0) rotateX(2deg) ${y(177)} rotateZ(0deg)`, offset: .91 },
      { transform: `translate3d(0,0,0) rotateX(0deg) ${y(180)} rotateZ(0deg)` }
    ], { duration: D, easing: E, fill: 'forwards' }).finished;
  }
  async function strike(next) {
    if (busy) return; busy = true;
    const my = ++run;
    const c = COINS[next];
    wrap.classList.remove('idle');
    if (!motion) {
      setFaces(c); flip.getAnimations().forEach(a => a.cancel());
      flip.style.transform = c.back ? 'rotateY(180deg)' : '';
      finish(next, c); return;
    }
    const E = 'cubic-bezier(0.23, 1, 0.32, 1)';
    // la pieza anterior sale, entra el cospel liso
    if (shown) await mover.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'translateX(70px) rotate(25deg) scale(.9)' }], { duration: 340, easing: 'cubic-bezier(0.55, 0, 1, 0.45)', fill: 'forwards' }).finished;
    else mover.animate([{ opacity: 0 }, { opacity: 0 }], { duration: 1, fill: 'forwards' });
    flip.getAnimations().forEach(a => a.cancel());
    setFaces(c);
    blank.style.opacity = 1;
    await blank.animate([{ opacity: 0, transform: 'translateX(-70px) scale(.92)' }, { opacity: 1, transform: 'none' }], { duration: 420, easing: E }).finished;
    // baja el cuño
    const fall = { duration: 230, easing: 'cubic-bezier(0.55, 0, 1, 0.45)', fill: 'forwards' };
    const dieH = die.offsetHeight, target = stage.offsetHeight / 2 - wrap.offsetHeight / 2;
    await die.animate([{ translate: '-50% -94%' }, { translate: `-50% ${target - dieH}px` }], fall).finished;
    // impacto
    stage.animate([{ transform: 'translate(0,0)' }, { transform: 'translate(2px,3px)' }, { transform: 'translate(-2px,-1px)' }, { transform: 'translate(0,0)' }], { duration: 160 });
    coin3d.animate([{ transform: 'scale(1.04, .96)' }, { transform: 'none' }], { duration: 260, easing: E });
    flash.animate([{ opacity: .9 }, { opacity: 0 }], { duration: 420, easing: E });
    ring.animate([{ opacity: .8, transform: 'scale(.9)' }, { opacity: 0, transform: 'scale(1.7)' }], { duration: 750, easing: E });
    sparks();
    mover.getAnimations().forEach(a => a.cancel());
    shown = true;
    img.animate([{ filter: 'brightness(1.8) contrast(.6)' }, { filter: 'none' }], { duration: 380, easing: E });
    blank.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 300, easing: E }).onfinish = () => { blank.style.opacity = 0; };
    // sube el cuño
    die.animate([{ translate: `-50% ${target - dieH}px` }, { translate: '-50% -94%' }], { duration: 650, easing: E, fill: 'forwards', delay: 90 });
    finish(next, c, false);
    // con el cuño arriba, la pieza se da vuelta
    // se da vuelta dos veces (reverso y de nuevo anverso) antes de la siguiente
    // (el botón puede interrumpir esta parte y pasar a la siguiente pieza)
    if (c.back) {
      turning = true;
      try {
        await wait(620); if (my !== run) return;
        await turnOver(0); if (my !== run) return;
        await wait(900); if (my !== run) return;
        await turnOver(180); if (my !== run) return;
      } catch { return; }
      turning = false;
    }
    wrap.classList.add('idle'); busy = false; schedule();
  }
  function finish(next, c, release = true) {
    idx = next;
    $('#pressCount').textContent = `Pieza ${idx + 1} de ${COINS.length}`;
    $$('.readout dd').forEach((dd, i) => setTimeout(() => scramble(dd, c[dd.dataset.k]), i * 70));
    setDots();
    $('#coinHint').hidden = !c.info;
    if (release) setTimeout(() => { wrap.classList.add('idle'); busy = false; schedule(); }, 700);
  }
  function schedule() {
    clearTimeout(autoTimer);
    if (motion) autoTimer = setTimeout(() => {
      if (pressVisible && document.visibilityState === 'visible' && !$('#coinInfo')?.open) strike((idx + 1) % COINS.length); else schedule();
    }, 2200);
  }
  if (stage && COINS.length) {
    $('#press').classList.remove('empty');
    img.hidden = false; back.hidden = false; $('#strike').hidden = false;
    $('#strike').addEventListener('click', () => {
      if (turning) { run++; turning = false; busy = false; }
      clearTimeout(autoTimer);
      strike((idx + 1) % COINS.length);
    });
    new IntersectionObserver(([e]) => { pressVisible = e.isIntersecting; }).observe($('#press'));
    setDots();
    setFaces(COINS[0]);
    if (cm.classList.contains('anim') && motion) {
      mover.animate([{ opacity: 0 }, { opacity: 0 }], { duration: 1, fill: 'forwards' });
      setTimeout(() => strike(0), 900);
    } else { shown = true; finish(0, COINS[0]); }

    // ficha de la moneda al hacer click
    const dlg = $('#coinInfo');
    const openInfo = () => {
      const c = COINS[idx];
      if (!c.info || !dlg) return;
      $('#coinInfoImg').src = IMG(c.back || c.img);
      $('#coinInfoKicker').textContent = `${c.den} · ${c.year} · ${c.mint}`;
      $('#coinInfoTitle').textContent = c.title || c.den;
      const body = $('#coinInfoBody'); body.replaceChildren();
      c.info.forEach(t => { const p = document.createElement('p'); p.textContent = t; body.appendChild(p); });
      $('#coinInfoSrc').textContent = c.source || '';
      clearTimeout(autoTimer);
      dlg.showModal();
    };
    wrap.addEventListener('click', openInfo);
    $('#coinHint').addEventListener('click', openInfo);
    
    wrap.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openInfo(); } });
    dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close(); });
    dlg.addEventListener('close', () => { if (!busy) schedule(); });

  }

  /* ── Cinta de leyendas ─────────────────────── */
  const LEG = ['Libre por la Constitución', 'sol_a', 'República Boliviana', 'cuartillo_a', 'Potosí 1852', 'cincuenta', 'Un peso boliviano', 'peso1980', 'Casa de Moneda'];
  const half = LEG.map(x => IMG(x) ? `<img src="${IMG(x)}" alt="" width="38" height="38">` : `<span>${x}</span>`).join('');
  $('#ticker').innerHTML = half + half;

  /* ── Revelado al hacer scroll ─────────────────────── */
  const reveals = $$('.reveal');
  reveals.forEach(el => { if (el.getBoundingClientRect().top > innerHeight * 0.92 && motion) el.classList.add('pending'); });
  const io = new IntersectionObserver(entries => entries.forEach(e => {
    if (!e.isIntersecting) return;
    e.target.classList.remove('pending'); io.unobserve(e.target);
  }), { rootMargin: '0px 0px -8% 0px' });
  reveals.forEach(el => io.observe(el));

  function whenSeen(el, fn, margin = '-15%') {
    const o = new IntersectionObserver(([e]) => { if (e.isIntersecting) { fn(); o.disconnect(); } }, { rootMargin: `0px 0px ${margin} 0px` });
    o.observe(el);
  }

  /* ── Odómetros ─────────────────────── */
  $$('.odo').forEach(el => {
    const to = el.dataset.to;
    if (!motion) return;
    el.setAttribute('aria-label', to);
    el.innerHTML = to.split('').map((d, i) => `<span class="col" aria-hidden="true" style="--d:${i * 120}ms">${'0123456789'.split('').map(n => `<span>${n}</span>`).join('')}</span>`).join('');
    whenSeen(el, () => el.querySelectorAll('.col').forEach((c, i) => { c.style.transform = `translateY(-${+to[i]}em)`; }), '-10%');
  });

  /* Conteo del valor de la colección (ejemplo) */
  $$('.countup').forEach(el => {
    if (!motion) return;
    const to = +el.dataset.to; el.textContent = '0';
    whenSeen(el, () => {
      const t0 = performance.now(), D = 1400;
      const step = t => { const p = Math.min(1, (t - t0) / D), e = 1 - Math.pow(1 - p, 4); el.textContent = Math.round(to * e).toLocaleString('es-BO'); if (p < 1) requestAnimationFrame(step); };
      requestAnimationFrame(step);
    });
  });

  /* ── Capítulos: scroll horizontal anclado ─────────────────────── */
  const etrack = $('#etrack'), rail = $('#rail'), epochsEl = $('#catalogo');
  if (etrack) {
    const ecards = [...etrack.children], rbtns = [...rail.children];
    const pinned = motion;
    // Medidas cacheadas: leer rects en cada frame forzaba layout y daba tirones.
    let total = 0, maxX = 0, base = 0, geo = [], eTop = 0, curX = 0;
    const measure = () => {
      total = epochsEl.offsetHeight - innerHeight;
      maxX = etrack.scrollWidth - etrack.parentElement.clientWidth;
      // Centros reales de cada tarjeta sin el desplazamiento actual de la pista.
      geo = ecards.map(c => { const b = c.getBoundingClientRect(); return b.left + b.width / 2 - curX; });
      base = 0;
      maxX = Math.max(maxX, geo[geo.length - 1] - innerWidth / 2);
      eTop = 0; for (let el = epochsEl; el; el = el.offsetParent) eTop += el.offsetTop;
    };
    let lastBest = -1;
    // Pausa al inicio y al final: el bloque queda quieto un rato antes de girar.
    const HOLD = 0.12;
    const epochFx = () => {
      if (!pinned) return;
      const top = eTop - scrollY;
      const p = Math.max(0, Math.min(1, (-top / total - HOLD) / (1 - 2 * HOLD)));
      if (top > innerHeight || top < -total - innerHeight) return;
      const x = -p * maxX; curX = x;
      etrack.style.transform = `translate3d(${x.toFixed(1)}px, 0, 0)`;
      rail.style.setProperty('--p', p.toFixed(4));
      const mid = innerWidth / 2;
      let best = 0, bestD = Infinity;
      ecards.forEach((c, i) => {
        const d = (base + x + geo[i] - mid) / innerWidth, ad = Math.min(1, Math.abs(d));
        c.style.setProperty('--es', (1 - ad * 0.08).toFixed(3));
        c.style.setProperty('--eo', (1 - ad * 0.45).toFixed(3));
        c.style.setProperty('--er', (d * 50).toFixed(1) + 'deg');
        c.style.setProperty('--ex', (d * -120).toFixed(1) + 'px');
        if (Math.abs(d) < bestD) { bestD = Math.abs(d); best = i; }
      });
      if (best !== lastBest) { rbtns.forEach((b, i) => b.classList.toggle('on', i === best)); lastBest = best; }
    };
    // Paradas por moneda para el swipe del móvil: cada una deja la tarjeta centrada.
    window.__epochStops = () => {
      measure();
      const mid = innerWidth / 2;
      return ecards.slice(1).map((c, j) => {
        const p = Math.max(0, Math.min(1, (base + geo[j + 1] - mid) / maxX));
        return Math.round(eTop + (HOLD + (1 - 2 * HOLD) * p) * total);
      });
    };
    rbtns.forEach((b, i) => b.addEventListener('click', () => {
      if (!pinned) { ecards[i].scrollIntoView({ behavior: 'smooth', inline: 'start', block: 'nearest' }); return; }
      const total = epochsEl.offsetHeight - innerHeight;
      const maxX = etrack.scrollWidth - etrack.parentElement.clientWidth;
      const p = Math.min(1, ecards[i].offsetLeft / maxX) * 0.76 + 0.12;
      scrollTo({ top: epochsEl.getBoundingClientRect().top + scrollY + p * total, behavior: 'smooth' });
    }));
    if (pinned) {
      let ticking = false;
      addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(() => { ticking = false; epochFx(); }); } }, { passive: true });
      addEventListener('resize', () => { measure(); epochFx(); });
      measure(); epochFx();
    }
  }

  /* ── Pila de tarjetas ─────────────────────── */
  const cards = $$('.card');
  function stackFx() {
    cards.forEach((c, i) => {
      const next = cards[i + 1];
      if (!next) return;
      const cb = c.getBoundingClientRect(), nb = next.getBoundingClientRect();
      const p = Math.max(0, Math.min(1, 1 - (nb.top - cb.top) / cb.height));
      c.style.setProperty('--sc', (1 - p * 0.05).toFixed(4));
      c.style.setProperty('--br', (1 - p * 0.25).toFixed(3));
    });
  }
  if (motion) {
    let ticking = false;
    addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(() => { ticking = false; stackFx(); }); } }, { passive: true });
    stackFx();
  }

  /* ── Escala de rareza ─────────────────────── */
  const scale = $('#scale');
  if (scale) { if (motion) whenSeen(scale, () => scale.classList.remove('pending')); else scale.classList.remove('pending'); }

  /* ── Vitrina giratoria ─────────────────────── */
  const PIECES = [
    ['cuartillo_r', '1/4 Sol', '1852 · Potosí'], ['sol_r', '8 Soles', '1841 · Potosí'], ['bolivar_plata', 'Simón Bolívar', 'Libertador de Colombia'],
    ['republica', 'República de Bolivia', 'Cerro y llama'], ['escudo', 'Escudo nacional', 'República de Bolivia'],
    ['cincuenta', '50 Centavos', '1980'], ['peso1980', '1 Peso boliviano', '1980'], ['sol_a', '8 Soles', '1841 · anverso']
  ];
  const cring = $('#cring'), car = $('#carousel'), cap = $('#ccap');
  if (car) {
    const N = PIECES.length, step = 360 / N;
    const items = PIECES.map(([src, t, s]) => {
      const el = document.createElement('div'); el.className = 'carousel-item';
      el.innerHTML = `<img src="${IMG(src)}" alt="${t}, ${s}" draggable="false" loading="lazy">`;
      cring.appendChild(el); return el;
    });
    let angle = 0, vel = motion ? -0.12 : 0, dragX = null, lastX = 0, lastT = 0, front = -1, carVisible = false;
    const radius = () => Math.min(340, car.offsetWidth * 0.36);
    const layout = () => {
      const R = radius();
      items.forEach((el, i) => {
        const a = (i * step + angle) * Math.PI / 180;
        const z = Math.cos(a), s = 0.62 + (z + 1) * 0.24;
        el.style.transform = `translate3d(${Math.sin(a) * R}px, ${(1 - z) * -18}px, ${z * R * 0.5}px) scale(${s.toFixed(3)})`;
        el.style.zIndex = Math.round((z + 1) * 100);
        el.style.opacity = (0.35 + (z + 1) * 0.325).toFixed(2);
        el.style.filter = `brightness(${(0.55 + (z + 1) * 0.225).toFixed(2)})`;
      });
      const f = ((Math.round(-angle / step) % N) + N) % N;
      if (f !== front) {
        front = f; cap.classList.add('swap');
        setTimeout(() => { cap.innerHTML = `<b>${PIECES[f][1]}</b><span>${PIECES[f][2]}</span>`; cap.classList.remove('swap'); }, 160);
      }
    };
    const loop = () => {
      if (dragX === null) {
        if (Math.abs(vel) > 0.13) vel *= 0.95; else if (motion) vel += ((vel < 0 ? -0.12 : 0.12) - vel) * 0.05;
        angle += vel;
      }
      layout();
      if (carVisible) requestAnimationFrame(loop);
    };
    new IntersectionObserver(([e]) => { const was = carVisible; carVisible = e.isIntersecting; if (carVisible && !was) requestAnimationFrame(loop); }).observe(car);
    layout();
    car.addEventListener('pointerdown', e => { dragX = e.clientX; lastX = e.clientX; lastT = performance.now(); car.setPointerCapture(e.pointerId); });
    car.addEventListener('pointermove', e => {
      if (dragX === null) return;
      const now = performance.now(), dx = e.clientX - lastX;
      angle += dx * 0.35; vel = dx * 0.35 / Math.max(1, (now - lastT) / 16);
      lastX = e.clientX; lastT = now; if (!carVisible) layout();
    });
    const release = () => { dragX = null; };
    car.addEventListener('pointerup', release); car.addEventListener('pointercancel', release);
    car.addEventListener('keydown', e => {
      if (e.key === 'ArrowLeft') { vel = 0; angle += step; layout(); }
      if (e.key === 'ArrowRight') { vel = 0; angle -= step; layout(); }
    });
  }
})();

/* Móvil: un deslizamiento lleva al siguiente bloque (hero → prensa → cifras) y de vuelta, con animación propia. */
(function () {
  var mq = matchMedia('(max-width: 920px) and (pointer: coarse)');
  var press = document.getElementById('press');
  var ticker = document.querySelector('.cm .ticker');
  if (!press) return;
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var root = document.documentElement;
  var busy = false, y0 = null, x0 = 0, handled = false, onStage = false;
  function docTop(el) { var t = 0; while (el) { t += el.offsetTop; el = el.offsetParent; } return t; }
  /* cada parada: [scroll destino, borde superior real del bloque] */
  function stops() {
    var s = [[0, 0]];
    function add(el, off) { if (el) { var t = docTop(el); s.push([Math.max(0, t - off), t]); } }
    add(press, 76);
    add(ticker, 66);
    var ev = ticker && ticker.nextElementSibling && ticker.nextElementSibling.nextElementSibling;
    if (ev && ev.tagName === 'SECTION') add(ev, 90);
    add(document.getElementById('catalogo'), 0);
    if (window.__epochStops) window.__epochStops().forEach(function (t) { s.push([t, t]); });
    var cat = document.getElementById('catalogo'), herr = document.querySelector('#herramientas .head');
    // De la última moneda a "Para coleccionistas": el tramo entre ambos es solo la pausa del catálogo.
    if (cat && herr) s.push([Math.max(0, docTop(herr) - 64), docTop(cat) + cat.offsetHeight - window.innerHeight]);
    return s.sort(function (a, b) { return a[0] - b[0]; });
  }
  function ease(t) { return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
  function animateTo(target) {
    var from = window.scrollY, dist = target - from;
    if (reduce || Math.abs(dist) < 2) { window.scrollTo(0, target); return; }
    busy = true;
    var prevSnap = root.style.scrollSnapType, prevBeh = root.style.scrollBehavior;
    root.style.scrollSnapType = 'none'; root.style.scrollBehavior = 'auto';
    var dur = Math.min(900, 520 + Math.abs(dist) * .25), t0 = performance.now();
    (function step(now) {
      var t = Math.min(1, (now - t0) / dur);
      window.scrollTo(0, from + dist * ease(t));
      if (t < 1) requestAnimationFrame(step);
      else { root.style.scrollSnapType = prevSnap; root.style.scrollBehavior = prevBeh; setTimeout(function () { busy = false; }, 120); }
    })(t0);
  }
  document.addEventListener('touchstart', function (e) {
    if (e.touches.length === 1) { y0 = e.touches[0].clientY; x0 = e.touches[0].clientX; } else y0 = null;
    handled = false;
    onStage = !!(e.target.closest && e.target.closest('.stage, .coin-info, input, select, textarea'));
  }, { passive: true });
  // al soltar el dedo bajando, si el bloque siguiente ya ocupa buena parte de la pantalla, terminar de llevarlo arriba
  document.addEventListener('touchend', function (e) {
    if (!mq.matches || y0 === null || handled || busy || onStage) return;
    var dy = e.changedTouches[0].clientY - y0;
    if (dy > -12) return;
    var y = window.scrollY, st = stops();
    for (var i = 0; i < st.length; i++) {
      var rel = st[i][1] - y;
      if (st[i][0] > y + 8 && rel > 0 && rel < innerHeight * 0.75) { animateTo(st[i][0]); break; }
    }
  }, { passive: true });
  document.addEventListener('touchmove', function (e) {
    if (!mq.matches || y0 === null) return;
    if (busy || handled) { if (e.cancelable) e.preventDefault(); return; }
    var dy = e.touches[0].clientY - y0, dx = e.touches[0].clientX - x0, y = window.scrollY;
    if (Math.abs(dy) < 4 || Math.abs(dy) < Math.abs(dx) || onStage) return;
    var st = stops(), target = null, i;
    if (dy < 0) {                                  // scroll hacia abajo: siguiente parada cercana
      // solo salta si el bloque siguiente ya asoma en pantalla: así no se saltea contenido del bloque actual
      for (i = 0; i < st.length; i++) if (st[i][0] > y + 60) { if (st[i][1] - y <= innerHeight + 48) target = st[i][0]; break; }
    } else {                                       // scroll hacia arriba: parada anterior si estamos justo en una
      for (i = st.length - 1; i > 0; i--) if (Math.abs(y - st[i][0]) <= 24 || (i === 1 && y > 8 && y <= st[1][0] + innerHeight * 0.3)) {
        // al subir, si el bloque anterior es más alto que la pantalla, ir a su final y no a su inicio
        target = i > 1 && st[i][1] - st[i - 1][0] > innerHeight + 48 ? st[i][1] - innerHeight : st[i - 1][0];   // al hero siempre va al inicio
        if (target >= y - 8) target = null;   // ya estamos ahí: scroll libre
        break;
      }
    }
    if (target !== null) { handled = true; if (e.cancelable) e.preventDefault(); animateTo(target); }
  }, { passive: false });
})();
