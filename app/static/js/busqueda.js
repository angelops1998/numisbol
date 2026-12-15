/* Búsqueda por palabras, igual en todos los buscadores del sitio (ver app/busqueda.py).
   Sin tildes ni mayúsculas; cada palabra tiene que estar en el texto, por principio
   de palabra y sin importar singular/plural ("soles" encuentra "2 SOL"). Los números
   van enteros ("8" no encuentra "1834"). Si no aparece nada, se perdona una letra. */
(function () {
    'use strict';
    var TILDES = new RegExp('[\\u0300-\\u036f]', 'g');
    var NUMEROS = { un: '1', uno: '1', una: '1', medio: '1/2', media: '1/2', cuarto: '1/4', dos: '2',
        tres: '3', cuatro: '4', cinco: '5', ocho: '8', diez: '10', veinte: '20', cincuenta: '50', cien: '100', mil: '1000' };
    var SINONIMOS = { ctvs: 'centavo', ctv: 'centavo', cvs: 'centavo', cts: 'centavo', cent: 'centavo',
        bs: 'boliviano', bob: 'boliviano', pts: 'potosi', ptsi: 'potosi' };

    function norm(s) { return (s || '').normalize('NFD').replace(TILDES, '').toLowerCase(); }

    // "1/2 SOL" → ["1/2","sol"]; "1.69g" queda entera.
    function palabras(s) {
        return norm(s).split(/[^a-z0-9/.]+/)
            .map(function (w) { return w.replace(/^[/.]+|[/.]+$/g, ''); })
            .filter(function (w) { return /[a-z0-9]/.test(w); });
    }

    function raiz(w) {
        if (!/^[a-z]+$/.test(w)) return w;
        w = SINONIMOS[w] || w;
        if (w.length >= 5 && /[lrnd]es$/.test(w)) return w.slice(0, -2);
        if (w.length >= 4 && w.slice(-1) === 's') return w.slice(0, -1);
        return w;
    }

    function dist(a, b, max) {
        if (Math.abs(a.length - b.length) > max) return max + 1;
        var p2 = null, p = [], i, j;
        for (j = 0; j <= b.length; j++) p.push(j);
        for (i = 1; i <= a.length; i++) {
            var c = [i], min = i;
            for (j = 1; j <= b.length; j++) {
                c[j] = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
                if (p2 && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) c[j] = Math.min(c[j], p2[j - 2] + 1);
                min = Math.min(min, c[j]);
            }
            if (min > max) return max + 1;
            p2 = p; p = c;
        }
        return p[b.length];
    }

    // ¿La palabra t de la búsqueda está entre las palabras ws del texto?
    function coincide(t, ws, aprox) {
        if (/^[0-9]/.test(t)) return ws.indexOf(t) !== -1;
        var r = raiz(t), n = NUMEROS[t];
        if (n && ws.indexOf(n) !== -1) return true;
        if (ws.some(function (w) { return w.indexOf(t) === 0 || w.indexOf(r) === 0 || (w.length >= 3 && t.indexOf(w) === 0); })) return true;
        if (!aprox || t.length < 4) return false;
        var max = t.length >= 8 ? 2 : 1;
        return ws.some(function (w) {
            return w.length >= 4 && /^[a-z]/.test(w) &&
                (dist(t, w, max) <= max || (w.length > t.length && dist(t, w.slice(0, t.length), max) <= max));
        });
    }

    // Filtra elementos: textoDe(el) da su texto; extra(el) un filtro más (opcional).
    // Devuelve { visibles, aprox, tokens }.
    function filtrar(q, elementos, textoDe, extra) {
        var tokens = palabras(q);
        var idx = elementos.map(function (el) { return palabras(textoDe(el)); });
        function pasada(aprox) {
            var n = 0;
            elementos.forEach(function (el, i) {
                var ok = (!extra || extra(el)) && tokens.every(function (t) { return coincide(t, idx[i], aprox); });
                el.hidden = !ok;
                if (ok) n++;
            });
            return n;
        }
        var aprox = false, vis = pasada(false);
        if (!vis && tokens.length) { aprox = true; vis = pasada(true); }
        return { visibles: vis, aprox: aprox, tokens: tokens };
    }

    // HTML del texto con las palabras buscadas marcadas.
    function resaltar(texto, tokens, aprox) {
        var esc = function (s) { return s.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
        if (!tokens.length) return esc(texto);
        return texto.split(/([^A-Za-zÀ-ÿ0-9/.]+)/).map(function (p) {
            var w = palabras(p);
            return w.length === 1 && tokens.some(function (t) { return coincide(t, w, aprox); }) ? '<mark>' + esc(p) + '</mark>' : esc(p);
        }).join('');
    }

    window.Busqueda = { norm: norm, palabras: palabras, raiz: raiz, coincide: coincide, filtrar: filtrar, resaltar: resaltar };
})();
