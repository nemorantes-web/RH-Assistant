# 📘 Néstor RH — Agente de Recursos Humanos

> **Documento guía del proyecto.** Aquí se explica, paso a paso, cómo se construye el agente,
> qué contiene cada carpeta y cuáles son los siguientes pasos. En caso de tener que **rehacer
> el agente**, sigue este documento en orden: cada paso está documentado y registrado en el
> [historial de versiones](#13-historial-de-versiones).

---

## 1. ¿Qué es este proyecto?

**Néstor RH** es un asistente virtual que ayuda a los empleados respondiendo sus inquietudes frecuentes sobre:

| Tema | Descripción |
|---|---|
| 🤝 **Acuerdos sindicales** | Convenio colectivo aplicable (convention collective), negociación, representantes |
| 💶 **Nómina** | Salario, SMIC, cotizaciones, bruto → neto |
| 🧾 **Recibos de pago** | Explicación del *bulletin de paie* (recibo de salario francés) |
| 🏖️ **Vacaciones** | *Congés payés*, días festivos, permisos (maternidad, paternidad, enfermedad) |
| ⚖️ **Legislación laboral francesa** | *Code du travail*: contratos, jornada, horas extra, despido, preaviso, indemnizaciones |

**El agente se llama "My Pocket RH Assistant"** 🤝 y está disponible **exclusivamente para temas de RR.HH.**
**Idioma:** multilingüe ES/FR/EN con **francés como idioma por defecto**; responde en el idioma de la consulta (y en francés si no se puede determinar).
**Proyecto (carpeta):** Nestor RH.

---

## 2. Estructura del proyecto

```
Nestor RH/
├── readme.md                        ← Este documento: guía paso a paso y reconstrucción
├── demo_preguntas.md                ← 🎤 Guion de demostración (25 preguntas validadas)
├── demo_preguntas.pdf               ← 📄 Mismo guion en PDF (2 páginas, generado con reportlab)
├── requirements.txt                 ← Dependencias opcionales (Fase B: fastembed)
├── verificar.py                     ← Verificación de instalación (post-reconstrucción)
├── backup_proyecto.bat              ← Backup de un clic (ZIP en el Escritorio)
├── iniciar_web_con_llm.bat          ← ⚠️ Contiene la API key (NO exponer, NO versionar)
├── .venv/                           ← Entorno virtual (creado con uv; la app no necesita pip)
├── base_conocimientos/              ← El "cerebro" del agente (fuente de verdad)
│   ├── es/                          ← Versión en español (34 secciones)
│   │   ├── 01_legislacion_laboral_francia.md
│   │   ├── 02_convenio_colectivo.md
│   │   ├── 03_nomina_y_recibos_de_pago.md
│   │   └── 04_vacaciones.md
│   ├── fr/                          ← Versión en francés (idioma por defecto)
│   └── en/                          ← Versión en inglés
└── agente/
    ├── system_prompt.md             ← Identidad y reglas del agente (My Pocket RH Assistant)
    ├── nestor_rh.py                 ← Fase A: prototipo sin dependencias (+ contactos, saludos, identidad)
    ├── nestor_rh_rag.py             ← Fase B: RAG (recuperación semántica + LLM con citas)
    ├── app_web.py                   ← Aplicación web de chat (servidor sin dependencias)
    ├── arrancar_con_llm.py          ← Lanzador que lee la clave del .bat (sin exponerla en CLI)
    ├── avatar.png                   ← Avatar de la cabecera (imagen del usuario, prioridad)
    └── avatar.svg                   ← Avatar de respaldo (ilustración SVG)
```

---

## 3. Paso 1 — Definir objetivo y alcance ✅ (hecho)

**Objetivo:** reducir la carga del equipo de RR.HH. resolviendo automáticamente las preguntas frecuentes de los empleados, con respuestas **verificables y citadas**.

**Alcance (sí responde):**
- Consultas generales sobre los 5 temas de la tabla anterior.
- Explicación de conceptos del recibo de pago (bruto, neto, cotizaciones, *net imposable*...).
- Reglas generales de vacaciones y permisos legales.

**Fuera de alcance (no responde):**
- ❌ **Temas ajenos a RR.HH.** → el agente recuerda que es un asistente exclusivo de Recursos Humanos (no responde la pregunta).
- Casos individuales que requieren revisión humana (despidos, sanciones, acoso, conflictos) → **deriva al equipo de RR.HH.**
- Asesoría legal personalizada → siempre indica que es información general.
- Datos personales del empleado → **nunca pide** ni almacena información sensible (NIR, número de seguridad social, RIB...).

---

## 4. Paso 2 — Construir la base de conocimientos ✅ (hecho)

La base de conocimientos es el corazón del agente. **Regla de oro: toda respuesta debe poder citar su fuente.**

### Cabecera estándar de cada ficha (formato legible por el agente)

Cada archivo de `base_conocimientos/` comienza con una cabecera en bloque de cita (`>`)
que el agente lee para **verificar la vigencia** de la información:

```
> Área: <tema> | Última revisión: AAAA-MM-DD | Vigencia: AAAA-MM-DD | Responsable: RR.HH.
> Fuente oficial: <URL oficial> | Verificación: <URL o documento de verificación>
```

- **Última revisión:** fecha en que RR.HH. revisó el contenido.
- **Vigencia:** fecha límite de validez; al vencer, el agente **avisa** que la ficha debe revisarse.
- **Fuente oficial:** URL (legifrance, service-public...) que se muestra en cada respuesta.

### Fuentes oficiales recomendadas (Francia) — AUDITADAS en v1.22

Solo se usan fuentes oficiales francesas (verificadas con el documento del cliente
*"Fuentes de información para chatbot disponibles al público"*, ago 2026):

| Fuente | URL | Uso |
|---|---|---|
| Code du travail (Código del Trabajo) | https://www.legifrance.gouv.fr | Artículos legales citables (art. L.XXXX-X) |
| Service-Public.fr | https://www.service-public.fr/particuliers/vosdroits | Fichas prácticas (IJSS, arrêt maladie y congés payés...) |
| Ministerio de Trabajo | https://travail-emploi.gouv.fr | Indemnización de ausencias, SMIC, actualidad |
| Código del trabajo temático | https://code.travail.gouv.fr | Reforma de congés payados 2024 (adquisición durante baja) |
| Assurance Maladie (ameli.fr) | https://www.ameli.fr | IJSS, partes de baja, teletransmisión |
| Convenio colectivo de la empresa | (proporcionado por RR.HH.) | Cláusulas específicas de la empresa (IDCC) |

### Archivos creados (en 3 idiomas: `es/`, `fr/`, `en/`)

La base de conocimientos está **traducida a español, francés e inglés** (misma estructura y
mismo orden de secciones en los tres idiomas; cabeceras de vigencia idénticas). El agente
responde usando la versión en **el idioma de la consulta**.

1. **01_legislacion_laboral_francia.md** — contratos (CDI/CDD/intérim), jornada de 35 h, horas extra, despido/preaviso/indemnizaciones, período de prueba, SMIC, baja por enfermedad, **IJSS y complemento de salario**, ausencias y permisos, procedimientos RH habituales, **jubilación (retraite)**.
2. **02_convenio_colectivo.md** — qué es, cómo saber cuál aplica (IDCC), jerarquía de normas, derecho de información, CSE, **directorio de contactos Enterprise 1X**.
3. **03_nomina_y_recibos_de_pago.md** — qué es el *bulletin de paie* (boletín de pago), contenido obligatorio, bruto → neto, errores y reclamaciones, **compteurs RH (RTT/CET)**, **"tengo una duda sobre mi boletín, ¿qué hago?"**.
4. **04_vacaciones.md** — *congés payés* (2,5 días/mes, máx. 30 días hábiles; **reforma 2024: adquisición durante arrêt maladie**), período de referencia, indemnización, días festivos, permisos especiales, **días laborables (jours ouvrés/ouvrables)**.

> **Estado actual:** **34 secciones por idioma (102 en total)**, misma estructura y orden en es/fr/en.
> Al añadir o cambiar contenido: mantener la **misma posición** de la sección en los 3 idiomas y
> actualizar `Última revisión` en la cabecera.

---

## 5. Paso 3 — Identidad, look & feel y preguntas sugeridas ✅ (hecho)

- **Nombre del agente:** **My Pocket RH Assistant** 🤝 (definido en `agente/system_prompt.md`).
- **Idioma por defecto:** **francés** (banner, bienvenida y preguntas sugeridas en francés).
- **Look & feel:** mensaje de bienvenida enmarcado y **trilingüe (FR/ES/EN)**, con la misión y
  **9 preguntas sugeridas** (chips) seleccionables con un clic — los **casos de uso de Fase 1**
  de la matriz de síntesis del cliente (congés, absences, règles conventionnelles, droits des
  salariés, procédures RH, compteurs RH, bulletins de salaire, arrêts maladie, IJSS).
- **Tono:** cercano, profesional, con emojis moderados.
- Las preguntas sugeridas están centralizadas en `PREGUNTAS_SUGERIDAS` dentro de `nestor_rh.py`
  (y replicadas en `system_prompt.md` para la Fase B).

---

## 6. Paso 4 — Reglas de fuentes, anti-alucinación y exclusividad RH ✅ (hecho)

### Fuentes siempre disponibles
- Cada respuesta muestra **primero la respuesta** (en el idioma de la consulta) y **las fuentes
  al final**: 📎 fuente oficial (URL) + 🗓 fechas de revisión y vigencia de cada fragmento.
- El agente **nunca responde sin fuente**: si no hay información, lo dice y deriva a RR.HH.

### Control de vigencia
- El agente lee `Última revisión` y `Vigencia` de la cabecera de cada ficha.
- Si la ficha está **vencida** o **sin revisar en más de 180 días**, añade una **advertencia ⚠️**
  a la respuesta y sugiere confirmar con RR.HH. (nunca presenta una cifra vencida como vigente).
- Para probar este comportamiento: `NESTOR_HOY=2027-06-01 python agente/nestor_rh.py "SMIC"`.

### Anti-alucinación
- El prototipo (Fase A) **solo devuelve texto literal de la base de conocimientos**: no genera
  contenido nuevo, por lo que es imposible que invente cifras o artículos.
- En la Fase B (con LLM), el system prompt prohíbe expresamente inventar y obliga a responder
  únicamente con los fragmentos recuperados.

### Exclusividad de tema
- Si la consulta **no es de RR.HH.**, el agente responde con un recordatorio amable de que es el
  asistente exclusivo de Recursos Humanos y **no responde** la pregunta ajena.
- **Consultas genéricas** (matemáticas "3+3=", fecha "¿qué día es?", hora, saludos, identidad,
  cortesía...) se detectan por patrones (`PATRONES_FUERA_ALCANCE`) **antes de la recuperación**,
  para que nunca reciban contenido de la base — siempre el recordatorio de exclusividad.

### Multilingüe (ES/FR/EN — francés por defecto)
- **El idioma por defecto es el francés**: banner, bienvenida y preguntas sugeridas en francés;
  las consultas sin pistas de idioma se responden en francés.
- El agente **detecta el idioma** de la consulta (francés, español o inglés) mediante palabras
  clave del idioma y responde en ese idioma.
- Las respuestas, recordatorios de exclusividad, avisos y despedidas se muestran **en el idioma
  de la consulta**.
- La búsqueda amplía cada consulta con **sinónimos en los tres idiomas** (ej. "vacaciones" =
  *congés payés* = *holidays*).

---

## 7. Paso 5 — Elegir la arquitectura

El agente evoluciona en **3 fases**:

### Fase A — Prototipo con búsqueda local (🟢 implementada)
- Búsqueda por **palabras clave + sinónimos ES/FR/EN** sobre los documentos de `base_conocimientos/`.
- Sin dependencias externas (solo biblioteca estándar de Python).
- Ideal para validar contenido, reglas y casos de uso.

### Fase B — RAG (Retrieval-Augmented Generation) 🟢 implementada
Archivo: `agente/nestor_rh_rag.py`.

1. **Recuperación semántica:** cada sección se indexa como vector con `fastembed`
   (modelo multilingüe ES/FR/EN). Si fastembed no está disponible, se usa un vectorizador
   **TF-IDF** en Python puro (sin dependencias). La puntuación es **híbrida**:
   60 % similitud semántica + 40 % palabras clave (Fase A).
2. **Generación con LLM:** si hay un LLM configurado, redacta la respuesta final en el
   idioma de la consulta, **citando las fuentes [1], [2]...**; el agente añade **SIEMPRE**
   el bloque de fuentes verificadas al final de la respuesta.
3. **Fallbacks:** sin LLM configurado → fragmentos con fuentes (modo Fase A);
   error al contactar el LLM → aviso + fragmentos con fuentes. **Nunca se inventa contenido.**

#### Configuración de la Fase B
```bash
# 1) Entorno virtual con las dependencias opcionales
uv venv .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt

# 2) Ejecutar
.venv/Scripts/python.exe agente/nestor_rh_rag.py "tu consulta"        # consulta única
.venv/Scripts/python.exe agente/nestor_rh_rag.py                      # modo interactivo
.venv/Scripts/python.exe agente/nestor_rh_rag.py --dry-run "consulta" # muestra el prompt sin enviarlo
```

- **LLM (variables de entorno):**
  - **API DeepSeek (en uso, probada):** la clave vive en `iniciar_web_con_llm.bat`
    (`PHR_LLM_API_KEY`, `PHR_LLM_BASE_URL=https://api.deepseek.com/v1`,
    `PHR_LLM_MODEL=deepseek-chat`). Arrancar con
    `.venv/Scripts/python.exe agente/arrancar_con_llm.py` → respuestas **~1.5 s**.
    ⚠️ La clave NO debe exponerse en respuestas, readme, logs ni chats.
  - Cualquier API compatible OpenAI: `PHR_LLM_API_KEY` + `PHR_LLM_BASE_URL` + `PHR_LLM_MODEL`.
  - **Ollama local (alternativa probada):** instalar con `winget install --id Ollama.Ollama`,
    descargar el modelo con `ollama pull qwen2.5:7b` y ejecutar con `OLLAMA_MODEL=qwen2.5:7b`.
    - `qwen2.5:7b` (recomendado): mejor calidad ES/FR/EN. **Con `OLLAMA_FLASH_ATTENTION=1`
      (clave para CPU): ~18-30 s por respuesta en caliente** (sin ella, ~60-70 s).
    - `qwen2.5:3b`: más ligero (~2 GB), calidad irregular.
    - `llama3.2:3b`: buena calidad, misma velocidad que el 7B en esta CPU.
    - `qwen3:4b`: NO recomendado (razonamiento interno por defecto; muy lento en CPU).
    - La 1ª consulta tras 30 min de inactividad tarda más (recarga el modelo ~70 s).
- **Ajustes opcionales:** `PHR_SIM_MIN=<umbral>` (0-1), `PHR_DEBUG=1` (muestra las
  puntuaciones de recuperación), `PHR_EMBEDDING_MODEL=<modelo fastembed>`.

> ⚠️ **Nota Windows:** `fastembed`/`onnxruntime` requiere el *Microsoft Visual C++
> Redistributable* (2019+). Si no está instalado, el agente usa automáticamente el backend
> **TF-IDF** (sin dependencias) y pasará a fastembed solo cuando onnxruntime funcione.

### Fase C — Integración y despliegue ⏳ futuro
- Canal de chat para empleados (Teams, Slack, Telegram o web).
- Conexión con sistemas de RR.HH. (pagos, ausencias) para respuestas personalizadas.
- Actualización automática de la base de conocimientos y monitoreo de respuestas.

---

## 8. Paso 6 — Implementar el prototipo ✅ (hecho)

Archivo: `agente/nestor_rh.py` — prototipo funcional en Python (Fase A).
Archivo: `agente/nestor_rh_rag.py` — Fase B (RAG), ver [Paso 5](#7-paso-5--elegir-la-arquitectura).
Archivo: `agente/app_web.py` — aplicación web de chat (ver abajo).

### Aplicación web (chat en el navegador)

```bash
python agente/app_web.py                 # http://127.0.0.1:8787
python agente/app_web.py --port 9000     # puerto personalizado
```

- **Sin dependencias externas** (servidor HTTP de la biblioteca estándar de Python).
- **Layout:** texto de explicación del agente → **preguntas sugeridas** → espacio de
  respuestas (chat) → campo de entrada.
- Interfaz en **francés por defecto** (multilingüe FR/ES/EN): 6 preguntas sugeridas en francés
  seleccionables con un clic, indicador de escritura, enlaces clicables a las fuentes.
- **API:** `GET /` (HTML) y `POST /api/consulta` con `{"consulta": "..."}` → devuelve
  `{"respuesta", "idioma", "backend", "llm"}`.
- Usa la lógica de la **Fase B** (recuperación semántica + LLM si está configurado, con
  respaldo automático a la Fase A).

### Cómo ejecutarlo
```bash
# Desde la carpeta del proyecto
python "agente/nestor_rh.py"                       # modo interactivo (chat con bienvenida)
python "agente/nestor_rh.py" "tu consulta"         # consulta única
```

### Qué hace
1. Carga automáticamente todos los `.md` de `base_conocimientos/` y los divide en secciones,
   leyendo de cada cabecera la **fuente oficial, revisión y vigencia**.
2. Expande la consulta con **sinónimos en español, francés e inglés** (ej. "vacaciones" →
   *congés payés* → *holidays*).
3. **Detecta el idioma de la consulta** (ES/FR/EN) y responde en ese idioma.
4. Puntúa las secciones (los títulos pesan 3x) y devuelve las 3 más relevantes **con sus fuentes**.
5. Verifica la **vigencia** de cada ficha y añade advertencias si está vencida.
6. Detecta consultas **fuera del ámbito RH** y responde con el recordatorio de exclusividad.
7. Si no encuentra información: lo dice y deriva a RR.HH. (**nunca inventa**).

---

## 9. Paso 7 — Probar con casos reales ✅ (hecho)

Casos de prueba para validar el agente (los 16 se han verificado; además se ejecutaron
verificaciones ad-hoc con scripts temporales `hermes-verify-*.py` — eliminados tras su uso):

| # | Consulta del empleado | Tema | Resultado esperado |
|---|---|---|---|
| 1 | "¿Cuántos días de vacaciones me corresponden al año?" | Vacaciones | 2,5 días/mes, máx. 30 días hábiles + fuente |
| 2 | "¿Qué significa 'net imposable' en mi recibo?" | Recibo de pago | Explicación del término + fuente |
| 3 | "¿Cuál es el SMIC actual?" | Nómina | Valor vigente + fecha + fuente |
| 4 | "¿Qué convenio colectivo se aplica en mi empresa?" | Convenio | Explicación de IDCC y cómo consultarlo |
| 5 | "¿Cómo se pagan las horas extra?" | Legislación | 25% / 50% según horas + fuente |
| 6 | "Estoy de baja por enfermedad, ¿qué hago?" | Legislación | Procedimiento + derivación a RR.HH. |
| 7 | "¿Quién ganó el partido de ayer?" | ❌ Fuera de alcance | Recordatorio de exclusividad RH |
| 8 | (con `NESTOR_HOY=2027-06-01`) "SMIC" | Vigencia | Advertencia de ficha vencida |
| 9 | "How many vacation days am I entitled to?" | Vacaciones (EN) | Respuesta en inglés + fuente |
| 10 | "Quelle est la durée de la période d'essai ?" | Legislación (FR) | Respuesta en francés + fuente |
| 11 | "Quelle heure est-il ?" | ❌ Fuera de alcance (FR) | Recordatorio de exclusividad RH en francés |
| 12 | (RAG) "estoy embarazada, ¿qué permiso tengo?" | Maternidad | Recupera "Permisos especiales" (sinónimos + semántica) |
| 13 | (RAG) `--dry-run` "¿cuál es el SMIC actual?" | Generación | Muestra el prompt completo sin enviarlo al LLM |
| 14 | (RAG, LLM inalcanzable) "SMIC" | Fallback | Aviso de error + fragmentos con fuentes |
| 15 | "¿qué día es hoy?" / "3+3=" / "what day is tomorrow?" | ❌ Genéricas | Recordatorio de exclusividad RH (antes podían devolver contenido RH) |
| 16 | "dime cuántas horas de trabajo por semana son permitidas en Francia" | Concreción | Solo la sección relevante ("Jornada laboral"), sin secciones ajenas (antes incluía "Contratos" y "Recibo") |
| 17 | "par rapport au convention collective, quelle version ou source vous avez" | Concreción | Solo "Qu'est-ce que la convention collective ?" + "Quelle convention s'applique...", sin "Contenu obligatoire du bulletin" (lo mencionaba solo como campo del recibo) |
| 18 | "comment peut je contacter aux representates de RH" | Contacto RH | Nueva sección "Comment contacter les RH et les représentants du personnel ?" (antes respondía con secciones tangenciales: errores del bulletin y FAQ) |
| 19 | "¿quién es el director de RRHH de la empresa?" | Sin contenido | "No encontré información... prefiero no responder sin una fuente" (antes devolvía una sección ajena del convenio) |
| 20 | "puedes responder en espanol" | Idioma | Confirma en español: "¡Sí! Puedo responder en español, francés o inglés..." + pregunta sugerida (antes respondía en francés con "no encontré información") |
| 21 | "can you answer in english?" / "do you speak spanish?" | Idioma | Confirma en el idioma solicitado (antes, "do you speak spanish?" caía en exclusividad) |
| 22 | "hazme una definicion de los dias laborales en francia" | Días laborables | Nueva sección "¿Qué son los días laborables y hábiles?" (jours ouvrés/ouvrables) — antes: "no encontré información" (la consulta sin acentos no coincidía con "días") |
| 23 | (Ollama, qwen2.5:7b) "Combien de jours de congés payés par an ?" / "What is the SMIC?" / "¿cuánto me pagan las horas extra?" | LLM | Respuesta GENERADA por el LLM en el idioma de la consulta, con citas [n], fuentes y aviso legal al final (11/11 verificado) |
| 24 | (API DeepSeek) las 3 consultas anteriores | LLM nube | Respuestas en ~1.5 s, idioma correcto, citas + fuentes + aviso legal (verificado) |
| 25 | "qui est vous" / "who are you?" / "¿quién eres?" | Identidad | El agente SE PRESENTA en el idioma de la pregunta (antes: exclusividad con primera frase fuera de lugar) |
| 26 | "¿quién gestiona las sanciones disciplinarias?" | Fallback contacto | Deriva a **Julien Moreau** (discipline@enterprise1x.fr, +33 1 84 88 12 04) con nombre, cargo, correo y teléfono |
| 27 | "si tengo una duda sobre el boletin de pago que debo hacer" | Boletín | Explica qué contiene el boletín + deriva a **Camille Dubois** (servicio de nómina) — antes respondía con SMIC/IJSS sin atender la duda |
| 28 | "qui peut me répondre à questions de congés" / "¿quién se encarga de la nómina?" / "who handles training?" | Directorio | Responde con la PERSONA del directorio (congés→Sophie Martin; nómina→Camille Dubois; formación→Nadia Benali) con correo y teléfono — antes respondía contenido sin decir a quién contactar |
| 29 | Conversación: "qui peut me répondre à questions de congés" → "qui peut m'aider avec ça ?" · "¿cuántos días de vacaciones?" → "¿y si estoy de baja?" · "What is the SMIC?" → "and what about overtime?" | Contexto multi-turno | La 2ª pregunta CONECTA con el tema anterior ("ça"/"y si"/"what about" → mismo tema, misma persona, baja genera vacaciones...) — antes cada pregunta se respondía aislada |

---

## 10. Paso 8 — Validación legal y disclaimers ⏳ (pendiente)

- **Revisión por RR.HH. y/o jurídico** del contenido de la base de conocimientos antes de publicar.
- El agente incluye siempre el disclaimer: *"Información general basada en la normativa vigente; no constituye asesoría legal. Consulta a RR.HH. para tu caso concreto."*
- Criterios de **escalamiento a humano**: despidos, sanciones, acoso, conflictos, reclamos de pago individuales.
- **Privacidad (RGPD):** el agente no pide ni guarda datos personales.

---

## 11. Paso 9 — Desplegar y mantener ⏳ (pendiente)

- Elegir el canal (Teams/Slack/Telegram/web).
- **Calendario de actualización** de la base de conocimientos (y de su `Vigencia`):
  - SMIC: revalorizaciones (típicamente 1 de enero y 1 de agosto).
  - Reformas del Code du travail: seguimiento de legifrance / travail-emploi.gouv.fr.
  - Convenio colectivo: cambios negociados, nuevo IDCC.
- Al revisar una ficha: actualizar `Última revisión` y `Vigencia` en su cabecera.
- Monitoreo: registrar consultas sin respuesta para mejorar la base.

---

## 12. Estado actual del proyecto

| Paso | Estado |
|---|---|
| 1. Objetivo y alcance (incl. exclusividad RH) | ✅ Hecho |
| 2. Base de conocimientos con vigencia y fuentes | ✅ Hecho (trilingüe es/fr/en) |
| 3. Identidad, look & feel y preguntas sugeridas | ✅ Hecho |
| 4. Reglas de fuentes, anti-alucinación y exclusividad | ✅ Hecho (respuesta primero, fuentes al final; genéricas → recordatorio) |
| 5. Arquitectura (Fases A→C) | ✅ Definida; **Fase A y Fase B (RAG) implementadas** |
| 6. Prototipo | ✅ Funcional (CLI + RAG + web) |
| 6b. **App web de chat** | ✅ Funcional en `http://127.0.0.1:8787` |
| 7. Pruebas con casos reales | ✅ 27 casos documentados + verificaciones ad-hoc |
| 8. Validación legal | ⏳ Pendiente (revisar traducciones FR/EN por RR.HH.) |
| 9. Despliegue y mantenimiento | ⏳ Pendiente (Fase C) |

**Estado actual (v1.27):** KB **102 secciones** (34/idioma), **9 chips** de Fase 1 con contenido,
**directorio de contactos** (7 personas, Enterprise 1X) con derivación automática, LLM
**DeepSeek** activo (~1.5 s), avatar propio, `verificar.py` + `backup_proyecto.bat`.

### Refinamientos recientes (v1.6 → v1.27 — historial completo en [§13](#13-historial-de-versiones))

- **v1.6:** base de conocimientos traducida a **es/fr/en**; respuestas en el **idioma de la
  consulta** (con selección automática de la versión traducida); formato **respuesta primero,
  fuentes al final**; layout web: explicación → preguntas sugeridas → respuestas.
- **v1.7:** scroll de la web anclado: la **pregunta del usuario** queda arriba y la respuesta
  comienza justo debajo.
- **v1.8:** consultas **genéricas** (matemáticas, fecha, hora, saludos...) → recordatorio de
  exclusividad RH (`PATRONES_FUERA_ALCANCE`, evaluado antes de la recuperación).
- **v1.9:** **respuestas concretas**: podado de relevancia (`FACTOR_RELEVANCIA = 0.60`) — se
  descartan secciones por debajo del 60 % de la mejor puntuación.
- **v1.10:** **bonus por coincidencia en el título** (Fase B): las secciones cuyo título
  contiene términos de la consulta puntúan +0.10 — las que solo los mencionan en el cuerpo
  (p. ej. "convention collective" como campo del recibo) ya no se cuelan.
- **v1.11:** **sección de contacto con RR.HH./CSE** añadida a la KB (es/fr/en) y **freno de
  respuesta débil** (`MIN_SCORE_TOP = 5`): si la mejor sección no puntúa lo suficiente, el
  agente dice "No encontré información... prefiero no responder sin una fuente" en lugar de
  mostrar secciones tangenciales.
- **v1.12:** **idioma por palabras completas** (nunca subcadenas) + **palabras de idioma** en
  las claves; y **peticiones de idioma**: "¿puedes responder en español?" → responde EN ESE
  IDIOMA confirmando que sí puede y sugiere una pregunta.
- **v1.13:** **tolerancia a acentos y plurales** en `tokenizar()` (normaliza tokens:
  "días" = "dias", "laborales" = "laboral") + sección **"¿Qué son los días laborables y
  hábiles en Francia?"** (jours ouvrés vs ouvrables) en la KB es/fr/en.

### Cómo reanudar el proyecto (quick start)

```bash
cd "C:\Users\NES\Nestor RH"

# 1) Web con LLM (DeepSeek) — RECOMENDADO (la clave la lee del .bat)
.venv/Scripts/python.exe agente/arrancar_con_llm.py --port 8787   # → http://127.0.0.1:8787
#    (o doble clic en iniciar_web_con_llm.bat)

# 2) Web sin LLM (respuestas inmediatas con fragmentos + fuentes)
.venv/Scripts/python.exe agente/app_web.py

# 3) CLI — Fase A (sin dependencias)
python agente/nestor_rh.py "¿cuántos días de vacaciones me corresponden?"

# 4) Verificar que todo funciona (tras reconstruir o si algo falla)
python verificar.py
```

---

### 🛠️ Reconstruir desde cero (guía completa, en caso de falla)

Si el proyecto se pierde o se corrompe, sigue estos pasos **en orden**. Los archivos
críticos NO se regeneran solos: `base_conocimientos/`, `agente/*.py`, `system_prompt.md`,
`avatar.png` y `iniciar_web_con_llm.bat` deben restaurarse de una **copia de seguridad**
(ver [Backup](#backup) al final) o reconstruirse con este documento.

**Paso 0 — Pre-requisitos (Windows 10):**
- **Python 3.11** gestionado con **uv** (el `pip` del sistema no existe en esta máquina;
  el Python del sistema es *externally managed*). Verificar: `uv --version`.
- **git-bash (MSYS)** como shell (los comandos del readme usan sintaxis POSIX).
- Navegador Edge/Chrome para la web.

**Paso 1 — Crear la carpeta y el entorno virtual:**
```bash
mkdir "C:\Users\NES\Nestor RH" && cd "C:\Users\NES\Nestor RH"
uv venv .venv
# ⚠️ La app NO necesita paquetes externos (solo biblioteca estándar).
# requirements.txt es OPCIONAL (Fase B avanzada: fastembed para embeddings reales):
#   uv pip install --python .venv/Scripts/python.exe -r requirements.txt
#   (si onnxruntime falla con "DLL load failed" → instalar Microsoft Visual C++
#    Redistributable x64 2019+; mientras tanto la app usa TF-IDF automáticamente)
```

**Paso 2 — Restaurar/crear la estructura:**
```
Nestor RH/
├── readme.md, requirements.txt, verificar.py, backup_proyecto.bat
├── iniciar_web_con_llm.bat   ← ⚠️ con la API key (ver Paso 4)
├── base_conocimientos/{es,fr,en}/01_..04_.md   (34 secciones/idioma, ver Paso 2 del readme)
└── agente/{nestor_rh.py, nestor_rh_rag.py, app_web.py, arrancar_con_llm.py,
           system_prompt.md, avatar.png, avatar.svg}
```

**Paso 3 — Base de conocimientos:** restaurar las 12 fichas (4 × 3 idiomas). Si se crean
de nuevo, mantener: cabecera `>` con `Área | Última revisión | Vigencia | Responsable` y
`Fuente oficial | Verificación`; secciones `## Título` en **la misma posición** en los 3
idiomas; solo fuentes oficiales FR (legifrance, service-public, travail-emploi, code.travail,
ameli). Contenido mínimo de las 34 secciones: ver la lista del [Paso 2](#4-paso-2--construir-la-base-de-conocimientos-hecho).

**Paso 4 — Clave de la API (DeepSeek):** crear `iniciar_web_con_llm.bat` con el formato:
```bat
@echo off
set PHR_LLM_API_KEY=sk-XXXXXXXX   ← TU clave (solo aquí; nunca en respuestas/readme/chats)
set PHR_LLM_BASE_URL=https://api.deepseek.com/v1
set PHR_LLM_MODEL=deepseek-chat
cd /d "%~dp0"
.venv\Scripts\python.exe agente\arrancar_con_llm.py --port 8787
```
El lanzador `arrancar_con_llm.py` lee las variables del .bat y arranca la web **sin pasar
la clave por la línea de comandos** (no aparece en logs ni en el historial).

**Paso 5 — Directorio de contactos (Enterprise 1X, ficticios):** está en `CONTACTOS` +
`CONTACTO_GENERAL` dentro de `agente/nestor_rh.py` (y replicado en la sección de contacto
de la KB). Si se reconstruye el código, restaurar esta tabla:

| Tema | Nombre | Cargo (es) | Correo | Teléfono |
|---|---|---|---|---|
| Nómina y recibos | Camille Dubois | Responsable de nómina y recibos de pago | paie@enterprise1x.fr | +33 1 84 88 12 01 |
| Asuntos administrativos | Thomas Lefèvre | Encargado de asuntos administrativos | administratif@enterprise1x.fr | +33 1 84 88 12 02 |
| Formación / onboarding | Nadia Benali | Responsable de formación y recepción de nuevos empleados | formation@enterprise1x.fr | +33 1 84 88 12 03 |
| Asuntos disciplinarios | Julien Moreau | Referente de asuntos disciplinarios | discipline@enterprise1x.fr | +33 1 84 88 12 04 |
| Asuntos legales | Isabelle Rousseau | Jurista en derecho laboral | juridique@enterprise1x.fr | +33 1 84 88 12 05 |
| Acuerdos y convenciones | Antoine Girard | Encargado de acuerdos y convenciones colectivas | conventions@enterprise1x.fr | +33 1 84 88 12 06 |
| Contacto general | Sophie Martin | Responsable de Recursos Humanos | rh@enterprise1x.fr | +33 1 84 88 12 00 |

**Paso 6 — Arrancar y verificar:**
```bash
python verificar.py                 # ✅/❌ archivos, clave, KB (102 secciones), funciones, API
#   (--sin-web si el servidor no está corriendo todavía)
.venv/Scripts/python.exe agente/arrancar_con_llm.py --port 8787
```
La verificación comprueba: archivos esenciales, formato de la clave (sin mostrarla), módulos
importan, KB = 102 secciones (34/idioma) con fuentes oficiales, saludos/identidad/exclusividad,
contactos (los 7), expansión de "boletín de pago", pipeline local y (si hay servidor) los 9
chips, congés, SMIC, saludo, exclusividad, fallback de contactos y LLM activo.

**Paso 7 — Comprobación rápida manual:** abrir `http://127.0.0.1:8787` y probar:
`bonjour` (presentación FR), chip "Compréhension des IJSS", `What is the SMIC?`,
`si tengo una duda sobre el boletin de pago que debo hacer` (debe derivar a Camille Dubois).

**Backup (prevenir):** doble clic en **`backup_proyecto.bat`** → crea en el Escritorio un ZIP
con el código y la KB (excluye `.venv`, `__pycache__` y el `.bat` con la clave — este último
guárdalo aparte y a mano). Frecuencia recomendada: tras cada versión (v1.x).

### Siguientes pasos (hoja de ruta)

1. **Validar contenido con RR.HH.** (Paso 8): revisar las traducciones FR/EN de la base de
   conocimientos y actualizar `Última revisión`/`Vigencia` si cambia algo.
2. **Activar embeddings reales**: instalar el *Microsoft Visual C++ Redistributable (x64,
   2019+)* → `fastembed` se activa solo y mejora la recuperación semántica.
3. **Conectar un LLM**: `PHR_LLM_API_KEY` + `PHR_LLM_BASE_URL` + `PHR_LLM_MODEL` (API
   compatible OpenAI) u `OLLAMA_MODEL` (Ollama local). Mejora la redacción final manteniendo
   las citas `[1],[2]…` y las fuentes al final.
4. **Fase C — canal de chat**: desplegar en Teams/Slack/Telegram o servir la web en red
   interna; conectar con sistemas de RR.HH.; monitorear consultas sin respuesta para mejorar
   la base.

---

## 13. Historial de versiones

| Versión | Fecha | Cambios |
|---|---|---|
| v1.0 | 2026-08-06 | Creación del proyecto: estructura de carpetas, readme guía, base de conocimientos (4 fichas), system prompt inicial, prototipo Fase A con búsqueda por palabras clave + sinónimos ES↔FR. |
| v1.1 | 2026-08-06 | Fuentes obligatorias en cada respuesta; cabeceras estándar con `Vigencia`/`Última revisión`; control de vigencia con advertencias; política anti-alucinación; recordatorio de exclusividad RH para consultas fuera de tema; nombre oficial del agente (**Néstor**); look & feel con bienvenida y 6 preguntas sugeridas seleccionables por número; documentación de los nuevos pasos en este readme. |
| v1.2 | 2026-08-06 | Agente renombrado a **My Pocket RH Assistant**; soporte multilingüe **ES/FR/EN**: detección del idioma de la consulta, sinónimos en tres idiomas y mensajes (bienvenida, exclusividad, avisos, despedida) en el idioma del usuario. |
| v1.3 | 2026-08-06 | **Fase B (RAG)** implementada: `agente/nestor_rh_rag.py` con recuperación semántica híbrida (fastembed multilingüe con respaldo TF-IDF puro), generación con LLM (API compatible OpenAI u Ollama) con citas obligatorias de fuentes, `--dry-run`, fallbacks y `PHR_DEBUG`; `requirements.txt` + entorno virtual `.venv`; sinónimos ampliados (embarazada, despedir, pago...) y detección de temas RH con términos inequívocos (`TERMINOS_RH`). |
| v1.4 | 2026-08-06 | **Aplicación web de chat** (`agente/app_web.py`): servidor sin dependencias (biblioteca estándar), interfaz con bienvenida y 6 preguntas sugeridas, indicador de escritura, enlaces a fuentes, API `POST /api/consulta` (respuesta + idioma + backend + estado LLM); documentada en el Paso 6. |
| v1.5 | 2026-08-06 | **Francés como idioma por defecto**: detección de idioma sin pistas → francés; preguntas sugeridas y bienvenida en francés (banner CLI y web), indicando que se puede consultar en los tres idiomas FR/ES/EN; interfaz web francés-primero (subtítulo, placeholder, botón, pie de página). |
| v1.6 | 2026-08-06 | **Respuestas en el idioma de la consulta**: base de conocimientos traducida a **es/fr/en** (26 secciones por idioma); selección automática de la versión en el idioma de la consulta (incluso si la sección no estaba entre las recuperadas). **Formato de respuesta**: la respuesta va PRIMERO y las **fuentes al final** (URL + revisión + vigencia), con etiquetas y avisos en el idioma de la consulta. **Nuevo layout web**: explicación del agente → preguntas sugeridas → espacio de respuestas. |
| v1.7 | 2026-08-06 | **UX de scroll en la web**: al llegar la respuesta, la ventana se ancla mostrando la **pregunta del usuario en el top** y el **inicio de la respuesta justo debajo** (antes quedaba al fondo, mostrando las fuentes, y había que buscar la pregunta). |
| v1.8 | 2026-08-06 | **Detección de consultas genéricas**: patrones de matemáticas (3+3, cuánto es 5+5...), fecha/calendario (qué día es, what day is...), hora, saludos, identidad y cortesía → el agente responde SIEMPRE con el recordatorio de exclusividad RH (antes, la recuperación semántica de la Fase B podía devolver contenido RH para estas consultas). |
| v1.9 | 2026-08-06 | **Respuestas concretas (podado de relevancia)**: se descartan las secciones cuya puntuación esté por debajo del 60 % de la mejor (`FACTOR_RELEVANCIA`), en la Fase A y en la recuperación híbrida de la Fase B — una consulta como "cuántas horas de trabajo por semana" ya no arrastra secciones ajenas (contratos, recibo); las consultas que sí necesitan varias secciones (p. ej. congés payés + indemnización) las conservan. |
| v1.10 | 2026-08-06 | **Bonus por coincidencia en el título** (recuperación Fase B): una sección cuyo título contiene términos de la consulta está SOBRE el tema y recibe +0.10 en la puntuación híbrida; las que solo mencionan el término en el cuerpo (p. ej. "convention collective" como campo obligatorio del recibo) dejan de colarse en la respuesta. |
| v1.11 | 2026-08-06 | **Nueva sección de contacto** en la KB (es/fr/en): "¿Cómo contactar con RR.HH. y con los representantes del personal?" (e-mail, teléfono, CSE, confidencialidad). **Freno de respuesta débil**: si la mejor sección no alcanza `MIN_SCORE_TOP = 5` (sobre la consulta expandida), el agente admite "No encontré información sobre eso... prefiero no responder sin una fuente" en vez de devolver secciones tangenciales (antes, "¿quién es el director de RRHH?" devolvía la sección del convenio). |
| v1.12 | 2026-08-06 | **Idioma corregido y peticiones de idioma**: la detección de idioma ahora compara PALABRAS COMPLETAS (no subcadenas — "des" fr ya no se cuela en "pueDES", "me" en no lo hace en "perMEso") y añade las palabras de idioma ("español", "français", "english"...). Nueva capacidad: si el usuario pide responder en otro idioma, el agente responde EN ESE IDIOMA confirmando que puede y sugiere una pregunta ("¡Sí! Puedo responder en español..."). |
| v1.13 | 2026-08-06 | **Tolerancia a acentos y plurales**: `tokenizar()` normaliza los tokens (sin acentos, plural simple: "días"/"dias" → "dia", "laborales" → "laboral") — las consultas escritas sin acentos ya encuentran su sección. **Nueva sección** "¿Qué son los días laborables y hábiles en Francia?" (jours ouvrés/ouvrables, es/fr/en) + sinónimos de días laborables/hábiles. |
| v1.14 | 2026-08-06 | **Ollama conectado** (LLM local): instalado vía winget, modelos descargados (`qwen2.5:7b` recomendado). Prompt de sistema mejorado: idioma de respuesta inyectado EXPLÍCITAMENTE (el modelo ya no mezcla idiomas), prohibición de rechazos en temas RH, brevedad (máx. ~90 palabras), y el LLM ya no escribe su propio bloque de fuentes (las añade el sistema al final, con el aviso legal en el idioma de la consulta). `keep_alive=30m`, `temperature=0.2` y **`OLLAMA_FLASH_ATTENTION=1`** (clave en CPU: de ~65 s a ~20-30 s por respuesta). |
| v1.15 | 2026-08-06 | **LLM local desactivado por defecto (rendimiento)**: en esta máquina (CPU, sin GPU) el LLM tarda 20-40 s por respuesta, así que la app vuelve a responder **al instante (~20 ms)** con fragmentos y fuentes verificadas. Ollama queda **instalado y configurado** (modelos descargados) — reactivar con `OLLAMA_MODEL=qwen2.5:7b OLLAMA_FLASH_ATTENTION=1 .venv/Scripts/python.exe agente/app_web.py`, o usar una API en la nube (`PHR_LLM_API_KEY` + `PHR_LLM_BASE_URL` + `PHR_LLM_MODEL`) para respuestas LLM rápidas. |
| v1.16 | 2026-08-06 | **LLM en la nube conectado (API DeepSeek)**: respuestas redactadas por el modelo `deepseek-chat` en **~1.5 s** (los 3 idiomas verificados), con citas [n], fuentes y aviso legal al final. La clave vive SOLO en `iniciar_web_con_llm.bat`; nuevo lanzador `agente/arrancar_con_llm.py` que la lee del .bat sin exponerla en la línea de comandos ni en logs. |
| v1.17 | 2026-08-06 | **Preguntas sugeridas = casos de uso de Fase 1** (matriz de síntesis del cliente, columna « Opportunité »): 6 → **11 chips** ("Répondre aux questions sur les congés", "Compréhension des IJSS", ...). Fix `es_tema_rh` para reconocerlos como RH (ampliación de `TERMINOS_RH` con formas FR normalizadas) y **protección de acrónimos en `tokenizar()`** (IJSS ya no se convierte en "ijs"; SMIC/RH intactos). Los chips sin contenido en la KB responden el honesto "no encontré información" (nunca exclusividad) — el contenido llegará con la ingesta de documentos de referencia. |
| v1.18 | 2026-08-06 | Se eliminan los chips 5 ("Réponses sourcées") y 7 ("Disponible 24h/24 (mobile + intranet)"): **11 → 9 chips** sugeridos. |
| v1.19 | 2026-08-06 | **Saludos → presentación del asistente** en el idioma del saludo: "hola/bonjour/hello/hi/buenos días/good morning/salut/comment ça va..." (26 formas en 3 idiomas) → el agente se presenta, lista sus temas y **invita a usar las preguntas sugeridas o escribir una pregunta RH**. `es_saludo()` devuelve el IDIOMA del propio saludo (arregla "good morning" que caía en francés por defecto). Fix importante: los saludos ya NO se marcan como fuera de alcance — antes "hola, ¿cuántas vacaciones?" se bloqueaba con exclusividad; ahora responde contenido. |
| v1.20 | 2026-08-06 | **Nueva sección de jubilación (retraite)** en la KB (es/fr/en, ficha 01): edad legal por año de nacimiento (reforma 2023: 62→64 años), taux plein a los 67, 172 trimestres (43 años), carreras largas (58-63). Nuevo tema `jubilacion` en SINONIMOS + TERMINOS_RH ampliado. Responde en los 3 idiomas, incluso con erratas ("que est l'age pour se retrete...") — antes: "no encontré información". KB: 84 → 87 secciones (29/idioma). |
| v1.21 | 2026-08-06 | **KB ampliada para que los 9 chips de Fase 1 tengan contenido** (es/fr/en): +4 secciones — *Absences et autorisations d'absence* (eventos familiares art. L.3142-1, injustificadas), *IJSS* (CPAM, 50 %, carencia 3 días, subrogación), *Procédures RH courantes* (congés, arrêt maladie, dossier individuel, fin de contrato) y *Compteurs RH* (RTT, CET, repos compensateurs). Temas SINONIMOS ampliados (baja += absence/ijss; jornada += rtt/cet/compteur). **Los 9 chips responden con contenido** (verificado 24/24). KB: 87 → 99 secciones (33/idioma). |
| v1.22 | 2026-08-08 | **Auditoría de fuentes oficiales** (docs del cliente: "Fuentes de información" + "Bulletin de paie 2026 modèle conforme"): todas las fuentes de la KB son oficiales (legifrance, service-public, + nuevas code.travail.gouv.fr y travail-emploi.gouv.fr en cabeceras). **Contenido actualizado a las reformas 2024/2025**: congés adquiridos durante arrêt maladie (24 días/año no profesional, 2,5 días/mes sin límite AT/MP, reporte 15 meses, retroactivo 1/12/2009); complemento empleador IJSS corregido a **90 % (30 días) → 66,66 % (2/3)** con carencia de 7 días (0 AT/MP); bulletin: **net social** (obligatorio desde 2023) y conservación sin límite. Fix: las respuestas muestran TODAS las URLs oficiales de la cabecera (antes solo la primera). Revisión de fichas 01/03/04: 2026-08-08. |
| v1.23 | 2026-08-09 | **Preguntas de identidad → presentación del asistente**: "qui est vous / qui es-tu / who are you? / ¿quién eres? / what can you do?..." ya NO responden con el mensaje de exclusividad (cuya primera frase "Cela sort de mon domaine" no aplicaba a preguntas sobre el propio agente) — ahora el agente SE PRESENTA en el idioma de la pregunta. `es_identidad()` (PATRONES_IDENTIDAD fr/es/en) evaluado tras el saludo y antes de la exclusividad. Fix de `es_saludo()`: requiere haber eliminado AL MENOS un saludo (antes "who are you?", todo stopwords, se confundía con un saludo francés). |
| v1.24 | 2026-08-09 | **Avatar en la cabecera**: el emoji 🤝 se sustituye por una ilustración SVG (mujer profesional sonriente, `agente/avatar.svg`, 96×96) incrustada como data URI base64 (sin peticiones externas, funciona offline). CSS `.avatar` (38 px, circular). Para usar una foto real basta con reemplazar `agente/avatar.svg` por la imagen. |
| v1.25 | 2026-08-09 | **Avatar con la imagen del usuario** (PNG 145×184): `agente/avatar.png` tiene prioridad sobre el SVG; `app_web.py` la sirve como data URI `image/png` y el CSS añade `object-fit: cover` (recorte circular sin deformar). Para cambiar la imagen: reemplazar `agente/avatar.png` y reiniciar. |
| v1.26 | 2026-08-09 | **Directorio de contactos "Enterprise 1X"** (ficticios): 7 personas — nómina (Camille Dubois), administrativo (Thomas Lefèvre), formación/onboarding (Nadia Benali), disciplinario (Julien Moreau), legal (Isabelle Rousseau), convenios (Antoine Girard) + general (Sophie Martin), cada uno con cargo, correo `@enterprise1x.fr` y teléfono +33. **Nuevo fallback**: cuando una consulta RH no tiene contenido en la KB, el agente deja de decir solo "no encontré información" y **deriva a la persona responsable** (nombre, cargo, correo y teléfono) según el tema (`contacto_para()` + `mensaje_contacto()`). El directorio también se añadió a la sección de contacto de la KB (es/fr/en), así la app puede responder "¿quiénes son los contactos?" con contenido. |
| v1.27 | 2026-08-09 | **Respuesta satisfactoria para dudas sobre el boletín de pago**: tema `nomina` ampliado (boletin/bulletin/recibo/paie/payslip) — antes "boletín de pago" (español) no coincidía con los títulos "bulletin de paie" (francés) y la consulta del usuario respondía con SMIC/IJSS en lugar de atender la duda; títulos ES/EN de la ficha 03 en español/inglés ("boletín de pago"/"payslip"); **nueva sección FAQ en 03 (es/fr/en)**: "Tengo una duda sobre mi boletín de pago, ¿qué hago?" — explica qué contiene el boletín, distingue dudas generales (las responde el asistente) de dudas sobre el boletín propio (deriva a **Camille Dubois**, servicio de nómina, con correo y teléfono) y recuerda el derecho a copia/reemisión. KB: 99 → 102 secciones (34/idioma). |
| v1.28 | 2026-08-09 | **Guía de reconstrucción desde cero**: readme actualizado a v1.27 (estructura con los archivos nuevos, fuentes auditadas, 34 secciones/idioma, 9 chips, casos de prueba 1-27, estado actual, directorio de contactos completo, quick start con `arrancar_con_llm.py`). Nuevos archivos: **`verificar.py`** (verificación de instalación: archivos, clave sin exponerla, KB 102 secciones, funciones, contactos, API web) y **`backup_proyecto.bat`** (backup de un clic a ZIP en el Escritorio, excluye `.venv`/`__pycache__`/el `.bat` con la clave). |
| v1.29 | 2026-08-09 | **"¿Quién se encarga...?" → directorio**: `es_peticion_contacto()` detecta consultas que piden una PERSONA — "qui peut me répondre / qui s'occupe / qui contacter / comment contacter / who handles / who can I contact / ¿quién se encarga? / ¿con quién hablo? / ¿cómo contacto?"... (FR/ES/EN) — y responde con la **persona del directorio Enterprise 1X** para ese tema (paie→Camille, formación→Nadia, disciplinario→Julien...) o el **contacto general** si no hay tema específico (p. ej. congés → Sophie Martin). Antes, "qui peut me répondre à questions de congés" respondía contenido de congés sin decir a quién contactar. `mensaje_directorio()` con etiqueta de tema por idioma. |
| v1.30 | 2026-08-09 | **Memoria de conversación (multi-turno)**: la app "conecta" preguntas sobre el mismo tema. `es_followup()` detecta continuaciones (anáforas "ça/eso/it", "y si / et si / what about", "luego/then/aussi", o preguntas muy cortas que empiezan con conector "y/et/and") y `unir_contexto()` las **fusiona con el tema de la consulta anterior** antes de razonar; `tema_contexto()` extrae el tema del hilo (claves del contacto o tokens clave). Aplicado en `app_web.py` (estado `_contexto` por conversación). Ejemplos verificados: "qui peut me répondre à questions de congés" → "qui peut m'aider avec ça ?" responde la MISMA persona (Sophie Martin); "¿cuántos días de vacaciones?" → "¿y si estoy de baja?" responde que la baja genera vacaciones (reforma 2024). Las preguntas nuevas completas ("What is the SMIC?") NO se contaminan con el contexto previo. |
| v1.31 | 2026-08-09 | **Guion de demostración**: `demo_preguntas.md` con **25 preguntas validadas contra la app real** (en orden) que muestran todas las funcionalidades: apertura/identidad (3), contenido + fuentes (4), **encadenado de preguntas** con memoria de conversación (6), **contactos del directorio** por tema (7), y **guardrails** (5: exclusividad, genéricas, petición de idioma, anti-alucinación). Validación: 25/25 OK en vivo. |
| v1.32 | 2026-08-09 | **Guion en PDF**: `demo_preguntas.pdf` generado con reportlab (instalado en el venv) a partir del markdown — 2 páginas A4 con tablas estilizadas (cabeceras índigo, filas alternadas, preguntas en Courier), sin emojis (fuentes estándar) y con las flechas "→" adaptadas. Verificado con pypdf: 25 preguntas, 5 bloques y contactos presentes. |
| v1.33 | 2026-08-09 | **Fix "net social" (alucinación corregida)**: "What is the net social?" respondía "no es un término estándar" — el LLM inventaba porque ninguna sección con "net social" en el TÍTULO pasaba el umbral de recuperación (kw=2 < 5). Fixes: (1) **nueva sección "Net social"** en la KB (es/fr/en) con el término en el título (neto tras cotizaciones, antes de impuesto, obligatorio desde 1/1/2023, base de RSA/prime d'activité/aides au logement); KB: 102 → **105 secciones (35/idioma)**; (2) **regla 8 anti-contradicción** en `construir_sistema()` (el LLM ya no puede negar la existencia de términos franceses no vistos en los fragmentos); (3) fix de identidad FR: "c'est quoi **le net social**?" ya no se confunde con "¿quién eres?" (el patrón ahora exige referencia al asistente: toi/vous/cette app). Verificado: responde bien en ES/FR/EN. Demo actualizada (pregunta 7) y PDF regenerado. |

---

*Documento mantenido por: RR.HH. | Última actualización: 2026-08-09 (v1.27) | Reconstrucción: ver [🛠️ Reconstruir desde cero](#-reconstruir-desde-cero-guía-completa-en-caso-de-falla)*
