#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
My Pocket RH Assistant — Aplicación web (chat)
==============================================

Sirve una interfaz de chat en el navegador que usa la lógica del agente
(Fase B RAG con respaldo automático a Fase A). Sin dependencias externas:
servidor HTTP de la biblioteca estándar de Python.

El agente responde en francés (idioma por defecto), español o inglés
(detección automática), siempre mostrando sus fuentes y fechas de vigencia.

Uso:
    python agente/app_web.py                 # http://127.0.0.1:8787
    python agente/app_web.py --port 9000     # puerto personalizado

API:
    GET  /                  -> interfaz de chat (HTML)
    POST /api/consulta      -> {"consulta": "..."}  => {"respuesta": "...", "idioma": "...", "backend": "...", "llm": ...}
"""

import base64
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

# Avatar de la cabecera (PNG del usuario o ilustración SVG) incrustado como data URI
_AVATAR_PNG = Path(__file__).resolve().parent / "avatar.png"
_AVATAR_SVG = Path(__file__).resolve().parent / "avatar.svg"
if _AVATAR_PNG.exists():
    AVATAR_URI = ("data:image/png;base64," + base64.b64encode(_AVATAR_PNG.read_bytes()).decode("ascii"))
elif _AVATAR_SVG.exists():
    AVATAR_URI = ("data:image/svg+xml;base64," + base64.b64encode(_AVATAR_SVG.read_bytes()).decode("ascii"))
else:
    AVATAR_URI = ""

# Carpeta del proyecto (donde están los scripts del agente)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import nestor_rh_rag as RAG  # Fase B (usa Fase A como respaldo automático)

PUERTO_POR_DEFECTO = 8787

# ------------------------------------------------------------------- estado

SECCIONES = RAG.cargar_base(RAG.KB_DIR)
INDICE = RAG.IndiceVectorial(SECCIONES)
GENERADOR = RAG.GeneradorLLM()

# ----------------------------------------------------------- interfaz HTML

HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>My Pocket RH Assistant</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 55%, #312e81 100%);
    min-height: 100vh; display: flex; flex-direction: column; align-items: center;
    padding: 20px 14px 6px;
  }
  .app { width: 100%; max-width: 900px; display: flex; flex-direction: column; height: calc(100vh - 34px); }
  header { text-align: center; color: #e0e7ff; margin-bottom: 12px; }
  header h1 { font-size: 1.45rem; display: flex; align-items: center; justify-content: center; gap: 10px; }
  .avatar { width: 38px; height: 38px; border-radius: 50%; object-fit: cover; box-shadow: 0 0 0 2px rgba(255,255,255,.35); }
  header .sub { font-size: .82rem; color: #a5b4fc; margin-top: 3px; }
  .status { display: inline-flex; gap: 10px; margin-top: 8px; font-size: .72rem; color: #c7d2fe;
            background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.12);
            padding: 4px 12px; border-radius: 999px; }
  .chat { flex: 1; overflow-y: auto; background: rgba(15,23,42,.55);
          border: 1px solid rgba(255,255,255,.10); border-radius: 16px; padding: 18px;
          display: flex; flex-direction: column; gap: 12px; }
  .msg { max-width: 84%; padding: 10px 14px; border-radius: 14px; line-height: 1.5;
         font-size: .92rem; word-wrap: break-word; }
  .msg.user { align-self: flex-end; background: linear-gradient(135deg,#6366f1,#8b5cf6);
              color: #fff; border-bottom-right-radius: 4px; }
  .msg.agent { align-self: flex-start; background: rgba(255,255,255,.08); color: #e2e8f0;
               border: 1px solid rgba(255,255,255,.10); border-bottom-left-radius: 4px; }
  .msg a { color: #93c5fd; }
  .intro { background: rgba(255,255,255,.07); border: 1px solid rgba(129,140,248,.35);
           border-radius: 16px; padding: 16px 18px; color: #e2e8f0; font-size: .92rem;
           line-height: 1.55; margin-bottom: 2px; }
  .intro p { margin: 0 0 8px; }
  .intro p:last-child { margin-bottom: 0; }
  .intro strong { color: #c7d2fe; }
  .hint { color: #64748b; font-size: .85rem; text-align: center; margin: auto; padding: 12px 0; }
  .typing { align-self: flex-start; background: rgba(255,255,255,.08);
            border: 1px solid rgba(255,255,255,.10); border-radius: 14px; padding: 12px 16px; }
  .typing span { display: inline-block; width: 7px; height: 7px; border-radius: 50%;
                 background: #a5b4fc; margin-right: 4px; animation: blink 1.2s infinite; }
  .typing span:nth-child(2) { animation-delay: .2s; }
  .typing span:nth-child(3) { animation-delay: .4s; }
  @keyframes blink { 0%,80%,100% { opacity: .25; } 40% { opacity: 1; } }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; margin: 12px 0 4px; }
  .chip { background: rgba(99,102,241,.18); color: #c7d2fe; border: 1px solid rgba(129,140,248,.35);
          padding: 6px 12px; border-radius: 999px; font-size: .78rem; cursor: pointer; transition: .15s; }
  .chip:hover { background: rgba(99,102,241,.38); color: #fff; }
  .inputbar { display: flex; gap: 8px; margin-top: 10px; }
  input { flex: 1; padding: 12px 14px; border-radius: 12px; border: 1px solid rgba(255,255,255,.15);
          background: rgba(15,23,42,.75); color: #e2e8f0; font-size: .95rem; outline: none; }
  input:focus { border-color: #818cf8; }
  button { padding: 12px 22px; border: none; border-radius: 12px;
           background: linear-gradient(135deg,#6366f1,#8b5cf6); color: #fff;
           font-weight: 600; cursor: pointer; }
  button:hover { filter: brightness(1.12); }
  .nuevo { background: transparent; border: 1px solid rgba(255,255,255,.22);
           font-weight: 400; font-size: .8rem; padding: 6px 12px; }
  footer { text-align: center; color: #64748b; font-size: .7rem; margin-top: 8px; }
</style>
</head>
<body>
<div class="app">
  <header>
    <h1><img class="avatar" src="@@AVATAR@@" alt="My Pocket RH Assistant"> My Pocket RH Assistant</h1>
    <div class="sub">Assistant RH exclusif · Français · Español · English</div>
    <div class="status" id="status">@@STATUS@@</div>
  </header>
  <div class="intro">
    <p>Bonjour ! 👋 Je suis <strong>My Pocket RH Assistant</strong>, votre assistant <strong>exclusif des Ressources Humaines</strong>.</p>
    <p>Je réponds dans la langue de votre question — 🇫🇷 français, 🇪🇸 espagnol ou 🇬🇧 anglais — sur : la <strong>convention collective</strong>, la <strong>paie</strong>, les <strong>bulletins de paie</strong>, les <strong>congés</strong> et la <strong>législation du travail française</strong>.</p>
    <p>Choisissez une question suggérée ci-dessous ou écrivez la vôtre. 😊</p>
  </div>
  <div class="chips" id="chips"></div>
  <div class="chat" id="chat"></div>
  <div class="inputbar">
    <input id="input" autocomplete="off"
           placeholder="Posez votre question… / Type your question… / Escribe tu consulta…">
    <button onclick="send()">Envoyer</button>
  </div>
  <footer>Information générale fondée sur la réglementation en vigueur · Ne constitue pas un conseil juridique · Contactez les RH pour votre cas concret</footer>
</div>
<script id="sugeridas-data" type="application/json">@@SUGERIDAS@@</script>
<script>
const sugeridas = JSON.parse(document.getElementById('sugeridas-data').textContent);
const chat = document.getElementById('chat');
const input = document.getElementById('input');
const statusEl = document.getElementById('status');

function esc(s){ return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
function md(s){
  s = esc(s);
  s = s.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  s = s.replace(/(https?:\/\/[^\s<]+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>');
  return s.replace(/\n/g, '<br>');
}
function burbuja(txt, tipo){
  const h = document.getElementById('hint'); if(h) h.remove();
  const d = document.createElement('div');
  d.className = 'msg ' + tipo;
  d.innerHTML = md(txt);
  chat.appendChild(d);
  if(tipo === 'agent'){
    // Anclar la PREGUNTA del usuario al top: se ven la pregunta y el inicio
    // de la respuesta sin tener que buscar en la ventana
    const objetivo = d.previousElementSibling || d;
    const top = objetivo.getBoundingClientRect().top - chat.getBoundingClientRect().top + chat.scrollTop;
    chat.scrollTop = Math.max(0, top - 6);
  } else {
    chat.scrollTop = chat.scrollHeight;
  }
}
function hint(){
  if(!document.getElementById('hint') && chat.children.length === 0){
    const h = document.createElement('div');
    h.id = 'hint'; h.className = 'hint';
    h.textContent = '💬 Vos réponses apparaîtront ici · Aquí aparecerán las respuestas · Answers will appear here';
    chat.appendChild(h);
  }
}
function typing(on){
  let t = document.getElementById('typing');
  if(on && !t){
    t = document.createElement('div'); t.id = 'typing'; t.className = 'typing';
    t.innerHTML = '<span></span><span></span><span></span>';
    chat.appendChild(t); chat.scrollTop = chat.scrollHeight;
  } else if(!on && t){ t.remove(); }
}
async function send(){
  const q = input.value.trim();
  if(!q) return;
  input.value = '';
  burbuja(q, 'user');
  typing(true);
  try{
    const r = await fetch('/api/consulta', { method:'POST',
      headers:{ 'Content-Type':'application/json' }, body: JSON.stringify({ consulta: q }) });
    const data = await r.json();
    typing(false);
    if(data.respuesta){ burbuja(data.respuesta, 'agent'); }
    else { burbuja('⚠️ Error: ' + (data.error || 'desconocido'), 'agent'); }
    statusEl.textContent = '🌍 ' + String(data.idioma||'?').toUpperCase() +
                           ' · 🧠 ' + (data.backend||'?') +
                           (data.llm ? ' · 🤖 LLM' : ' · sin LLM');
  }catch(e){ typing(false); burbuja('⚠️ Error de conexión: ' + e, 'agent'); }
}
function nuevoChat(){ chat.innerHTML = ''; hint(); }
sugeridas.forEach((s, i) => {
  const c = document.createElement('div');
  c.className = 'chip';
  c.textContent = (i + 1) + '. ' + s;
  c.onclick = () => { input.value = s; send(); };
  document.getElementById('chips').appendChild(c);
});
input.addEventListener('keydown', e => { if(e.key === 'Enter') send(); });
hint();
</script>
</body>
</html>"""


# ------------------------------------------------------------------- servidor

# Memoria de conversación (hilo único): guarda la última consulta del usuario
# y el tema derivado; si la nueva consulta es una continuación ("y eso?",
# "et si...", "what about..."), se fusiona con el tema previo antes de razonar.
_contexto = {"consulta": "", "tema": ""}


def _consulta_efectiva(consulta: str) -> str:
    global _contexto
    if RAG.es_followup(consulta, _contexto["consulta"]):
        efectiva = RAG.unir_contexto(consulta, _contexto["consulta"], _contexto["tema"])
    else:
        efectiva = consulta
    _contexto["consulta"] = consulta  # guardar la consulta ORIGINAL del usuario
    _contexto["tema"] = RAG.tema_contexto(efectiva)
    return efectiva


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        ruta = urlparse(self.path).path
        if ruta in ("/", "/index.html"):
            cuerpo = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)
        else:
            self.send_error(404, "No encontrado")

    def do_POST(self):
        if urlparse(self.path).path != "/api/consulta":
            self.send_error(404, "No encontrado")
            return
        longitud = int(self.headers.get("Content-Length", 0) or 0)
        crudo = self.rfile.read(longitud)
        try:
            datos = json.loads(crudo.decode("utf-8"))
            consulta = (datos.get("consulta") or "").strip()
            if not consulta:
                raise ValueError("consulta vacía")
            # Memoria de conversación: si es continuación, fusionar con el tema previo
            consulta_efectiva = _consulta_efectiva(consulta)
            respuesta = RAG.responder(consulta_efectiva, INDICE, GENERADOR, SECCIONES)
            payload = {
                "respuesta": respuesta,
                "idioma": RAG.detectar_idioma(consulta),
                "backend": INDICE.backend,
                "llm": GENERADOR.tipo,
            }
        except Exception as e:
            payload = {"respuesta": None, "error": str(e)}
        cuerpo = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, fmt, *args):
        sys.stderr.write("[servidor] " + (fmt % args) + "\n")


def main():
    puerto = PUERTO_POR_DEFECTO
    args = sys.argv[1:]
    if "--port" in args:
        i = args.index("--port")
        try:
            puerto = int(args[i + 1])
        except (IndexError, ValueError):
            print("Uso: python app_web.py [--port PUERTO]")
            sys.exit(1)

    html_final = HTML.replace("@@AVATAR@@", AVATAR_URI).replace("@@SUGERIDAS@@",
                              json.dumps(RAG.PREGUNTAS_SUGERIDAS, ensure_ascii=False))
    estado = f"🧠 {INDICE.backend}"
    if GENERADOR.tipo == "openai":
        estado += f" · 🤖 LLM ({GENERADOR.modelo})"
    elif GENERADOR.tipo == "ollama":
        estado += f" · 🤖 LLM local ({GENERADOR.ollama_model})"
    else:
        estado += " · 🤖 sin LLM"
    html_final = html_final.replace("@@STATUS@@", estado)
    globals()["HTML"] = html_final

    print(f"📚 Base de conocimientos: {len(SECCIONES)} secciones")
    print(f"🧠 Recuperación semántica: {INDICE.backend}")
    if GENERADOR.tipo:
        print(f"🤖 LLM: {GENERADOR.tipo}")
    else:
        print("🤖 LLM: no configurado → respuestas con fragmentos y fuentes")
    print(f"🌐 Servidor: http://127.0.0.1:{puerto}   (Ctrl+C para detener)")

    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Handler)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Servidor detenido.")
        servidor.server_close()


if __name__ == "__main__":
    main()
