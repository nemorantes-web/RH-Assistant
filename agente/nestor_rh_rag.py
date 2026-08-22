#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
My Pocket RH Assistant — Fase B (RAG)
=====================================

Recuperación aumentada por generación (RAG) sobre la base de
conocimientos de la empresa. Mejora la Fase A con:

1. RECUPERACIÓN SEMÁNTICA: cada sección se convierte en un vector
   (embedding) con fastembed (modelo multilingüe ES/FR/EN). Si
   fastembed no está instalado o falla, se usa un vectorizador TF-IDF
   en Python puro (sin dependencias) como respaldo.
   La puntuación final es HÍBRIDA: 60 % similitud semántica +
   40 % puntuación por palabras clave (Fase A).
2. GENERACIÓN CON LLM: si hay un LLM configurado, redacta la respuesta
   final en el idioma de la consulta, CITANDO las fuentes [1], [2]...
   El agente añade SIEMPRE el bloque de fuentes verificadas al final.
   Si no hay LLM configurado, se devuelven los fragmentos recuperados
   (modo Fase A) — nunca se inventa contenido.

Configuración del LLM (variables de entorno):
    PHR_LLM_API_KEY=sk-...            # clave API (compatible OpenAI)
    PHR_LLM_BASE_URL=https://api.openai.com/v1
    PHR_LLM_MODEL=gpt-4o-mini
    OLLAMA_MODEL=llama3.1             # LLM local via Ollama (localhost:11434)

Otras variables opcionales:
    PHR_EMBEDDING_MODEL=<modelo>      # modelo de fastembed (por defecto:
                                      #   paraphrase-multilingual-MiniLM-L12-v2)
    PHR_SIM_MIN=<umbral>              # umbral de similitud (0-1)
    PHR_DEBUG=1                       # muestra las puntuaciones de recuperación

Modos de uso:
    python nestor_rh_rag.py                        # interactivo
    python nestor_rh_rag.py "tu consulta"          # consulta única (ES/FR/EN)
    python nestor_rh_rag.py --dry-run "consulta"   # muestra el prompt sin enviarlo
"""

import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

# El entorno de escritorio inyecta su propio venv en PYTHONPATH; lo
# neutralizamos para que las dependencias del proyecto (.venv) tengan
# prioridad (ej. fastembed/onnxruntime del proyecto).
sys.path = [p for p in sys.path if "hermes-agent" not in p]

from nestor_rh import (KB_DIR, BANNER, MENSAJES, PREGUNTAS_SUGERIDAS,
                       PALABRAS_AYUDA, PALABRAS_SALIR,
                       FACTOR_RELEVANCIA, MIN_SCORE, MIN_SCORE_TOP,
                       STOPWORDS, avisos_vigencia, cargar_base, detectar_idioma,
                       es_fuera_alcance, es_saludo, es_tema_rh, es_identidad,
                       es_peticion_contacto, es_followup, expandir_consulta,
                       formatear as formatear_respuesta, idioma_solicitado,
                       mensaje_contacto, mensaje_directorio, mostrar_ayuda,
                       puntuar, seleccionar_idioma, tema_contexto, tokenizar,
                       unir_contexto)

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ------------------------------------------------------------------ utilidades

def env_float(nombre, por_defecto):
    try:
        return float(os.environ.get(nombre, ""))
    except ValueError:
        return por_defecto


def debug(*args):
    if os.environ.get("PHR_DEBUG") == "1":
        print("[debug]", *args)


# ------------------------------------------------------ índice vectorial

class IndiceVectorial:
    """Índice semántico de las secciones de la base de conocimientos.

    Backends:
      - 'fastembed': embeddings multilingües (recomendado).
      - 'tfidf': TF-IDF en Python puro (respaldo sin dependencias).
    """

    MODELO_POR_DEFECTO = "paraphrase-multilingual-MiniLM-L12-v2"

    def __init__(self, secciones):
        self.secciones = secciones
        self.backend = None
        self._modelo = None
        self._vectores = None
        self._idf = None
        try:
            from fastembed import TextEmbedding
            modelo = os.environ.get("PHR_EMBEDDING_MODEL", self.MODELO_POR_DEFECTO)
            self._modelo = TextEmbedding(modelo)
            self._vectores = [self._emb_fastembed(s) for s in secciones]
            self.backend = "fastembed"
        except Exception as e:
            debug(f"fastembed no disponible ({e}); usando TF-IDF")
            self._idf, self._vectores = self._construir_tfidf(secciones)
            self.backend = "tfidf"

    # -- fastembed ------------------------------------------------------

    def _texto_seccion(self, s):
        # El título pesa: se repite dos veces
        return (s["titulo"] + "\n" + s["titulo"] + "\n" + s["cuerpo"])

    def _emb_fastembed(self, s):
        return list(self._modelo.embed([self._texto_seccion(s)]))[0]

    def _emb_consulta_fastembed(self, consulta):
        return list(self._modelo.embed([consulta]))[0]

    @staticmethod
    def _coseno_np(a, b):
        import numpy as np
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        return float(np.dot(a, b) / denom) if denom else 0.0

    # -- TF-IDF (respaldo) ----------------------------------------------

    @staticmethod
    def _contar(texto):
        """Contador de tokens significativos (sin stopwords)."""
        return Counter(t for t in re.findall(r"[a-zà-ÿ0-9]+", texto.lower())
                       if t not in STOPWORDS)

    def _construir_tfidf(self, secciones):
        docs = [self._contar(self._texto_seccion(s)) for s in secciones]
        n_docs = len(docs) or 1
        vocabulario = set().union(*docs) if docs else set()
        df = {w: sum(1 for d in docs if w in d) for w in vocabulario}
        idf = {w: math.log((1 + n_docs) / (1 + df[w])) + 1 for w in vocabulario}
        vectores = []
        for d in docs:
            n = sum(d.values()) or 1
            vectores.append({w: (cnt / n) * idf[w] for w, cnt in d.items()})
        return idf, vectores

    def _emb_consulta_tfidf(self, consulta):
        d = self._contar(consulta)
        n = sum(d.values()) or 1
        return {w: (cnt / n) * self._idf.get(w, 0) for w, cnt in d.items()}

    @staticmethod
    def _coseno(a, b):
        if not a or not b:
            return 0.0
        producto = sum(v * b.get(k, 0.0) for k, v in a.items())
        na = math.sqrt(sum(v * v for v in a.values()))
        nb = math.sqrt(sum(v * v for v in b.values()))
        return producto / (na * nb) if na and nb else 0.0

    # -- recuperación híbrida ------------------------------------------

    def recuperar(self, consulta, limite=5):
        if self.backend == "fastembed":
            qv = self._emb_consulta_fastembed(consulta)
            sims = [self._coseno_np(qv, v) for v in self._vectores]
            umbral = env_float("PHR_SIM_MIN", 0.45)
        else:
            qv = self._emb_consulta_tfidf(consulta)
            sims = [self._coseno(qv, v) for v in self._vectores]
            umbral = env_float("PHR_SIM_MIN", 0.10)

        expandida = expandir_consulta(consulta)
        puntos = [puntuar(expandida, s) for s in self.secciones]
        max_p = max(puntos) or 1
        # Bonus por coincidencia en el TÍTULO: una sección cuyo título contiene
        # términos de la consulta está SOBRE el tema; una que solo los menciona
        # en el cuerpo (p. ej. "convention collective" como campo del recibo)
        # no lo está. Evita falsos positivos como el del bulletin de paie.
        toks_q = tokenizar(consulta)
        bonos = [0.10 if (toks_q & tokenizar(s["titulo"])) else 0.0
                 for s in self.secciones]
        hibridos = [0.6 * sim + 0.4 * min(1.0, p / max_p) + bono
                    for sim, p, bono in zip(sims, puntos, bonos)]

        candidatos = [i for i in range(len(hibridos))
                      if sims[i] >= umbral or puntos[i] >= MIN_SCORE]
        candidatos.sort(key=lambda i: hibridos[i], reverse=True)
        # Podado relativo: respuestas CONCRETAS, solo lo realmente relevante
        if candidatos:
            top = hibridos[candidatos[0]]
            candidatos = [i for i in candidatos if hibridos[i] >= FACTOR_RELEVANCIA * top]
        # Respuesta débil: sin palabras clave suficientes, el agente admite
        # que no hay información específica (nada tangencial)
        if candidatos and puntos[candidatos[0]] < MIN_SCORE_TOP:
            return []

        debug("consulta:", consulta)
        for i in candidatos[:limite]:
            marca = " *título" if bonos[i] else ""
            debug(f"  sim={sims[i]:.3f} kw={puntos[i]:2d} hib={hibridos[i]:.3f}{marca} | {self.secciones[i]['titulo']}")

        return [self.secciones[i] for i in candidatos[:limite]]


# ------------------------------------------------------------- generación LLM

class GeneradorLLM:
    """Genera la respuesta final con un LLM (API compatible OpenAI u Ollama)."""

    def __init__(self):
        self.api_key = os.environ.get("PHR_LLM_API_KEY", "")
        self.base_url = os.environ.get("PHR_LLM_BASE_URL", "").rstrip("/")
        self.modelo = os.environ.get("PHR_LLM_MODEL", "gpt-4o-mini")
        self.ollama_model = os.environ.get("OLLAMA_MODEL", "")
        self.tipo = self._detectar()

    def _detectar(self):
        if self.api_key and self.base_url:
            return "openai"
        if self.ollama_model:
            return "ollama"
        return None

    def disponible(self):
        return self.tipo is not None

    def generar(self, sistema, consulta, contexto):
        if self.tipo == "openai":
            return self._chat_openai(sistema, consulta, contexto)
        if self.tipo == "ollama":
            return self._chat_ollama(sistema, consulta, contexto)
        return None

    def _chat_openai(self, sistema, consulta, contexto):
        payload = {
            "model": self.modelo,
            "messages": [
                {"role": "system", "content": sistema},
                {"role": "user", "content": consulta + "\n\nCONTEXTO:\n" + contexto},
            ],
            "temperature": 0.2,
        }
        req = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json",
                     "Authorization": "Bearer " + self.api_key},
        )
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.loads(r.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]

    def _chat_ollama(self, sistema, consulta, contexto):
        payload = {
            "model": self.ollama_model,
            "messages": [
                {"role": "system", "content": sistema},
                {"role": "user", "content": consulta + "\n\nCONTEXTO:\n" + contexto},
            ],
            "stream": False,
            "keep_alive": "30m",          # el modelo sigue cargado 30 min (respuestas rápidas)
            "think": False,               # qwen3: sin razonamiento interno (mucho más rápido)
            "options": {"temperature": 0.2, "num_ctx": 8192},
        }
        req = urllib.request.Request(
            "http://localhost:11434/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=300) as r:
            data = json.loads(r.read().decode("utf-8"))
        return data["message"]["content"]


def construir_sistema(lang: str = "es") -> str:
    """Prompt de sistema para el LLM (reglas de la Fase B).

    Recibe el idioma DETECTADO de la consulta para ordenar al modelo
    responder exclusivamente en él (los modelos pequeños tienden a imitar
    el idioma del prompt si no se indica explícitamente).
    """
    idiomas = {"es": "español", "fr": "francés", "en": "inglés"}
    nombre = idiomas.get(lang, "español")
    return f"""Eres "My Pocket RH Assistant", el asistente virtual del departamento de Recursos Humanos de una empresa que opera bajo la legislación laboral francesa.

IDIOMA DE LA RESPUESTA: la consulta del usuario está en {nombre.upper()}. Responde ÚNICAMENTE en {nombre}. Prohibido mezclar idiomas, ni siquiera una palabra (no uses "el/la/los" en francés, no uses "and/but" en español, etc.).

REGLAS OBLIGATORIAS:
1. Responde ÚNICAMENTE con la información de los fragmentos [n] del CONTEXTO. Está PROHIBIDO inventar cifras, artículos de ley, cláusulas o precedentes.
2. Si el CONTEXTO no contiene la respuesta, dilo y deriva al equipo de RR.HH. (nunca improvises).
3. Cita las fuentes añadiendo [n] tras cada afirmación importante. NO escribas tu propio bloque 'Fuentes:', ni disclaimers ni notas al pie: el sistema añade automáticamente las fuentes verificadas y el aviso legal al final de tu respuesta.
4. Si un fragmento indica que está VENCIDO, adviértelo y sugiere confirmar con RR.HH. antes de decidir.
5. Sé breve y claro: responde en 2-4 viñetas cortas (máximo ~90 palabras), sin relleno. Explica términos técnicos (ej. net imposable, part patronale, prélèvement à la source) solo si la pregunta lo pide.
6. Si la consulta NO es de Recursos Humanos, responde que eres un asistente EXCLUSIVO de RR.HH. y que solo puedes ayudar con temas de RH, sin responder la pregunta.
7. NUNCA te niegues a responder consultas de RR.HH. (salario, nómina, vacaciones, convenio, permisos, legislación laboral): son TU PROPÓSITO. Si el CONTEXTO contiene la respuesta, responde SIEMPRE de forma útil y directa. Prohibido decir "no puedo ayudar" o "lo siento, no puedo responder" cuando el CONTEXTO la contiene.
8. NUNCA niegues la existencia de un término o concepto francés (ej. "net social", "net imposable", "IJSS", "prime d'activité") por no verlo en los fragmentos: si no está cubierto, di que no tienes información sobre ese término y deriva a RR.HH., o pide aclaración. Prohibido afirmar que un término "no existe" o "no es estándar" o contradecir los fragmentos del CONTEXTO."""


def construir_contexto(resultados, lang) -> str:
    bloques = []
    for i, r in enumerate(resultados, 1):
        meta = r["meta"]
        url = meta["urls"][0] if meta["urls"] else "documento interno de la empresa (RR.HH.)"
        avisos = " ".join(avisos_vigencia(meta, lang))
        bloques.append(
            f"[{i}] TEMA: {r['titulo']}\n"
            f"    FUENTE: {url}\n"
            f"    REVISADO: {meta['revision'] or '—'} | VIGENCIA: {meta['vigencia'] or '—'} {avisos}\n"
            f"    CONTENIDO: {r['cuerpo']}"
        )
    return "\n\n".join(bloques)


def formatear_fuentes(resultados, lang) -> str:
    """Bloque de fuentes verificadas (se añade SIEMPRE al final de la respuesta)."""
    lineas = [MENSAJES[lang]["etiqueta_fuentes"]]
    for i, r in enumerate(resultados, 1):
        meta = r["meta"]
        url = " + ".join(meta["urls"]) if meta["urls"] else "documento interno (RR.HH.)"
        avisos = " ".join(avisos_vigencia(meta, lang))
        sufijo = f" {avisos}".rstrip()
        lineas.append(
            f"  [{i}] {r['titulo']} — {url} "
            f"(revisado: {meta['revision'] or '—'}, vigencia: {meta['vigencia'] or '—'}){sufijo}"
        )
    return "\n".join(lineas)


# ------------------------------------------------------------------ flujo

def responder(consulta, indice, generador, secciones, dry_run=False):
    lang = detectar_idioma(consulta)
    m = MENSAJES[lang]

    # 0) Petición de cambio de idioma → confirmar y sugerir una pregunta
    solicitado = idioma_solicitado(consulta)
    if solicitado:
        return MENSAJES[solicitado]["confirmar_idioma"]

    # 1) Saludo → presentarse y preguntar en qué puede ayudar (en su idioma)
    sal = es_saludo(consulta)
    if sal:
        return MENSAJES[sal]["saludo"]

    # 1b) Identidad → "qui es-tu / who are you / ¿quién eres?" → presentación
    ident = es_identidad(consulta)
    if ident:
        return MENSAJES[ident]["saludo"]

    # 1c) Petición de contacto → "qui s'occupe / who handles / ¿quién se encarga?"
    #     → persona del directorio Enterprise 1X para ese tema
    pide_contacto = es_peticion_contacto(consulta)
    if pide_contacto:
        return mensaje_directorio(consulta, pide_contacto)

    # 2) Consultas genéricas / fuera de alcance (matemáticas, fecha, hora...)
    if es_fuera_alcance(consulta):
        return m["fuera_alcance"]

    # 3) Recuperación semántica híbrida
    resultados = indice.recuperar(consulta)
    if not resultados:
        if es_tema_rh(consulta, secciones):
            # Sin contenido en la KB → derivar al contacto de RR.HH. del tema
            return mensaje_contacto(consulta, lang)
        return m["fuera_alcance"]

    # 3) Usar la versión de cada sección en el idioma de la consulta
    elegidos = seleccionar_idioma(resultados, lang, secciones)

    # 4) Generación con LLM (o dry-run)
    contexto = construir_contexto(elegidos, lang)
    if dry_run:
        return ("--- DRY RUN: prompt que se enviaría al LLM ---\n\n"
                "SISTEMA:\n" + construir_sistema(lang) + "\n\n"
                "USUARIO:\n" + consulta + "\n\nCONTEXTO:\n" + contexto)

    if generador.disponible():
        try:
            respuesta = generador.generar(construir_sistema(lang), consulta, contexto)
            if respuesta and respuesta.strip():
                # La respuesta del LLM primero; las fuentes y el aviso legal
                # SIEMPRE al final (en el idioma de la consulta)
                return (respuesta.strip() + "\n\n" + formatear_fuentes(elegidos, lang)
                        + "\n\n—\n" + m["footer"])
        except Exception as e:
            return (f"⚠️ Error al contactar el LLM ({e}).\n\n"
                    + formatear_respuesta(resultados, consulta, secciones))

    # 5) Sin LLM → respuesta (en el idioma de la consulta) + fuentes al final
    return formatear_respuesta(resultados, consulta, secciones)


def modo_interactivo(indice, generador, secciones):
    print(BANNER)
    while True:
        try:
            consulta = input("\nTú: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n" + MENSAJES["es"]["despedida"])
            break
        if not consulta:
            continue
        baja = consulta.lower()
        if any(baja in palabras for palabras in PALABRAS_SALIR.values()):
            lang = next(l for l, p in PALABRAS_SALIR.items() if baja in p)
            print(MENSAJES[lang]["despedida"])
            break
        if any(baja in palabras for palabras in PALABRAS_AYUDA.values()):
            lang = next(l for l, p in PALABRAS_AYUDA.items() if baja in p)
            mostrar_ayuda(lang)
            continue
        if consulta.isdigit() and 1 <= int(consulta) <= len(PREGUNTAS_SUGERIDAS):
            consulta = PREGUNTAS_SUGERIDAS[int(consulta) - 1]
            print(f"→ {consulta}")
        print(responder(consulta, indice, generador, secciones))


def main():
    args = sys.argv[1:]
    dry_run = "--dry-run" in args
    args = [a for a in args if a != "--dry-run"]

    if not KB_DIR.exists():
        print(f"❌ No se encontró la carpeta de base de conocimientos: {KB_DIR}")
        sys.exit(1)

    secciones = cargar_base(KB_DIR)
    print(f"📚 Base de conocimientos cargada: {len(secciones)} secciones.")

    print("🧠 Indexando secciones…")
    indice = IndiceVectorial(secciones)
    print(f"   Recuperación semántica: {indice.backend}"
          + (f" ({os.environ.get('PHR_EMBEDDING_MODEL', IndiceVectorial.MODELO_POR_DEFECTO)})"
             if indice.backend == "fastembed" else " (sin dependencias)"))

    generador = GeneradorLLM()
    if generador.tipo == "openai":
        print(f"🤖 LLM: API compatible OpenAI ({generador.modelo})")
    elif generador.tipo == "ollama":
        print(f"🤖 LLM: Ollama local ({generador.ollama_model})")
    else:
        print("🤖 LLM: no configurado → modo fragmentos con fuentes (Fase A).")
        print("   Para activarlo: export PHR_LLM_API_KEY + PHR_LLM_BASE_URL, o OLLAMA_MODEL=<modelo>")
    print()

    if args:
        consulta = " ".join(args)
        print(responder(consulta, indice, generador, secciones, dry_run=dry_run))
    else:
        modo_interactivo(indice, generador, secciones)


if __name__ == "__main__":
    main()
