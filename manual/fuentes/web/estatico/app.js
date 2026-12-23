/* SPDX-License-Identifier: GPL-3.0-or-later
   Copyright (C) 2026 Gualberto Asencio Cortés */
/* Buscador, menú en el móvil y ampliación de figuras. Sin JavaScript, el manual se lee
   igual: los enlaces funcionan y las figuras se abren en su propia página. */
(function () {
  'use strict';
  var raiz = document.body.getAttribute('data-raiz') || '';
  var $ = function (s) { return document.querySelector(s); };
  var side = $('.side'), menu = $('.side .menu'), nav = $('.side nav');
  var q = $('#q'), lista = $('#resultados'), cuenta = $('#cuenta');
  var MAXIMO = 30;

  // Menú plegable en pantallas estrechas
  function pliega(abrir) {
    side.classList.toggle('open', abrir);
    menu.setAttribute('aria-expanded', abrir ? 'true' : 'false');
    menu.textContent = abrir ? 'Cerrar' : 'Menú';
  }
  menu.addEventListener('click', function () { pliega(!side.classList.contains('open')); });
  side.addEventListener('click', function (e) {
    var a = e.target.closest('a');
    if (a && a.hash && side.classList.contains('open')) pliega(false);
  });

  // Buscador
  function resultado(r) {
    var li = document.createElement('li'), a = document.createElement('a');
    var destino = r.ancla ? '#' + r.ancla : '';
    // Los navegadores que saben hacerlo resaltan la palabra al llegar
    if (r.fragmento[1] && 'fragmentDirective' in document) {
      destino = (destino || '#') + ':~:text=' + encodeURIComponent(r.fragmento[1]).replace(/-/g, '%2D');
    }
    a.href = raiz + r.url + destino;
    [['b', r.titulo], ['small', r.pagina]].forEach(function (x) {
      if (!x[1]) return;
      var e = document.createElement(x[0]);
      e.textContent = x[1];
      a.appendChild(e);
    });
    var s = document.createElement('span'), m = document.createElement('mark');
    m.textContent = r.fragmento[1];
    s.append(r.fragmento[0], m, r.fragmento[2]);
    a.appendChild(s);
    li.appendChild(a);
    return li;
  }
  function busca() {
    var hay = Buscar.llano(q.value.trim()).length > 1;
    var r = hay ? Buscar.busca(window.INDICE, q.value) : [];
    lista.replaceChildren.apply(lista, r.slice(0, MAXIMO).map(resultado));
    lista.hidden = !r.length;
    nav.hidden = hay;
    cuenta.textContent = !hay ? '' : !r.length ? 'No aparece en el manual. Se puede probar con otra palabra.'
      : r.length === 1 ? '1 apartado' : r.length > MAXIMO ? 'Los ' + MAXIMO + ' mejores de ' + r.length + ' apartados'
        : r.length + ' apartados';
  }
  q.addEventListener('input', function () {
    busca();
    history.replaceState({ q: q.value }, '');       // para encontrarla igual al volver atrás
  });
  q.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') {
      var a = lista.querySelector('a');
      if (a) { e.preventDefault(); a.click(); }
    } else if (e.key === 'Escape' && q.value) {
      q.value = '';
      q.dispatchEvent(new Event('input'));
      e.preventDefault();
    }
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== '/' || e.metaKey || e.ctrlKey || e.altKey || /^(INPUT|TEXTAREA)$/.test(e.target.tagName)) return;
    e.preventDefault();
    if (menu.offsetParent) pliega(true);
    q.focus();
  });
  if (history.state && history.state.q) {
    q.value = history.state.q;
    busca();
  }

  // La página actual, a la vista en la barra lateral
  var actual = $('.side nav [aria-current="page"]');
  if (actual && window.matchMedia('(min-width: 861px)').matches) {
    var r = actual.getBoundingClientRect(), s = side.getBoundingClientRect();
    if (r.bottom > s.bottom - 40) side.scrollTop += r.top - s.top - side.clientHeight / 2;
  }

  // Figuras: al pulsarlas se ven enteras; otra pulsación las agranda para recorrerlas
  var visor = $('#visor');
  if (visor && visor.showModal) {
    var img = visor.querySelector('img'), pie = visor.querySelector('p');
    document.querySelectorAll('a.ampliar').forEach(function (a) {
      a.addEventListener('click', function (e) {
        if (e.metaKey || e.ctrlKey || e.shiftKey) return;
        e.preventDefault();
        var mini = a.querySelector('img'), fig = a.closest('figure'), fc = fig && fig.querySelector('figcaption');
        img.src = a.href;
        img.alt = mini.alt;
        img.width = mini.getAttribute('width');
        img.height = mini.getAttribute('height');
        visor.classList.remove('real');
        img.style.width = '';
        pie.textContent = fc ? fc.textContent : '';
        visor.showModal();
      });
    });
    img.addEventListener('click', function () {
      var total = +img.getAttribute('width'), visto = img.clientWidth;
      var real = visor.classList.toggle('real');
      img.style.width = real ? Math.max(total / 2, visto * 2) + 'px' : '';
    });
    visor.addEventListener('click', function (e) {
      if (e.target === visor || e.target.className === 'cerrar' || e.target.className === 'lienzo') visor.close();
    });
  }
})();
