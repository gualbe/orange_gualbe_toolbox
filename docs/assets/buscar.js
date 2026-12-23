/* SPDX-License-Identifier: GPL-3.0-or-later
   Copyright (C) 2026 Gualberto Asencio Cortés */
/* Buscador del manual. No toca la página: así lo puede probar también comprobar.py. */
var Buscar = (function () {
  'use strict';
  // Sin acentos ni mayúsculas. Conserva la longitud, para poder cortar después el original.
  function llano(s) {
    return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }
  function veces(texto, t) {
    var n = 0, i = -1;
    while ((i = texto.indexOf(t, i + 1)) >= 0 && n < 9) n++;
    return n;
  }
  function esLetra(c) { return !!c && /[a-z0-9]/.test(c); }

  // Trozo del texto alrededor de la primera aparición: [antes, encontrado, después]
  function fragmento(texto, plano, terminos) {
    var pos = -1, largo = 0;
    terminos.forEach(function (t) {
      var i = plano.indexOf(t);
      if (i >= 0 && (pos < 0 || i < pos)) { pos = i; largo = t.length; }
    });
    if (pos < 0) return [texto.length > 110 ? texto.slice(0, texto.lastIndexOf(' ', 110)) + '…' : texto, '', ''];
    var fin = pos + largo;
    while (esLetra(plano[fin])) fin++;
    while (pos > 0 && esLetra(plano[pos - 1])) pos--;
    var ini = Math.max(0, pos - 45);
    if (ini) ini = texto.indexOf(' ', ini) + 1;
    if (ini > pos) ini = pos;
    var cola = Math.min(texto.length, fin + 70);
    if (cola < texto.length) cola = Math.max(fin, texto.lastIndexOf(' ', cola));
    return [(ini ? '…' : '') + texto.slice(ini, pos), texto.slice(pos, fin),
            texto.slice(fin, cola) + (cola < texto.length ? '…' : '')];
  }

  // Apartados que contienen todas las palabras, los mejores primero.
  function busca(indice, consulta) {
    var terminos = llano(consulta).split(/\s+/).filter(function (t) { return t; });
    if (!terminos.length || terminos.join('').length < 2) return [];
    var s = [];
    indice.partes.forEach(function (x, orden) {
      var pag = indice.paginas[x[0]];
      var titulo = llano(x[2] || pag[1]), texto = llano(x[3]), contexto = x[2] ? llano(pag[1]) : '';
      var puntos = 0;
      for (var k = 0; k < terminos.length; k++) {
        var t = terminos[k], enTitulo = titulo.indexOf(t) >= 0, n = veces(texto, t);
        if (!enTitulo && !n && contexto.indexOf(t) < 0) return;
        puntos += (enTitulo ? 12 : 0) + n;
      }
      if (!puntos) return;                       // solo coincide el nombre de la página
      if (texto.indexOf(terminos.join(' ')) >= 0) puntos += 4;
      s.push({ url: pag[0], ancla: x[1], titulo: x[2] || pag[1], pagina: x[2] ? pag[1] : pag[2],
               fragmento: fragmento(x[3], texto, terminos), puntos: puntos, orden: orden });
    });
    return s.sort(function (a, b) { return b.puntos - a.puntos || a.orden - b.orden; });
  }
  return { busca: busca, llano: llano };
})();
