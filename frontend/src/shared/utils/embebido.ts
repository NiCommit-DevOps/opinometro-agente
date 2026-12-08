/** El chat se muestra dentro de la bolita de la página principal. */
export const embebido = window.self !== window.top

/** Avisa algo a la página principal. */
export const avisarAPagina = (tipo: 'listo' | 'recibida' | 'cerrar') =>
  window.parent.postMessage({ tipo: `opinometro:${tipo}` }, window.location.origin)
