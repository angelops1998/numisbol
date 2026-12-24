/* Fotos de una pieza (colección, monedas públicas, mercado): se pasan deslizando con el
   dedo, con las flechas o los puntos, y al tocarlas se abren en el visor con zoom.
   data-auto="3500" en #coinCarousel las va alternando solas. Necesita js/lightbox-zoom.js. */
(function () {
    'use strict';
    const car   = document.getElementById('coinCarousel');
    const track = document.getElementById('coinCarouselTrack');
    if (!car || !track) return;
    const slides = Array.from(track.children);
    const puntos = Array.from(car.querySelectorAll('.coin-car-dot'));
    const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const PAUSA  = 9000;   // si alguien la tocó, tiene tiempo de mirarla antes de que vuelva a cambiar
    let cur = 0, pausa = 0, visible = true;

    function ir(i, suave = true) {
        i = (i + slides.length) % slides.length;
        track.scrollTo({ left: i * track.clientWidth, behavior: suave && !quieto ? 'smooth' : 'instant' });
    }
    track.addEventListener('scroll', () => {
        const i = Math.round(track.scrollLeft / track.clientWidth);
        if (i === cur || !slides[i]) return;
        cur = i;
        puntos.forEach((p, k) => { p.classList.toggle('coin-car-dot-active', k === i); p.setAttribute('aria-current', k === i); });
    }, { passive: true });

    const esperar = () => { pausa = Date.now() + PAUSA; };
    ['pointerdown', 'keydown'].forEach((t) => car.addEventListener(t, esperar));
    document.getElementById('coinCarPrev')?.addEventListener('click', () => ir(cur - 1));
    document.getElementById('coinCarNext')?.addEventListener('click', () => ir(cur + 1));
    puntos.forEach((p, k) => p.addEventListener('click', () => ir(k)));

    const visor = window.initLightboxZoom({
        triggers: '.coin-carousel-slide',
        onOpen:  (i) => ir(i, false),
        onClose: esperar
    });

    const cada = +car.dataset.auto || 0;
    if (!cada || slides.length < 2 || quieto) return;
    if ('IntersectionObserver' in window) new IntersectionObserver((es) => { visible = es[0].isIntersecting; }).observe(car);
    setInterval(() => {
        if (visible && !document.hidden && Date.now() > pausa && !(visor && visor.isOpen())) ir(cur + 1);
    }, cada);
})();
