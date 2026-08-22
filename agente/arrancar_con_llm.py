#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Arranca la app web en modo LLM (DeepSeek) leyendo las variables del
archivo iniciar_web_con_llm.bat — así la clave nunca pasa por la línea de
comandos ni por los logs del proceso.

Uso:  .venv/Scripts/python.exe agente/arrancar_con_llm.py [--port 8787]
"""
import os
import re
import subprocess
import sys
from pathlib import Path

PROY = Path(__file__).resolve().parent.parent
BAT = PROY / "iniciar_web_con_llm.bat"

if not BAT.exists():
    print(f"❌ No existe {BAT}. Crea el .bat con tus variables PHR_* (ver readme).")
    sys.exit(1)

env = dict(os.environ)
for linea in BAT.read_text(encoding="utf-8", errors="replace").splitlines():
    m = re.match(r"^set\s+([A-Z_]+)=(.*)$", linea.strip())
    if m:
        env[m.group(1)] = m.group(2).strip()

if not env.get("PHR_LLM_API_KEY") or "pon-aqui" in env["PHR_LLM_API_KEY"]:
    print("❌ PHR_LLM_API_KEY no está configurada en el .bat (sigue el placeholder).")
    sys.exit(1)

puerto = "8787"
if "--port" in sys.argv:
    puerto = sys.argv[sys.argv.index("--port") + 1]

cmd = [str(PROY / ".venv" / "Scripts" / "python.exe"),
       str(PROY / "agente" / "app_web.py"), "--port", puerto]
print("🚀 My Pocket RH Assistant — modo LLM (DeepSeek)")
print(f"🌐 http://127.0.0.1:{puerto}   (Ctrl+C para detener)")
subprocess.run(cmd, env=env, cwd=PROY)
