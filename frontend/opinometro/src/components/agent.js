// Bolita del agente. El chat es una página aparte (agente.html), que se muestra en un marco.
const CHAT = '/agente.html#/chat';
const $ = (selector) => document.querySelector(selector);
let frame = null;
let pendingReview = null;

const sendReview = () => {
  if (pendingReview !== null) frame?.contentWindow.postMessage({tipo: 'opinometro:resena', texto: pendingReview}, location.origin);
};

function open(review) {
  if (!frame) {
    frame = document.createElement('iframe');
    frame.src = CHAT;
    frame.title = 'Chat con el agente';
    $('#agent-panel').append(frame);
  }
  if (review) { pendingReview = review; sendReview(); }
  toggle(true);
  frame.focus();
}

function toggle(visible) {
  $('#agent-panel').hidden = !visible;
  document.body.classList.toggle('agent-open', visible);
  $('#agent-bubble').setAttribute('aria-expanded', String(visible));
  $('#agent-bubble').setAttribute('aria-label', visible ? 'Cerrar el chat' : 'Abrir el chat con el agente');
}

function close() {
  if ($('#agent-panel').hidden) return;
  toggle(false);
  $('#agent-bubble').focus();
}

export function initAgent() {
  $('#agent-bubble').addEventListener('click', () => ($('#agent-panel').hidden ? open() : close()));
  $('[data-open-agent]').addEventListener('click', () => open());
  $('#to-agent').addEventListener('click', (event) => open(event.currentTarget.dataset.review));
  document.addEventListener('keydown', (event) => { if (event.key === 'Escape') close(); });
  window.addEventListener('message', (event) => {
    if (event.origin !== location.origin || !frame || event.source !== frame.contentWindow) return;
    // El chat avisa cuándo puede recibir la reseña: antes quizá haya que iniciar sesión.
    if (event.data?.tipo === 'opinometro:listo') sendReview();
    if (event.data?.tipo === 'opinometro:recibida') pendingReview = null;
    if (event.data?.tipo === 'opinometro:cerrar') close();
  });
}
