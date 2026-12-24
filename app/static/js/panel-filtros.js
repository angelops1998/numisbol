/* Panel de filtros en el celular: ocupa toda la pantalla y se cierra con ✕, con «Ver N
   resultados», deslizándolo a la izquierda, con Escape o con el botón «atrás». En
   pantallas anchas es una barra fija y el botón que lo abre ni se ve. */
(function () {
    'use strict';
    var btn   = document.getElementById('filtersToggle');
    var panel = document.getElementById('filtersPanel');
    var fondo = document.getElementById('filtersBackdrop');
    if (!btn || !panel) return;
    var soltar = null;

    function abrir() {
        panel.classList.add('filters-panel--open');
        if (fondo) fondo.classList.add('filters-backdrop--open');
        btn.setAttribute('aria-expanded', 'true');
        document.documentElement.classList.add('sin-scroll');
        soltar = window.alVolver(cerrar);
    }
    function cerrar() {
        if (!panel.classList.contains('filters-panel--open')) return;
        panel.classList.remove('filters-panel--open');
        if (fondo) fondo.classList.remove('filters-backdrop--open');
        btn.setAttribute('aria-expanded', 'false');
        document.documentElement.classList.remove('sin-scroll');
        document.querySelectorAll('.searchable-select.open').forEach(function (s) { s.classList.remove('open'); });
        if (soltar) { soltar(); soltar = null; }
    }

    btn.addEventListener('click', abrir);
    ['filtersClose', 'filtrosVer'].forEach(function (id) {
        var b = document.getElementById(id);
        if (b) b.addEventListener('click', cerrar);
    });
    if (fondo) fondo.addEventListener('click', cerrar);
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') cerrar(); });
    window.matchMedia('(min-width: 901px)').addEventListener('change', cerrar);

    var x0 = null, y0 = 0;
    panel.addEventListener('touchstart', function (e) {
        x0 = e.touches.length === 1 ? e.touches[0].clientX : null;
        y0 = e.touches[0].clientY;
    }, { passive: true });
    panel.addEventListener('touchend', function (e) {
        if (x0 === null) return;
        var dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
        x0 = null;
        if (dx < -80 && Math.abs(dy) < Math.abs(dx) / 2) cerrar();
    }, { passive: true });
})();
