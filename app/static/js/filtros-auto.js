/* Filtros sin botón "Aplicar": al cambiar un select se busca al toque y al
   escribir, apenas se deja de teclear. Se pide la misma página con los filtros
   nuevos y se cambian solo los resultados, sin recargar (el foco y lo que se
   está escribiendo quedan donde estaban).
   filtrosAuto(form, { zonas: ['.coins-area', '#filtrosCuenta'] }) */
(function () {
    'use strict';

    window.filtrosAuto = function (form, opts) {
        if (!form || !window.fetch || !window.DOMParser) return;
        var zonas = opts.zonas || ['.coins-area'];
        var ctrl = null, timer = null;

        function url() {
            var p = new URLSearchParams();
            new FormData(form).forEach(function (v, k) {
                v = String(v).trim();
                // pais="" es "todos los países" y tiene que viajar (si no, vuelve el de fábrica).
                if (v || k === 'pais') p.set(k, v);
            });
            var qs = p.toString();
            return form.getAttribute('action') + (qs ? '?' + qs : '');
        }

        function buscar() {
            clearTimeout(timer);
            var destino = url();
            if (destino === location.pathname + location.search) return;
            if (ctrl) ctrl.abort();
            ctrl = new AbortController();
            document.body.classList.add('filtrando');
            fetch(destino, { signal: ctrl.signal, headers: { 'X-Filtros': '1' } })
                .then(function (r) { return r.text(); })
                .then(function (html) {
                    var doc = new DOMParser().parseFromString(html, 'text/html');
                    zonas.forEach(function (sel) {
                        var viejo = document.querySelector(sel), nuevo = doc.querySelector(sel);
                        if (viejo && nuevo) viejo.innerHTML = nuevo.innerHTML;
                    });
                    // Opciones que dependen de otros filtros (las denominaciones de un país).
                    form.querySelectorAll('[data-refrescar]').forEach(function (el) {
                        var nuevo = doc.querySelector('[data-refrescar="' + el.dataset.refrescar + '"]');
                        if (!nuevo || nuevo.innerHTML === el._html) return;
                        el.innerHTML = el._html = nuevo.innerHTML;
                        if (window.initSearchableSelects) initSearchableSelects({ container: el });
                    });
                    history.replaceState(null, '', destino);
                    if (opts.alTerminar) opts.alTerminar(doc);
                })
                .catch(function (e) { if (e.name !== 'AbortError') location.href = destino; })
                .then(function () { document.body.classList.remove('filtrando'); });
        }

        form.querySelectorAll('[data-refrescar]').forEach(function (el) { el._html = el.innerHTML; });
        form.addEventListener('submit', function (e) { e.preventDefault(); buscar(); });
        form.addEventListener('change', function (e) {
            if (e.target.matches('.ss-search')) return;   // buscador interno de un select
            buscar();
        });
        form.addEventListener('input', function (e) {
            var t = e.target;
            if (t.matches('.ss-search') || t.type === 'hidden') return;
            clearTimeout(timer);
            // Los años se buscan cuando tienen 4 cifras (o se borran), no a la mitad.
            if (t.type === 'number' && t.value && t.value.length < 4) return;
            timer = setTimeout(buscar, t.type === 'number' ? 500 : 350);
        });
    };
})();
