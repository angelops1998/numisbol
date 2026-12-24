/* Fotos elegidas en un formulario: se achican en el teléfono antes de subirlas. Una
   de 8 MB queda en unos 300 KB, así sube rápido con datos y no choca con el límite
   del servidor. Uso: <input type="file" accept="image/*" data-foto>.
   Al terminar, el input avisa con el evento «foto:lista» (ya tiene los archivos chicos). */
window.Fotos = (function () {
  'use strict';

  const LADO = 1600;              // el servidor tampoco guarda más que esto
  const LIVIANA = 700 * 1024;     // con menos peso y tamaño no hace falta tocarla
  const DIRECTAS = /^image\/(jpeg|png|webp|gif)$/;   // lo que el servidor sabe leer

  /* <img> y no createImageBitmap: con fotos de 50 MP o más el navegador puede
     decodificarla ya achicada en vez de ocupar cientos de MB. Respeta el giro EXIF. */
  function abrir(file) {
    return new Promise((ok, mal) => {
      const im = new Image();
      im.onload = () => (im.naturalWidth ? ok(im) : mal(new Error('vacía')));
      im.onerror = () => mal(new Error('ilegible'));
      im.src = URL.createObjectURL(file);
    });
  }

  function lienzo(im, w, h) {
    const c = document.createElement('canvas');
    c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h));
    const x = c.getContext('2d');
    x.imageSmoothingQuality = 'high';
    x.drawImage(im, 0, 0, c.width, c.height);
    return c;
  }

  const blob = (c, tipo, calidad) => new Promise((ok) => c.toBlob(ok, tipo, calidad));

  function transparente(c) {
    const x = lienzo(c, 64, 64).getContext('2d').getImageData(0, 0, 64, 64).data;
    for (let i = 3; i < x.length; i += 4) if (x[i] < 250) return true;
    return false;
  }

  /* Safari no sabe guardar WebP y devuelve un PNG pesado: ahí las fotos van en JPEG. */
  async function exportar(c, calidad) {
    let b = await blob(c, 'image/webp', calidad);
    if ((!b || b.type !== 'image/webp') && !transparente(c)) b = await blob(c, 'image/jpeg', calidad);
    return b;
  }

  function archivo(b, nombre, sufijo) {
    const ext = { 'image/webp': '.webp', 'image/jpeg': '.jpg' }[b.type] || '.png';
    return new File([b], (nombre || 'foto').replace(/\.[^.]+$/, '') + (sufijo || '') + ext, { type: b.type });
  }

  async function achicar(file, lado) {
    const im = await abrir(file);
    try {
      const w = im.naturalWidth, h = im.naturalHeight;
      const k = Math.min(1, (lado || LADO) / Math.max(w, h));
      const sirve = DIRECTAS.test(file.type);
      if (k === 1 && sirve && file.size <= LIVIANA) return file;
      const b = await exportar(lienzo(im, w * k, h * k), .86);
      if (!b || (sirve && b.size >= file.size)) return file;
      return archivo(b, file.name);
    } finally { URL.revokeObjectURL(im.src); }
  }

  function poner(input, files) {
    const dt = new DataTransfer();
    files.forEach((f) => dt.items.add(f));
    input.files = dt.files;
  }

  /* «Guardar» espera a que las fotos estén listas (lo mira el envío en main.js) */
  function esperar(form, trabajo) {
    if (!form) return trabajo;
    const todo = Promise.all([form.fotosPendientes, trabajo]).catch(() => {});
    form.fotosPendientes = todo;
    todo.then(() => { if (form.fotosPendientes === todo) form.fotosPendientes = null; });
    return trabajo;
  }

  function avisar(input, texto) {
    let p = input._fotoAviso;
    if (!p) {
      if (!texto) return;
      p = input._fotoAviso = document.createElement('p');
      p.className = 'foto-aviso'; p.setAttribute('role', 'alert');
      input.insertAdjacentElement('afterend', p);
    }
    p.textContent = texto || ''; p.hidden = !texto;
  }
  const NO_ABRE = 'No se pudo abrir esa foto. Elegí otra, en JPG o PNG.';

  function preparar(input) {
    let turno = 0;
    input.addEventListener('change', () => {
      const elegidas = Array.from(input.files), mio = ++turno;
      avisar(input, '');
      esperar(input.form, (async () => {
        const listas = [];
        for (const f of elegidas) {   // de a una: varias juntas llenan la memoria del teléfono
          try { listas.push(await achicar(f)); } catch (e) { /* no es una foto que se pueda abrir */ }
          if (mio !== turno) return;
        }
        poner(input, listas);
        const malas = elegidas.length - listas.length;
        if (malas) avisar(input, elegidas.length === 1 ? NO_ABRE : malas + (malas === 1 ? ' foto no se pudo abrir' : ' fotos no se pudieron abrir') + ' y quedan afuera. Probá en JPG o PNG.');
        input.dispatchEvent(new CustomEvent('foto:lista'));
      })());
    });
  }
  document.querySelectorAll('input[type=file][data-foto]').forEach(preparar);

  return { abrir, lienzo, exportar, archivo, achicar, poner, esperar, avisar, NO_ABRE };
})();
