#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verificación de instalación — My Pocket RH Assistant
=====================================================
Comprueba que el proyecto está completo y funcionando tras una
reconstrucción desde cero (o tras un problema). Sin dependencias externas.

Uso:
    python verificar.py                  # todo (incluye API web si el servidor corre)
    python verificar.py --sin-web        # solo archivos, KB y funciones (sin API)

Salida: lista de comprobaciones ✅/❌ y código de salida 0 (OK) o 1 (fallo).
"""
import json
import re
import struct
import sys
import urllib.request
from pathlib import Path

PROY = Path(__file__).resolve().parent
AGENTE = PROY / "agente"
KB = PROY / "base_conocimientos"
PUERTO = 8787
OK, FAIL = [], []


def check(nombre, cond, detalle=""):
    (OK if cond else FAIL).append(nombre)
    print(("  ✅ " if cond else "  ❌ ") + nombre + ("" if cond else f"  [{detalle}]"))


def main():
    sin_web = "--sin-web" in sys.argv
    print(f"== My Pocket RH Assistant — verificación de instalación ==")
    print(f"   Proyecto: {PROY}")
    print()

    # ------------------------------------------------------------ 1) Archivos
    print("== 1) Archivos esenciales ==")
    obligatorios = [
        AGENTE / "nestor_rh.py", AGENTE / "nestor_rh_rag.py", AGENTE / "app_web.py",
        AGENTE / "system_prompt.md", AGENTE / "arrancar_con_llm.py",
        AGENTE / "avatar.png", AGENTE / "avatar.svg", PROY / "iniciar_web_con_llm.bat",
        PROY / "readme.md", PROY / "requirements.txt",
    ]
    for f in obligatorios:
        check(f"{f.name} existe", f.exists())
    idiomas = ["es", "fr", "en"]
    fichas = ["01_legislacion_laboral_francia.md", "02_convenio_colectivo.md",
              "03_nomina_y_recibos_de_pago.md", "04_vacaciones.md"]
    for lang in idiomas:
        for f in fichas:
            check(f"{lang}/{f}", (KB / lang / f).exists())

    # -------------------------------------------- 2) Clave API (sin exponerla)
    print("== 2) Clave API (iniciar_web_con_llm.bat) — solo presencia ==")
    bat = (PROY / "iniciar_web_con_llm.bat").read_text(encoding="utf-8", errors="replace")
    m_key = re.search(r'set PHR_LLM_API_KEY=(.+)', bat)
    m_base = re.search(r'set PHR_LLM_BASE_URL=(.+)', bat)
    m_model = re.search(r'set PHR_LLM_MODEL=(.+)', bat)
    clave = m_key.group(1).strip() if m_key else ""
    check("PHR_LLM_API_KEY presente y con formato sk-", bool(re.fullmatch(r"sk-\S{8,}", clave)))
    check("PHR_LLM_BASE_URL = api.deepseek.com/v1",
          bool(m_base) and "api.deepseek.com" in m_base.group(1))
    check("PHR_LLM_MODEL = deepseek-chat",
          bool(m_model) and "deepseek-chat" in m_model.group(1))

    # ------------------------------------------------------ 3) Módulos importan
    print("== 3) Módulos del agente importan correctamente ==")
    sys.path.insert(0, str(AGENTE))
    try:
        import nestor_rh as A
        check("nestor_rh importa", True)
    except Exception as e:
        check("nestor_rh importa", False, str(e)[:120])
        print("No se puede continuar la verificación sin nestor_rh.")
        return 1
    try:
        import nestor_rh_rag as RAG
        check("nestor_rh_rag importa", True)
    except Exception as e:
        check("nestor_rh_rag importa", False, str(e)[:120])

    # ------------------------------------------------------------ 4) Base KB
    print("== 4) Base de conocimientos ==")
    secs = A.cargar_base(A.KB_DIR)
    check(f"105 secciones cargadas (35/idioma)", len(secs) == 105, str(len(secs)))
    for lang in idiomas:
        n = sum(1 for arch in (KB / lang).glob("0*.md")
                for linea in arch.read_text(encoding="utf-8", errors="replace").splitlines()
                if linea.startswith("## "))
        check(f"{lang}: 35 secciones", n == 35, str(n))
    titulos = " || ".join(s["titulo"] for s in secs)
    for t in ["Tengo una duda sobre mi boletín de pago", "IJSS : indemnités journalières",
              "Jubilación (retraite)", "Compteurs RH", "Absences et autorisations"]:
        check(f"sección clave presente: {t[:40]}", t in titulos)
    fuentes = " ".join(" ".join(s["meta"].get("urls", [])) for s in secs)
    for dom in ["legifrance.gouv.fr", "service-public.fr", "code.travail.gouv.fr",
                "travail-emploi.gouv.fr"]:
        check(f"fuente oficial: {dom}", dom in fuentes)

    # ------------------------------------------------------------ 5) Funciones
    print("== 5) Funciones clave ==")
    check("es_saludo('bonjour') = fr", A.es_saludo("bonjour") == "fr")
    check("es_saludo('hola') = es", A.es_saludo("hola") == "es")
    check("es_saludo('who are you?') = None (stopwords)", A.es_saludo("who are you?") is None)
    check("es_identidad('qui es-tu') = fr", A.es_identidad("qui es-tu") == "fr")
    check("es_identidad('¿quién eres?') = es", A.es_identidad("¿quién eres?") == "es")
    check("es_fuera_alcance('3+3=')", A.es_fuera_alcance("3+3="))
    check("es_tema_rh('smic')", A.es_tema_rh("¿cuál es el SMIC?", secs))
    for tema, nombre in [("nómina", "Camille Dubois"), ("formación", "Nadia Benali"),
                         ("legal", "Isabelle Rousseau"), ("convenio", "Antoine Girard")]:
        c = A.contacto_para(f"consulta sobre {tema}")
        check(f"contacto_para({tema}) = {nombre}", c and c["nombre"] == nombre,
              str(c and c["nombre"]))
    check("contacto general = Sophie Martin",
          A.CONTACTO_GENERAL["nombre"] == "Sophie Martin")
    msg = A.mensaje_contacto("¿quién gestiona las sanciones?", "es")
    check("mensaje_contacto incluye datos completos",
          all(x in msg for x in ("Julien Moreau", "discipline@enterprise1x.fr",
                                 "+33 1 84 88 12 04", "Enterprise 1X")))
    exp = A.expandir_consulta("duda sobre el boletin de pago")
    check("expansión 'boletín' incluye bulletin/recibo",
          {"bulletin", "recibo"} <= exp)

    # ------------------------------------------ 6) Pipeline local (sin servidor)
    print("== 6) Pipeline local (Fase A) ==")
    res = A.buscar("¿cuántos días de vacaciones me corresponden?", secs, limite=3)
    check("búsqueda devuelve resultados", len(res) >= 1)
    if res:
        salida = A.formatear(res, "¿cuántos días de vacaciones me corresponden?", secs)
        check("formatear muestra respuesta + fuentes", "Fuentes" in salida)

    # ------------------------------------------------------------ 7) API web
    if not sin_web:
        print("== 7) API web (servidor en http://127.0.0.1:8787) ==")
        try:
            html = urllib.request.urlopen(f"http://127.0.0.1:{PUERTO}/", timeout=8).read().decode("utf-8")
            check("servidor responde HTTP 200", "My Pocket RH Assistant" in html)
            check("avatar PNG en el h1", 'class="avatar"' in html
                  and "data:image/png;base64," in html)
            m = re.search(r'<script id="sugeridas-data" type="application/json">(.*?)</script>', html, re.S)
            chips = json.loads(m.group(1)) if m else []
            check(f"9 chips sugeridos en la web", len(chips) == 9, str(len(chips)))

            def post(q):
                req = urllib.request.Request(
                    f"http://127.0.0.1:{PUERTO}/api/consulta",
                    data=json.dumps({"consulta": q}).encode("utf-8"),
                    headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    return json.loads(r.read().decode("utf-8"))

            d = post("Combien de jours de congés payés par an ?")
            check("congés → contenido", "30 jours" in d["respuesta"] or "2,5" in d["respuesta"])
            d = post("Quel est le SMIC ?")
            check("SMIC → contenido", "11,88" in d["respuesta"])
            d = post("bonjour")
            check("saludo → presentación", "Comment puis-je vous aider" in d["respuesta"])
            d = post("3+3=")
            check("genérica → exclusividad", "sort de mon domaine" in d["respuesta"])
            d = post("¿quién gestiona las sanciones disciplinarias?")
            r = d["respuesta"]
            check("fallback → contacto disciplinario",
                  "Julien Moreau" in r and "discipline@enterprise1x.fr" in r)
            d = post("si tengo una duda sobre el boletin de pago que debo hacer")
            r = d["respuesta"]
            check("duda boletín → contacto nómina",
                  "Camille" in r and "paie@enterprise1x.fr" in r)
            check("LLM activo", d.get("llm") == "openai", str(d.get("llm")))
        except Exception as e:
            check("servidor responde HTTP 200", False, str(e)[:120])
            print("   (el servidor no está corriendo — inícialo y vuelve a ejecutar, o usa --sin-web)")
    else:
        print("== 7) API web — omitida (--sin-web) ==")

    print()
    print(f"RESULTADO: {len(OK)} OK, {len(FAIL)} FAIL")
    if FAIL:
        print("FALLOS:")
        for f in FAIL:
            print(f"  - {f}")
        return 1
    print("✅ Instalación completa y funcionando.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
