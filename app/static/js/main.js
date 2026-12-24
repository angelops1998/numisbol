// Toggle contraseña visible/oculta
document.querySelectorAll('.toggle-password').forEach(btn => {
    btn.addEventListener('click', () => {
        const input = document.getElementById(btn.dataset.target);
        if (!input) return;
        const visible = input.type === 'password';
        input.type = visible ? 'text' : 'password';
        btn.textContent = visible ? '🙈' : '👁';
        btn.classList.toggle('is-on', visible);
        btn.setAttribute('aria-pressed', visible);
    });
    btn.setAttribute('aria-label', 'Mostrar u ocultar la contraseña');
});

// Primer campo listo para escribir, solo con mouse: en el celular el teclado taparía media página
if (matchMedia('(hover: hover) and (pointer: fine)').matches) document.querySelector('[data-foco]')?.focus({ preventScroll: true });

// Botón «atrás» del celular: cierra lo que está abierto encima (menú, foto, filtros) en
// vez de salir de la página. Devuelve la función para soltarlo si se cierra de otra forma.
window.alVolver = function (cerrar) {
    if (!('CloseWatcher' in window)) return () => {};
    const w = new CloseWatcher();
    w.onclose = cerrar;
    return () => { w.onclose = null; w.destroy(); };
};

// Ventanas (<dialog class="modal">): [data-abrir="id"] las abre; [data-cerrar] o tocar
// afuera las cierra. Escape y el botón «atrás» ya los maneja el navegador.
document.addEventListener('click', e => {
    const abre = e.target.closest('[data-abrir]');
    if (abre) { document.getElementById(abre.dataset.abrir).showModal(); return; }
    const modal = e.target.closest('dialog.modal');
    if (modal && (e.target === modal || e.target.closest('[data-cerrar]'))) modal.close();
});

// Menú móvil
const navToggle  = document.getElementById('navToggle');
const navLinks   = document.querySelector('.nav-links');
const navOverlay = document.getElementById('navOverlay');
let soltarNav = () => {};

function setNav(abierto) {
    soltarNav();
    soltarNav = abierto ? window.alVolver(() => setNav(false)) : () => {};
    navLinks.classList.toggle('open', abierto);
    navOverlay?.classList.toggle('open', abierto);
    navToggle.setAttribute('aria-expanded', abierto);
    navToggle.setAttribute('aria-label', abierto ? 'Cerrar menú' : 'Menú');
    navToggle.textContent = abierto ? '✕' : '☰';
    // Con el menú abierto la página de atrás no se mueve
    document.documentElement.classList.toggle('nav-abierto', abierto);
}

if (navToggle && navLinks) {
    const cerrar = () => { if (navLinks.classList.contains('open')) setNav(false); };
    navToggle.addEventListener('click', () => setNav(!navLinks.classList.contains('open')));
    navOverlay?.addEventListener('click', cerrar);
    document.addEventListener('keydown', e => { if (e.key === 'Escape') cerrar(); });
    // Al volver con «atrás» la página se muestra como quedó: que no quede el menú abierto
    window.addEventListener('pageshow', e => { if (e.persisted) cerrar(); });
    window.matchMedia('(min-width: 1081px)').addEventListener?.('change', cerrar);
}

// Dropdown de usuario — abre/cierra con click
const navUser = document.querySelector('.nav-user');
if (navUser) {
    const nombre = navUser.querySelector('.nav-username');
    nombre.addEventListener('click', (e) => {
        e.stopPropagation();
        navUser.classList.toggle('open');
    });
    nombre.addEventListener('keydown', (e) => {
        if (e.key !== 'Enter' && e.key !== ' ') return;
        e.preventDefault();
        navUser.classList.toggle('open');
    });
    // Cierra al hacer click en cualquier otro lado
    document.addEventListener('click', () => {
        navUser.classList.remove('open');
    });
    // Evita que clicks dentro del dropdown lo cierren
    navUser.querySelector('.nav-dropdown').addEventListener('click', (e) => {
        e.stopPropagation();
    });
}

// Auto-cerrar flash messages
document.querySelectorAll('.flash').forEach(el => {
    setTimeout(() => {
        el.style.transition = 'opacity .4s';
        el.style.opacity = '0';
        setTimeout(() => el.remove(), 400);
    }, 4000);
});

// Menú: se compacta y toma fondo al bajar
const navbar = document.querySelector('.navbar');
if (navbar) {
    const onScrollNav = () => navbar.classList.toggle('scrolled', window.scrollY > 12);
    window.addEventListener('scroll', onScrollNav, { passive: true });
    onScrollNav();
}

// ── Un envío por vez ─────────────────────────────────────────
// Con internet lento, tocar dos veces «Guardar» cargaba la moneda o el comentario
// dos veces. Va al final de la burbuja: si un confirm() dijo que no, no hace nada.
document.addEventListener('submit', (e) => {
    const form = e.target;
    if (e.defaultPrevented || (form.getAttribute('method') || 'get').toLowerCase() !== 'post') return;
    if (form.dataset.enviando) { e.preventDefault(); return; }
    form.dataset.enviando = '1';
    const btn = e.submitter || form.querySelector('[type=submit]');
    btn?.classList.add('btn-enviando');
    btn?.setAttribute('aria-busy', 'true');
    if (form.fotosPendientes) {   // las fotos todavía se están achicando (js/fotos.js)
        e.preventDefault();
        form.fotosPendientes.then(() => { liberarForm(form); btn ? btn.click() : form.submit(); });
        return;
    }
    // Si la red se cortó, dejar probar de nuevo
    setTimeout(() => liberarForm(form), 30000);
});
function liberarForm(form) {
    delete form.dataset.enviando;
    form.querySelectorAll('.btn-enviando').forEach(b => { b.classList.remove('btn-enviando'); b.removeAttribute('aria-busy'); });
}
window.addEventListener('pageshow', (e) => {
    if (e.persisted) document.querySelectorAll('form[data-enviando]').forEach(liberarForm);
});
