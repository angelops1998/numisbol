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
  const sflip = document.getElementById('sflip');
  if (sflip) {
    const N = 16;
    for (let i = 0; i < N; i++) {
      const e = document.createElement('span'); e.className = 'edge';
      e.style.transform = `translateZ(calc(var(--thick) * ${(i / (N - 1) * .94 - .47).toFixed(3)}))`;
      sflip.prepend(e);
    }
    const motion = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let ang = 0, busy = false, timer = null;
    const turn = () => {
      if (busy) return; busy = true; clearTimeout(timer);
      const from = ang; ang += 180;
      const y = (d) => `rotateY(${from + d}deg)`;
      const done = () => { sflip.style.transform = `rotateY(${ang % 360}deg)`; ang %= 360; busy = false; timer = setTimeout(auto, 4200); };
      if (!motion) { done(); return; }
      sflip.animate([
        { transform: `translate3d(0,0,0) rotateX(0deg) ${y(0)} rotateZ(0deg)` },
        { transform: `translate3d(0,-7%,60px) rotateX(14deg) ${y(70)} rotateZ(-4deg)`, offset: .3 },
        { transform: `translate3d(0,-8%,70px) rotateX(8deg) ${y(130)} rotateZ(3deg)`, offset: .52 },
        { transform: `translate3d(0,1.5%,0) rotateX(-6deg) ${y(188)} rotateZ(0deg)`, offset: .8 },
        { transform: `translate3d(0,-.6%,0) rotateX(2deg) ${y(177)} rotateZ(0deg)`, offset: .91 },
        { transform: `translate3d(0,0,0) rotateX(0deg) ${y(180)} rotateZ(0deg)` }
      ], { duration: 2400, easing: 'cubic-bezier(0.45, 0, 0.2, 1)' }).finished.then(done);
    };
    const auto = () => { if (document.visibilityState === 'visible') turn(); else timer = setTimeout(auto, 4200); };
    sflip.parentElement.addEventListener('click', turn);
    if (motion) timer = setTimeout(auto, 2500);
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
