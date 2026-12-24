/* Shared searchable-select: bottom sheet (touch) + scroll-on-open (desktop) */
(function () {
    'use strict';

    function norm(s) { return s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase(); }
    function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
    /* (pointer: coarse): algunos Samsung dicen que tienen hover aunque se usen con el dedo */
    function isTouch() { return window.matchMedia('(hover: none), (pointer: coarse)').matches; }
    window.esTactil = isTouch;

    /* ── Singleton bottom sheet ─────────────────────────────── */
    var ssBackdrop = document.createElement('div');
    ssBackdrop.className = 'ss-backdrop';
    var ssSheet = document.createElement('div');
    ssSheet.className = 'ss-sheet';
    ssSheet.innerHTML =
        '<div class="ss-sheet-handle"></div>' +
        '<div class="ss-sheet-header">' +
            '<span class="ss-sheet-title"></span>' +
            '<button type="button" class="ss-sheet-close" aria-label="Cerrar">✕</button>' +
        '</div>' +
        '<div class="ss-sheet-search-wrap">' +
            '<input type="text" class="ss-sheet-search" placeholder="Buscar…">' +
        '</div>' +
        '<ul class="ss-sheet-list"></ul>';
    document.body.appendChild(ssBackdrop);
    document.body.appendChild(ssSheet);

    ssSheet.setAttribute('role', 'dialog');
    ssSheet.setAttribute('aria-modal', 'true');

    var _activeSS = null;
    var _savedScrollY = 0;
    var _soltar = null;      // libera el botón «atrás» (window.alVolver, main.js)

    /* ── Keyboard-aware height ──────────────────────────────── */
    function onViewportResize() {
        if (!ssSheet.classList.contains('ss-active')) return;
        var vv = window.visualViewport;
        if (!vv) return;
        var keyboardHeight = window.innerHeight - vv.height - vv.offsetTop;
        if (keyboardHeight > 50) {
            ssSheet.style.bottom = keyboardHeight + 'px';
            ssSheet.style.maxHeight = (vv.height - 16) + 'px';
        } else {
            ssSheet.style.bottom = '0';
            ssSheet.style.maxHeight = '';
        }
    }
    if (window.visualViewport) {
        window.visualViewport.addEventListener('resize', onViewportResize);
        window.visualViewport.addEventListener('scroll', onViewportResize);
    }

    function lockBodyScroll() {
        _savedScrollY = window.scrollY;
        document.body.style.top = -_savedScrollY + 'px';
        document.body.style.position = 'fixed';
        document.body.style.width = '100%';
        document.body.style.overflow = 'hidden';
    }
    function unlockBodyScroll() {
        document.body.style.position = '';
        document.body.style.top = '';
        document.body.style.width = '';
        document.body.style.overflow = '';
        window.scrollTo({ top: _savedScrollY, behavior: 'instant' });
    }

    function navHeight() {
        var el = document.querySelector('nav, header, .navbar');
        return el ? el.offsetHeight : 0;
    }
    /* Después de elegir, el campo queda a la vista; si ya se veía, la página no se mueve */
    function scrollToAnchor(ss) {
        requestAnimationFrame(function () {
            var anchor = ss.closest('.form-group, .filter-group') || ss;
            var r = anchor.getBoundingClientRect();
            if (r.top >= navHeight() && r.bottom <= window.innerHeight) return;
            if (ss.closest('.filters-panel--open')) return;   // está dentro del panel, no de la página
            var top = anchor.getBoundingClientRect().top + window.scrollY - navHeight() - 16;
            window.scrollTo({ top: top, behavior: 'smooth' });
        });
    }

    /* ── Open sheet ─────────────────────────────────────────── */
    function openSheet(ss, label, freeTextFields) {
        _activeSS = ss;
        var hidden = ss.querySelector('input[type=hidden]');
        var fieldName = ss.dataset.name;
        var allowFree = (freeTextFields || []).indexOf(fieldName) !== -1;
        var curVal = hidden ? hidden.value : '';

        ssSheet.querySelector('.ss-sheet-title').textContent = label || 'Seleccionar';

        /* Replace search input to clear old listeners */
        var oldSearch = ssSheet.querySelector('.ss-sheet-search');
        var sheetSearch = oldSearch.cloneNode(true);
        oldSearch.replaceWith(sheetSearch);
        var sheetList = ssSheet.querySelector('.ss-sheet-list');
        sheetSearch.value = '';
        sheetSearch.placeholder = allowFree ? 'Buscar o escribir otro…' : 'Buscar…';
        sheetList.innerHTML = '';
        /* Con pocas opciones se ven todas: el buscador solo estorba */
        ssSheet.querySelector('.ss-sheet-search-wrap').hidden = !allowFree && ss.querySelectorAll('.ss-option').length <= 8;

        /* Empty-state */
        var emptyMsg = document.createElement('li');
        emptyMsg.className = 'ss-sheet-empty ss-sheet-hidden';
        emptyMsg.textContent = 'Sin resultados';

        /* Build items */
        ss.querySelectorAll('.ss-option, .ss-group').forEach(function (node) {
            if (node.classList.contains('ss-group')) {
                var li = document.createElement('li');
                li.className = 'ss-sheet-group';
                li.dataset.ssGroup = '1';
                li.textContent = node.textContent;
                sheetList.appendChild(li);
                return;
            }
            if (node.classList.contains('ss-custom-opt')) return;
            var li = document.createElement('li');
            var sel = node.dataset.value === curVal;
            li.className = 'ss-sheet-option' + (sel ? ' ss-sheet-selected' : '');
            li.dataset.value = node.dataset.value;
            li.dataset.label = node.textContent.trim();
            li.innerHTML = '<span class="ss-sheet-check">✓</span>';
            li.appendChild(document.createTextNode(node.textContent.trim()));
            li.addEventListener('click', function () { selectSheetOption(li.dataset.value, li.dataset.label); });
            sheetList.appendChild(li);
        });

        /* Free-text custom option */
        var sheetCustom = null;
        if (allowFree) {
            sheetCustom = document.createElement('li');
            sheetCustom.className = 'ss-sheet-option ss-sheet-custom ss-sheet-hidden';
            sheetCustom.innerHTML = '<span class="ss-sheet-check">✓</span><em></em>';
            sheetCustom.addEventListener('click', function () {
                var val = sheetSearch.value.trim();
                if (!val) return;
                selectSheetOption(val, val);
            });
            sheetList.appendChild(sheetCustom);
        }
        sheetList.appendChild(emptyMsg);

        /* Filter logic */
        function filterOptions() {
            var term = norm(sheetSearch.value.trim());
            var raw = sheetSearch.value.trim();
            sheetList.querySelectorAll('.ss-sheet-option:not(.ss-sheet-custom)').forEach(function (li) {
                li.classList.toggle('ss-sheet-hidden', term !== '' && !norm(li.dataset.label).includes(term));
            });
            sheetList.querySelectorAll('.ss-sheet-group').forEach(function (grp) {
                var next = grp.nextElementSibling;
                var allHidden = true;
                while (next && !next.dataset.ssGroup) {
                    if (!next.classList.contains('ss-sheet-hidden') &&
                        !next.classList.contains('ss-sheet-custom') &&
                        !next.classList.contains('ss-sheet-empty')) {
                        allHidden = false; break;
                    }
                    next = next.nextElementSibling;
                }
                grp.classList.toggle('ss-sheet-hidden', allHidden);
            });
            if (sheetCustom) {
                var hasExact = Array.prototype.some.call(
                    sheetList.querySelectorAll('.ss-sheet-option:not(.ss-sheet-custom)'),
                    function (li) { return norm(li.dataset.value) === term; }
                );
                if (raw && !hasExact) {
                    sheetCustom.querySelector('em').textContent = 'Usar «' + raw + '»';
                    sheetCustom.classList.remove('ss-sheet-hidden');
                } else {
                    sheetCustom.classList.add('ss-sheet-hidden');
                }
            }
            var anyVisible = Array.prototype.some.call(
                sheetList.querySelectorAll('.ss-sheet-option:not(.ss-sheet-custom)'),
                function (li) { return !li.classList.contains('ss-sheet-hidden'); }
            );
            var customVisible = sheetCustom && !sheetCustom.classList.contains('ss-sheet-hidden');
            emptyMsg.classList.toggle('ss-sheet-hidden', anyVisible || customVisible);
        }
        sheetSearch.addEventListener('input', filterOptions);

        mostrarHoja();
        /* La opción elegida ya aparece centrada, sin que la lista salte después */
        var sel = sheetList.querySelector('.ss-sheet-selected');
        sheetList.scrollTop = sel ? sel.offsetTop - sheetList.offsetTop - (sheetList.clientHeight - sel.offsetHeight) / 2 : 0;
    }

    function mostrarHoja() {
        lockBodyScroll();
        ssSheet.style.bottom = '0';
        ssSheet.style.maxHeight = '';
        ssSheet.style.transform = '';
        ssBackdrop.classList.add('ss-active');
        void ssSheet.offsetHeight;             // que la animación arranque desde abajo…
        ssSheet.classList.add('ss-active');    // …y visible ya: en iPhone el foco sube el teclado solo dentro del toque
        _soltar = window.alVolver ? window.alVolver(closeSheet) : null;
    }

    function selectSheetOption(val, label) {
        if (!_activeSS) return;
        var ss = _activeSS;
        var hidden = ss.querySelector('input[type=hidden]');
        var valueEl = ss.querySelector('.ss-value');
        ss.querySelectorAll('.ss-option').forEach(function (o) { o.classList.remove('ss-selected'); });
        var match = ss.querySelector('.ss-option[data-value="' + CSS.escape(val) + '"]');
        if (match) match.classList.add('ss-selected');
        if (hidden) { hidden.value = val; hidden.dispatchEvent(new Event('change', { bubbles: true })); }
        valueEl.textContent = label;
        valueEl.classList.remove('placeholder');
        closeSheet();
        scrollToAnchor(ss);
    }

    function closeSheet() {
        if (!ssSheet.classList.contains('ss-active') && !ssBackdrop.classList.contains('ss-active')) return;
        if (_soltar) { _soltar(); _soltar = null; }
        if (document.activeElement && ssSheet.contains(document.activeElement)) document.activeElement.blur();   // baja el teclado
        ssSheet.style.transform = '';
        ssSheet.classList.remove('ss-active');
        ssBackdrop.classList.remove('ss-active');
        ssSheet.style.bottom = '0';
        ssSheet.style.maxHeight = '';
        _activeSS = null;
        unlockBodyScroll();
    }

    ssSheet.querySelector('.ss-sheet-close').addEventListener('click', closeSheet);
    ssBackdrop.addEventListener('click', closeSheet);
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeSheet(); });

    /* Arrastrar hacia abajo desde el encabezado también la cierra */
    var _y0 = null, _dy = 0;
    function agarre(e) { return e.target.closest('.ss-sheet-handle, .ss-sheet-header') && !e.target.closest('button'); }
    ssSheet.addEventListener('touchstart', function (e) {
        _y0 = agarre(e) ? e.touches[0].clientY : null; _dy = 0;
        if (_y0 !== null) ssSheet.style.transition = 'none';
    }, { passive: true });
    ssSheet.addEventListener('touchmove', function (e) {
        if (_y0 === null) return;
        if (e.cancelable) e.preventDefault();
        _dy = Math.max(0, e.touches[0].clientY - _y0);
        ssSheet.style.transform = 'translateY(' + _dy + 'px)';
    }, { passive: false });
    ['touchend', 'touchcancel'].forEach(function (t) {
        ssSheet.addEventListener(t, function () {
            if (_y0 === null) return;
            _y0 = null; ssSheet.style.transition = '';
            if (_dy > 90) closeSheet(); else ssSheet.style.transform = '';
        });
    });

    /* ── Public API ─────────────────────────────────────────── */
    window.initSearchableSelects = function (opts) {
        opts = opts || {};
        var freeTextFields = opts.freeTextFields || [];
        var scope = opts.container || document;

        scope.querySelectorAll('.searchable-select').forEach(function (ss) {
            var display = ss.querySelector('.ss-display');
            var valueEl = ss.querySelector('.ss-value');
            var search = ss.querySelector('.ss-search');
            var options = ss.querySelectorAll('.ss-option');
            var hidden = ss.querySelector('input[type=hidden]');
            var list = ss.querySelector('.ss-list');
            var fieldName = ss.dataset.name;
            var allowFree = freeTextFields.indexOf(fieldName) !== -1;

            if (!display) return;

            /* Desktop-only free-text "Usar «...»" injected into the dropdown */
            var customOpt = null;
            if (allowFree && list) {
                customOpt = document.createElement('li');
                customOpt.className = 'ss-option ss-custom-opt ss-hidden';
                list.appendChild(customOpt);
                customOpt.addEventListener('click', function (e) {
                    e.stopPropagation();
                    var val = search ? search.value.trim() : '';
                    if (!val) return;
                    options.forEach(function (o) { o.classList.remove('ss-selected'); });
                    customOpt.classList.add('ss-selected');
                    if (hidden) { hidden.value = val; hidden.dispatchEvent(new Event('change', { bubbles: true })); }
                    valueEl.textContent = val;
                    valueEl.classList.remove('placeholder');
                    ss.classList.remove('open');
                });
            }

            display.setAttribute('role', 'button');
            display.addEventListener('keydown', function (e) {
                if (e.key === 'Enter' || e.key === ' ' || e.key === 'ArrowDown') { e.preventDefault(); display.click(); }
                else if (e.key === 'Escape') ss.classList.remove('open');
            });
            if (search) search.addEventListener('keydown', function (e) {
                if (e.key === 'Escape') { ss.classList.remove('open'); display.focus(); }
                if (e.key !== 'Enter') return;   // Enter elige la primera que coincide (y no envía el formulario)
                e.preventDefault();
                var li = ss.querySelector('.ss-option:not(.ss-hidden)');
                if (li) { li.click(); display.focus(); }
            });
            display.addEventListener('click', function (e) {
                e.stopPropagation();
                if (isTouch()) {
                    var groupEl = ss.closest('.form-group, .filter-group');
                    var labelEl = groupEl ? groupEl.querySelector('label') : null;
                    var label = labelEl ? labelEl.textContent.replace(/\s*\*\s*$/, '').trim() : '';
                    openSheet(ss, label, freeTextFields);
                    return;
                }
                var wasOpen = ss.classList.contains('open');
                document.querySelectorAll('.searchable-select').forEach(function (s) { s.classList.remove('open'); });
                if (!wasOpen) {
                    ss.classList.add('open');
                    /* La lista es más ancha que un campo angosto: si se sale de la
                       pantalla por la derecha, se alinea al borde derecho del campo. */
                    var dd = ss.querySelector('.ss-dropdown');
                    if (dd) {
                        dd.classList.remove('ss-dropdown--der');
                        if (dd.getBoundingClientRect().right > document.documentElement.clientWidth - 8)
                            dd.classList.add('ss-dropdown--der');
                    }
                    if (search) {
                        search.value = '';
                        setTimeout(function () { search.focus(); }, 50);
                    }
                    options.forEach(function (o) { o.classList.remove('ss-hidden'); });
                    if (customOpt) customOpt.classList.add('ss-hidden');
                    /* Scroll so dropdown is fully visible */
                    requestAnimationFrame(function () {
                        var dropdown = ss.querySelector('.ss-dropdown');
                        if (!dropdown) return;
                        var rect = dropdown.getBoundingClientRect();
                        if (rect.bottom > window.innerHeight - 8) {
                            var anchor = ss.closest('.form-group, .filter-group') || ss;
                            var top = anchor.getBoundingClientRect().top + window.scrollY - navHeight() - 16;
                            window.scrollTo({ top: top, behavior: 'smooth' });
                        }
                    });
                }
            });

            if (search) {
                search.addEventListener('input', function () {
                    var term = norm(this.value.trim());
                    var raw = this.value.trim();
                    options.forEach(function (opt) {
                        opt.classList.toggle('ss-hidden', !norm(opt.textContent).includes(term));
                    });
                    ss.querySelectorAll('.ss-group').forEach(function (group) {
                        var next = group.nextElementSibling;
                        var allHidden = true;
                        while (next && !next.classList.contains('ss-group')) {
                            if (!next.classList.contains('ss-hidden') && !next.classList.contains('ss-custom-opt')) {
                                allHidden = false; break;
                            }
                            next = next.nextElementSibling;
                        }
                        group.classList.toggle('ss-hidden', allHidden);
                    });
                    if (customOpt) {
                        var hasExact = Array.prototype.some.call(options, function (o) {
                            return !o.classList.contains('ss-custom-opt') &&
                                o.dataset.value && o.dataset.value.toLowerCase() === term;
                        });
                        if (raw && !hasExact) {
                            customOpt.textContent = 'Usar «' + raw + '»';
                            customOpt.classList.remove('ss-hidden');
                        } else {
                            customOpt.classList.add('ss-hidden');
                        }
                    }
                });
                search.addEventListener('click', function (e) { e.stopPropagation(); });
            }

            options.forEach(function (opt) {
                if (opt === customOpt) return;
                opt.addEventListener('click', function (e) {
                    e.stopPropagation();
                    options.forEach(function (o) { o.classList.remove('ss-selected'); });
                    if (customOpt) customOpt.classList.remove('ss-selected');
                    opt.classList.add('ss-selected');
                    if (hidden) { hidden.value = opt.dataset.value; hidden.dispatchEvent(new Event('change', { bubbles: true })); }
                    valueEl.textContent = opt.textContent.trim();
                    valueEl.classList.remove('placeholder');
                    ss.classList.remove('open');
                });
            });
        });

        /* Close all dropdowns on outside click (register only once) */
        if (!window._ssClickListenerAdded) {
            window._ssClickListenerAdded = true;
            document.addEventListener('click', function () {
                document.querySelectorAll('.searchable-select').forEach(function (s) { s.classList.remove('open'); });
            });
        }
    };

    /* ── Generic search sheet for custom autocompletes (mobile) ─
       opts: {
         title:      string,
         placeholder: string,
         fetchFn:    function(query, callback)  — calls callback(items[])
                     each item: { label, sublabel, onSelect() }
         onClose:    optional function()
       }
    ─────────────────────────────────────────────────────────── */
    window.openSearchSheet = function (opts) {
        var oldSearch = ssSheet.querySelector('.ss-sheet-search');
        var sheetSearch = oldSearch.cloneNode(true);
        oldSearch.replaceWith(sheetSearch);
        var sheetList = ssSheet.querySelector('.ss-sheet-list');
        sheetSearch.value = '';
        sheetSearch.placeholder = opts.placeholder || 'Buscar…';
        sheetList.innerHTML = '';
        ssSheet.querySelector('.ss-sheet-title').textContent = opts.title || 'Buscar';
        ssSheet.querySelector('.ss-sheet-search-wrap').hidden = false;

        var loadingMsg = document.createElement('li');
        loadingMsg.className = 'ss-sheet-empty ss-sheet-hidden';
        loadingMsg.textContent = 'Buscando…';
        var emptyMsg = document.createElement('li');
        emptyMsg.className = 'ss-sheet-empty ss-sheet-hidden';
        emptyMsg.textContent = 'Sin resultados';
        sheetList.appendChild(loadingMsg);
        sheetList.appendChild(emptyMsg);

        var debounce, pedido = 0;
        function buscar() {
            var este = ++pedido;
            opts.fetchFn(sheetSearch.value.trim(), function (items) {
                if (este !== pedido) return;   // llegó tarde: ya se está buscando otra cosa
                loadingMsg.classList.add('ss-sheet-hidden');
                emptyMsg.classList.toggle('ss-sheet-hidden', items.length > 0);
                sheetList.querySelectorAll('.ss-sheet-dyn-item').forEach(function (el) { el.remove(); });
                items.forEach(function (item) {
                    var li = document.createElement('li');
                    li.className = 'ss-sheet-option ss-sheet-dyn-item';
                    li.innerHTML =
                        (item.img ? '<img src="' + esc(item.img) + '" class="ss-sheet-dyn-img" alt="">' :
                                    '<div class="ss-sheet-dyn-img ss-sheet-dyn-img--placeholder">🪙</div>') +
                        '<span class="ss-sheet-dyn-info">' +
                            '<span class="ss-sheet-dyn-label">' + esc(item.label) + '</span>' +
                            (item.sublabel ? '<span class="ss-sheet-dyn-sub">' + esc(item.sublabel) + '</span>' : '') +
                        '</span>';
                    li.addEventListener('click', function () {
                        closeSheet();
                        item.onSelect();
                    });
                    sheetList.insertBefore(li, emptyMsg);
                });
            });
        }
        sheetSearch.addEventListener('input', function () {
            clearTimeout(debounce);
            debounce = setTimeout(buscar, 220);
        });
        loadingMsg.classList.remove('ss-sheet-hidden');
        buscar();   // sin escribir nada ya muestra las últimas

        mostrarHoja();
        sheetSearch.focus({ preventScroll: true });   // se abrió para buscar: el teclado ya listo
    };
})();
