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

  // Vitrina principal: tocar da vuelta la moneda; los puntos cambian de pieza.
  const vcoin = document.getElementById('vcoin');
  if (vcoin) {
    const faces = vcoin.querySelectorAll('.face');
    const placas = mu.querySelectorAll('.placa-i');
    const dots = mu.querySelectorAll('.pdot');
    let cur = 0, timer = null;
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    const show = (i) => {
      cur = i;
      vcoin.classList.remove('flipped');
      faces.forEach((f) => f.classList.toggle('on', +f.dataset.i === i));
      placas.forEach((p) => p.classList.toggle('on', +p.dataset.i === i));
      dots.forEach((d) => d.classList.toggle('on', +d.dataset.i === i));
    };
    // Ciclo: anverso → reverso → siguiente pieza.
    const tick = () => {
      if (!vcoin.classList.contains('flipped')) vcoin.classList.add('flipped');
      else show((cur + 1) % dots.length);
    };
    const start = () => { if (!reduce && dots.length) { clearInterval(timer); timer = setInterval(tick, 4200); } };

    vcoin.addEventListener('click', () => { vcoin.classList.toggle('flipped'); start(); });
    dots.forEach((d) => d.addEventListener('click', () => { show(+d.dataset.i); start(); }));
    start();
  }

  // Inclinación suave de la moneda de una serie al mover el mouse.
  const tilt = mu.querySelector('.tilt');
  if (tilt && window.matchMedia('(hover: hover)').matches) {
    const box = tilt.parentElement;
    box.addEventListener('mousemove', (e) => {
      const r = box.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
      tilt.style.transform = `perspective(900px) rotateY(${x * 22}deg) rotateX(${-y * 22}deg)`;
    });
    box.addEventListener('mouseleave', () => { tilt.style.transform = ''; });
  }

  // Moneda de una serie con las dos caras: se levanta y se da vuelta en 3D,
  // sola cada tanto o al hacer click (mismo giro que la prensa del inicio).
  const motion = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  // Prepara una moneda .sflip: canto en capas y una función que la da vuelta.
  const flipper = (el, onDone) => {
    const N = 16;
    for (let i = 0; i < N; i++) {
      const e = document.createElement('span'); e.className = 'edge';
      e.style.transform = `translateZ(calc(var(--thick) * ${(i / (N - 1) * .94 - .47).toFixed(3)}))`;
      el.prepend(e);
    }
    let ang = 0, busy = false;
    return () => {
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
      ], { duration: 2400, easing: 'cubic-bezier(0.45, 0, 0.2, 1)' }).finished.then(done);
    };
  };

  // Moneda de una serie con las dos caras: se da vuelta sola cada tanto o al hacer click.
  const sflip = document.getElementById('sflip');
  if (sflip) {
    let timer = null;
    const auto = () => { if (document.visibilityState === 'visible') turn(); else timer = setTimeout(auto, 4200); };
    const turn = flipper(sflip, () => { timer = setTimeout(auto, 4200); });
    sflip.parentElement.addEventListener('click', () => { clearTimeout(timer); turn(); });
    if (motion) timer = setTimeout(auto, 2500);
  }

  // Carrusel de piezas destacadas: avanza solo (pausa al pasar el mouse o leer),
  // con miniaturas, flechas, teclado y deslizar.
  const car = document.getElementById('pzCar');
  if (car) {
    const DUR = 14000;
    const track = car.querySelector('#pzTrack');
    const slides = [...track.querySelectorAll('.pz-slide')];
    const tabs = [...car.querySelectorAll('.pz-tab')];
    const bar = car.querySelector('#pzBar'), play = car.querySelector('#pzPlay');
    const turns = slides.map((sl) => {
      const turn = flipper(sl.querySelector('.sflip'));
      sl.querySelector('.pz-coin').addEventListener('click', () => { hold(); turn(); });
      return turn;
    });
    let cur = -1, t = 0, flipped = false, stopped = !motion, hovering = false, visible = false, holdUntil = 0, last = 0;
    const mark = (i) => {
      if (i === cur) return; cur = i; t = 0; flipped = false;
      slides.forEach((sl, k) => { sl.classList.toggle('on', k === i); sl.toggleAttribute('inert', k !== i); });
      slides[i].querySelector('.pz-copy').scrollTop = 0;
      tabs.forEach((tb, k) => { tb.classList.toggle('on', k === i); tb.setAttribute('aria-selected', k === i); });
      const row = tabs[i].parentElement;
      row.scrollTo({ left: tabs[i].offsetLeft - row.offsetLeft - (row.clientWidth - tabs[i].offsetWidth) / 2, behavior: motion ? 'smooth' : 'auto' });
      car.querySelector('#pzNum').textContent = String(i + 1).padStart(2, '0');
    };
    let auto = 0;  // mientras el carrusel se desliza por código, el scroll no cambia la pieza
    const go = (i) => {
      i = (i + slides.length) % slides.length;
      clearTimeout(auto); auto = setTimeout(() => { auto = 0; }, 900);
      track.scrollTo({ left: slides[i].offsetLeft - slides[0].offsetLeft, behavior: motion ? 'smooth' : 'auto' });
      mark(i);
    };
    const hold = () => { holdUntil = performance.now() + 10000; };
    const setPlay = () => {
      play.textContent = stopped ? '▶' : '❚❚';
      play.setAttribute('aria-label', stopped ? 'Reproducir' : 'Pausar');
      play.setAttribute('aria-pressed', stopped);
    };
    const tick = (now) => {
      const dt = last ? Math.min(now - last, 100) : 0; last = now;
      const paused = stopped || hovering || !visible || document.visibilityState !== 'visible' || now < holdUntil;
      if (!paused) {
        t += dt;
        if (!flipped && t > DUR * .4) { flipped = true; turns[cur](); }
        if (t >= DUR) go(cur + 1);
      }
      bar.style.width = `${Math.min(t / DUR, 1) * 100}%`;
      requestAnimationFrame(tick);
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
    play.addEventListener('click', () => { stopped = !stopped; holdUntil = 0; setPlay(); });
    car.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight') { e.preventDefault(); go(cur + 1); }
      else if (e.key === 'ArrowLeft') { e.preventDefault(); go(cur - 1); }
    });
    track.addEventListener('mouseenter', () => { hovering = true; });
    track.addEventListener('mouseleave', () => { hovering = false; });
    track.addEventListener('touchstart', hold, { passive: true });
    slides.forEach((sl) => sl.querySelector('.pz-copy').addEventListener('wheel', hold, { passive: true }));
    new IntersectionObserver(([e]) => { visible = e.intersectionRatio > .5; }, { threshold: [0, .5, 1] }).observe(track);
    // arrastrar con el mouse
    let dx = null, sx = 0;
    track.addEventListener('pointerdown', (e) => { if (e.pointerType === 'mouse' && !e.target.closest('button, .pz-copy')) { dx = e.clientX; sx = track.scrollLeft; track.style.scrollSnapType = 'none'; } });
    window.addEventListener('pointermove', (e) => { if (dx !== null) track.scrollLeft = sx - (e.clientX - dx); });
    window.addEventListener('pointerup', (e) => {
      if (dx === null) return;
      const d = e.clientX - dx; dx = null; track.style.scrollSnapType = '';
      go(Math.abs(d) > 60 ? cur + (d < 0 ? 1 : -1) : cur);
    });
    mark(0); setPlay();
    requestAnimationFrame(tick);
  }

  // Glosario: filtra y resalta lo buscado.
  const q = document.getElementById('glosQ');
  if (q) {
    const terms = [...mu.querySelectorAll('#glos .term')].map((el) => ({
      el, dt: el.querySelector('dt'), dd: el.querySelector('dd'),
      t: el.querySelector('dt').textContent, d: el.querySelector('dd').textContent,
    }));
    const empty = document.getElementById('glosEmpty');
    const norm = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
    const esc = (s) => s.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
    const mark = (txt, n) => {
      if (!n) return esc(txt);
      const i = norm(txt).indexOf(n);
      return i < 0 ? esc(txt) : esc(txt.slice(0, i)) + '<mark>' + esc(txt.slice(i, i + n.length)) + '</mark>' + esc(txt.slice(i + n.length));
    };
    q.addEventListener('input', () => {
      const n = norm(q.value.trim());
      let vis = 0;
      terms.forEach((x) => {
        const ok = !n || norm(x.t).includes(n) || norm(x.d).includes(n);
        x.el.hidden = !ok;
        if (ok) { vis++; x.el.classList.add('in'); x.dt.innerHTML = mark(x.t, n); x.dd.innerHTML = mark(x.d, n); }
      });
      empty.hidden = vis > 0;
    });
  }
})();
