#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
My Pocket RH Assistant — Asistente de Recursos Humanos (prototipo Fase A)
=========================================================================

Proyecto: Nestor RH (carpeta `base_conocimientos/` = fuente de verdad).
Responde consultas de RR.HH. en ESPAÑOL, FRANCÉS e INGLÉS (idioma por
defecto: FRANCÉS) usando EXCLUSIVAMENTE la base de conocimientos local.
Reglas del agente:

1. ANTI-ALUCINACIÓN: nunca inventa respuestas; solo devuelve contenido
   presente en la base de conocimientos. Sin información -> lo dice.
2. FUENTES OBLIGATORIAS: cada respuesta muestra la fuente oficial (URL)
   y las fechas de revisión/vigencia de la ficha consultada.
3. CONTROL DE VIGENCIA: si una ficha está vencida o sin revisar, lo
   advierte explícitamente (útil para cifras que cambian: SMIC, mínimos).
4. EXCLUSIVIDAD DE TEMA: las consultas ajenas a RR.HH. reciben un
   recordatorio de que este asistente es exclusivo de Recursos Humanos.
5. MULTILINGÜE: detecta el idioma de la consulta (ES/FR/EN) y responde
   en ese idioma; la búsqueda usa sinónimos en los tres idiomas.

Sin dependencias externas (solo biblioteca estándar de Python).

Modos de uso:
    python nestor_rh.py                        # modo interactivo (chat)
    python nestor_rh.py "tu consulta aquí"     # consulta única (ES/FR/EN)

Variable de prueba (útil para validar el control de vigencia):
    NESTOR_HOY=2027-06-01 python nestor_rh.py "SMIC"

Fases siguientes (ver readme.md):
    Fase B: RAG con embeddings + LLM con citas.
    Fase C: integración con canales de chat y sistemas de RR.HH.
"""

import os
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE_DIR = Path(__file__).resolve().parent.parent
KB_DIR = BASE_DIR / "base_conocimientos"

# Puntuación mínima para considerar que una sección responde a la consulta
MIN_SCORE = 2

# Si la MEJOR sección no alcanza esta puntuación, el agente admite que no
# tiene información específica (evita responder con secciones tangenciales).
# Se mide sobre la consulta EXPANDIDA (sinónimos incluidos): una sección que
# responde de verdad suele puntuar ≥ 5 (p. ej. coincidencia en el título).
MIN_SCORE_TOP = 5

# Fracción de la mejor puntuación bajo la cual se descartan secciones poco
# relevantes (respuestas CONCRETAS: solo lo que realmente responde la pregunta)
FACTOR_RELEVANCIA = 0.60

# Palabras vacías (ES/FR/EN) que no aportan información al buscador
STOPWORDS = set("""
el la los las un una unos unas de del que qué cual cuál como cómo me mi mis es son
ser estoy está esta hay tengo tiene tener por para con sin sobre entre en a al y o u
no si se su sus cuanto cuántos cuántas cuantos cuantas hacer hago puedo puede pueden
quiero quiere saber sé debe debo deben what when where why how the is are do does i
you je tu le les des et sont pour avec dans sur comment combien quel quelle quels
quelles moi mon ma mes ton ta tes son sa ses ce cette ces il elle on nous vous ils
elles au aux qui dont ou quoi à d l j n t s c m qu être avoir fait faire peut peux
pourrais voudrais suis es sommes êtes étais était a an of to for with and or in on
at by from into through during before after about above below up down out off over
under again further then once here there all each every both few more most other
another such only own same so than too very just please tell give get need want
know am be been being was were had has have does did doing will would should can
could may might must shall this that these those it its him her them they we your
yours our ours their theirs mine his hers us who whom whose which many much some
any nor not if because until while as though although
""".split())

# Sinónimos ES <-> FR <-> EN para ampliar las consultas (detección de tema RH)
SINONIMOS = {
    "vacaciones": ["vacaciones", "vacacion", "conges", "congés", "payes", "payés",
                   "vacances", "feriado", "feriados", "asuntos propios", "dias libres",
                   "descanso", "descansar", "vacation", "vacations", "holiday",
                   "holidays", "leave", "days off", "rest",
                   "días laborables", "dias laborables", "dias laborales",
                   "días hábiles", "dias habiles", "jours ouvrés",
                   "jours ouvrables", "working days", "business days"],
    "nomina": ["nomina", "nómina", "nomine", "salaire", "salario", "sueldo", "paga",
               "pago", "pagar", "cobro", "cobrar", "remuneracion", "remuneración",
               "salarial", "payroll", "wage", "wages", "pay", "salary",
               "boletin", "boletín", "bulletin", "bulletins", "recibo", "recibos",
               "paie", "payslip", "payslips", "fiche de paie"],
    "recibo": ["recibo", "recibos", "bulletin", "paie", "fiche", "payslip", "boleta",
               "talon", "talón", "pay slip", "pay stub", "slip"],
    "convenio": ["convenio", "convenios", "convention", "collective", "colectivo",
                 "sindical", "sindicato", "sindicales", "acuerdo", "acuerdos", "idcc",
                 "negociacion", "negociación", "cse", "sindicatos", "agreement",
                 "collective agreement", "union", "unions"],
    "despido": ["despido", "despidos", "despide", "despedir", "despedido", "echan", "echar",
                "licenciement", "dimision", "dimisión", "renuncia", "preaviso", "preavis",
                "préavis", "indemnizacion", "indemnización", "indemnite", "indemnité",
                "dismissal", "dismiss", "fired", "fire", "layoff", "redundancy",
                "termination", "notice", "severance", "resignation", "quit"],
    "horas": ["horas", "heure", "heures", "extra", "extras", "extraordinarias",
              "complementarias", "supplementaires", "supplémentaires", "overtime",
              "extra hours", "working hours", "hours"],
    "contrato": ["contrato", "contratos", "contrat", "cdi", "cdd", "interim",
                 "intérim", "temporal", "indefinido", "contract", "permanent",
                 "temporary", "fixed-term"],
    "smic": ["smic", "salario minimo", "salario mínimo", "salaire minimum",
             "minimo", "mínimo", "minimum wage", "min wage", "minimum", "wage"],
    "jornada": ["jornada", "horaire", "horario", "horarios", "temps de travail",
                "tiempo de trabajo", "35", "working time", "work schedule",
                "workweek", "work week", "35-hour", "rtt", "cet",
                "compteur", "compteurs", "repos compensateurs", "solde", "soldes"],
    "baja": ["baja", "enfermedad", "enfermo", "enferma", "maladie", "arrêt", "arret",
             "incapacidad", "medico", "médico", "sick leave", "sick", "ill", "illness",
             "medical leave", "absence", "absences", "ausencia", "ausencias",
             "ijss", "autorisation", "autorización", "autorizacion", "ausente"],
    "maternidad": ["maternidad", "maternite", "maternité", "paternidad", "paternite",
                   "paternité", "maternity", "paternity", "parental", "embarazada",
                   "embarazado", "embarazo", "pregnant", "bebé", "bebe", "baby",
                   "nacimiento", "naissance", "hijo", "hija"],
    "prueba": ["prueba", "essai", "periodo de prueba", "período de prueba",
               "période d'essai", "probation", "trial period", "trial"],
    "jubilacion": ["jubilación", "jubilacion", "jubilarme", "jubilarse", "jubilado",
                   "jubilados", "retraite", "retraites", "retirer", "retiro",
                   "retirement", "retire", "retired", "retiring", "retirement age",
                   "edad de jubilación", "edad de retiro", "âge de départ",
                   "age de depart", "à la retraite"],
}

# Preguntas sugeridas que se muestran al iniciar (idioma por defecto: francés)
PREGUNTAS_SUGERIDAS = [
    # Casos de uso de Fase 1 (matriz de síntesis — columna « Opportunité », Phase 1)
    "Répondre aux questions sur les congés",
    "Répondre aux questions sur les absences",
    "Expliquer les règles conventionnelles",
    "Expliquer les droits des salariés",
    "Explication des procédures RH",
    "Compréhension des compteurs RH",
    "Compréhension des bulletins de salaire",
    "Compréhension des arrêts maladie",
    "Compréhension des IJSS",
]

BANNER = r"""
╔════════════════════════════════════════════════════════╗
║   🤝 My Pocket RH Assistant                            ║
╠════════════════════════════════════════════════════════╣
║  Bonjour ! Je suis votre assistant RH EXCLUSIF.        ║
║  ¡Hola! Soy tu asistente EXCLUSIVO de RR.HH.           ║
║  Hello! I'm your exclusive HR assistant.               ║
║                                                        ║
║  🗣 Interrogez-moi en 🇫🇷 🇪🇸 🇬🇧                        ║
║                                                        ║
║  💡 Essayez l'une de ces questions (tapez son n°) :    ║
║     1. Combien de jours de congés payés par an ?       ║
║     2. Que veut dire « net imposable » ?               ║
║     3. Quel est le SMIC actuel ?                       ║
║     4. Quelle convention collective s'applique ?       ║
║     5. Comment sont payées les heures sup. ?           ║
║     6. Que faire en cas d'arrêt maladie ?              ║
║                                                        ║
║  'aide/help/ayuda' thèmes · 'quitter' pour sortir     ║
╚════════════════════════════════════════════════════════╝
"""

# Términos RH inequívocos: bastan solos para clasificar la consulta como RH
TERMINOS_RH = {
    "trabajo", "trabajar", "empleo", "empleado", "empleados", "empresa", "puesto",
    "contrato", "contratación", "contratacion", "salario", "sueldo", "nómina", "nomina",
    "recibo", "recibos", "vacaciones", "vacacion", "convenio", "convenios", "despido",
    "baja", "permiso", "permisos", "horario", "horarios", "jornada", "licencia",
    "sindicato", "sindicatos", "smic", "preaviso", "indemnización", "indemnizacion",
    "laboral", "laborales", "cotización", "cotizacion", "teletrabajo", "horas",
    # términos FR/EN de los casos de uso de Fase 1 (forma normalizada de tokenizar)
    "reponse", "repons", "respuesta", "respuest", "sourcee", "source",
    "procedure", "procedimiento", "compteur", "ijss", "rh", "rrhh", "absences",
    "absence", "arrêt", "arret", "maladie", "conge", "conges", "congé",
    "bulletin", "paie", "salaire", "sourcées",
    # jubilación / retraite
    "jubilacion", "jubilarse", "jubilado", "retrait", "retirer", "retiro",
    "retirement", "retire", "pension", "retraite", "edad de jubilación",
    "taux plein", "trimestres", "trimestre", "cotizacion", "cotización",
}

# Frases típicas FUERA del ámbito RH (evitan falsos positivos del buscador)
FRASES_FUERA_ALCANCE = [
    "qué hora es", "que hora es", "what time is it", "what's the time", "whats the time",
    "quelle heure est",
    "cuéntame un chiste", "cuentame un chiste", "tell me a joke", "raconte-moi une blague",
    "un chiste", "a joke", "une blague",
]

# Patrones de consultas GENÉRICAS (matemáticas, fecha/hora, saludos, identidad...).
# Se comprueban ANTES de la recuperación: si aplican, el agente responde con el
# recordatorio de exclusividad RH (nunca con contenido de la base).
PATRONES_FUERA_ALCANCE = [
    # Aritmética pura (solo números y operadores): 3+3, 10-2, 4x5, 8/2, 3+3=...
    r"^\s*\d+\s*[+\-*/x×]\s*\d+\s*[=?\s]*$",
    # Matemáticas en lenguaje natural (con operación): cuánto es 3+3, what is 2+2...
    r"cu[áa]nto (es|son) \d+\s*[+\-*/x×]",
    r"how much is \d+\s*[+\-*/x×]",
    r"what is \d+\s*[+\-*/x×]",
    r"combien font \d+\s*[+\-*/x×]",
    r"\b(calcula|calcule|calculate|compute)\b",
    # Fecha / calendario
    r"qu[ée] d[ií]a (es|ser[áa]|fue)",
    r"qu[ée] fecha es", r"fecha de hoy", r"fecha actual", r"fecha del d[ií]a",
    r"what day is (it|today|tomorrow|now)",
    r"what('s| is) the date", r"today's date", r"today is",
    r"quel jour", r"date du jour", r"date d'aujourd'hui",
    # Hora (refuerzo de FRASES_FUERA_ALCANCE)
    r"qu[eé] hora (es|ser[áa])", r"what time", r"quelle heure",
    # Saludos y cortesía — LOS SALUDOS PUROS se gestionan con es_saludo()
    # (antes de la exclusividad); NO se marcan como fuera de alcance para no
    # bloquear consultas tipo "hola, ¿cuántas vacaciones me quedan?".
    # Identidad del agente — SE GESTIONA con es_identidad() (presentación),
    # NO como fuera de alcance: "qui es-tu" debe presentarse, no rechazarse.
    r"\b(gracias|merci|thanks|thank you)\b",
    # Agradecimientos y despedidas
    r"\b(gracias|thanks|thank you|merci)\b",
    r"\b(adi[oó]s|bye|goodbye|au revoir|chao)\b",
    # Otros genéricos
    r"\b(c[oó]mo est[aá]s|how are you|comment [cç]a va)\b",
]

# Peticiones de CAMBIO DE IDIOMA ("¿puedes responder en español?",
# "can you answer in english?", "peux-tu répondre en français ?").
# Devuelven el idioma solicitado; el agente confirma y sugiere una pregunta.
PATRONES_IDIOMA_SOLICITADO = [
    # → español
    (r"(puedes|podr[ií]as|vas a poder|quieres)\s+(responder|hablar|contestar)\s+(en\s+)?espa[ñn]ol", "es"),
    (r"(hablas|respondes|contestas|responde|contesta|habla|hablar)\s+(en\s+)?(espa[ñn]ol|castellano)", "es"),
    (r"en\s+espa[ñn]ol\s+por\s+favor", "es"),
    (r"(do|can|could)\s+you\s+(speak|answer|respond)\s+(in\s+)?spanish", "es"),
    # → francés
    (r"(peux[- ]tu|pourrais[- ]tu|vas[- ]tu)\s+(r[ée]pondre|parler)\s+(en\s+)?fran[çc]ais", "fr"),
    (r"(tu\s+parles|parles[- ]tu|r[ée]ponds[- ]moi|r[ée]ponds)\s+(en\s+)?fran[çc]ais", "fr"),
    (r"(puedes|podr[ií]as)\s+(responder|hablar|contestar)\s+(en\s+)?franc[eé]s", "fr"),
    (r"(hablas|respondes|habla|hablar)\s+(en\s+)?franc[eé]s", "fr"),
    (r"(do|can|could)\s+you\s+(speak|answer|respond)\s+(in\s+)?french", "fr"),
    # → inglés
    (r"(can|could)\s+you\s+(answer|respond|speak)\s+(in\s+)?english", "en"),
    (r"do\s+you\s+(speak|answer|respond)\s+(in\s+)?english", "en"),
    (r"(answer|respond|speak)\s+in\s+english", "en"),
    (r"(puedes|podr[ií]as)\s+(responder|hablar|contestar)\s+(en\s+)?ingl[eé]s", "en"),
    (r"(hablas|respondes|habla|hablar)\s+(en\s+)?ingl[eé]s", "en"),
]

# Mensajes del agente en los tres idiomas
MENSAJES = {
    "es": {
        "respuesta_base": "ℹ️ Respuesta basada únicamente en la base de conocimientos de la empresa (fuentes y fechas arriba).",
        "footer": "⚠️ Información general basada en la normativa vigente. No constituye asesoría legal. Consulta a RR.HH. para tu caso concreto.",
        "sin_resultados": """⚠️ No encontré información sobre eso en la base de conocimientos.

Para no darte datos incorrectos, prefiero **no responder sin una fuente verificada**.
Te sugiero consultar al equipo de RR.HH. o revisar el convenio colectivo de la empresa.""",
        "contacto_intro": """⚠️ No encontré información específica sobre eso en la base de conocimientos.

Para que te ayude directamente, contacta con:""",
        "contacto_outro": """Indica tu nombre, tu servicio y tu pregunta; recibirás respuesta en **48-72 h** laborables.
Si es urgente, acude a la oficina de RR.HH.""",
        "directorio_intro": "Sobre **{tema}**, la persona que puede responder tu consulta es:",
        "fuera_alcance": """🙅 Eso está fuera de mi alcance.

Soy **My Pocket RH Assistant**, el asistente **exclusivo de Recursos Humanos** de la empresa.
Solo puedo ayudarte con temas relacionados con RR.HH.:

• 🤝 Convenio colectivo y acuerdos sindicales
• 💶 Nómina y SMIC
• 🧾 Recibos de pago (bulletin de paie)
• 🏖️ Vacaciones y permisos
• ⚖️ Legislación laboral francesa (Code du travail)

Si tu consulta es de RR.HH., reformúlala y con gusto te ayudo. 😊""",
        "ayuda_temas": "🗂 Temas disponibles: convenio colectivo, nómina, recibos de pago, vacaciones, legislación laboral francesa.",
        "despedida": "¡Hasta pronto! 👋",
        "etiqueta_consulta": "🔎 Consulta:",
        "etiqueta_respuesta": "💬 **Respuesta:**",
        "etiqueta_fuentes": "📎 **Fuentes:**",
        "confirmar_idioma": "¡Sí! 😊 Puedo responder en **español**, francés o inglés. "
                            "¿Qué te gustaría saber? Por ejemplo: *«¿Cuántos días de "
                            "vacaciones me corresponden?»*",
        "saludo": """¡Hola! 😊 Soy **My Pocket RH Assistant**, tu asistente de Recursos Humanos.

Puedo ayudarte con el **convenio colectivo**, la **nómina**, los **recibos de pago**, las **vacaciones** y la **legislación laboral francesa**.

Puedes **usar las preguntas sugeridas** de arriba o **escribir tu pregunta sobre RR.HH.** directamente.

¿En qué puedo ayudarte?""",
        "aviso_vencida": "⚠️ Ficha VENCIDA ({fecha}): RR.HH. debe revisarla antes de usar esta información.",
        "aviso_sin_vigencia": "⚠️ Ficha SIN fecha de vigencia: confirmar con RR.HH. antes de responder.",
        "aviso_sin_revision": "⚠️ Sin revisión desde hace {dias} días: confirmar vigencia.",
    },
    "fr": {
        "respuesta_base": "ℹ️ Réponse fondée uniquement sur la base de connaissances de l'entreprise (sources et dates ci-dessus).",
        "footer": "⚠️ Information générale fondée sur la réglementation en vigueur. Ne constitue pas un conseil juridique. Pour votre cas concret, contactez les RH.",
        "sin_resultados": """⚠️ Je n'ai rien trouvé à ce sujet dans la base de connaissances.

Pour éviter de vous donner des données inexactes, je préfère **ne pas répondre sans source vérifiée**.
Je vous suggère de contacter l'équipe RH ou de consulter la convention collective de l'entreprise.""",
        "contacto_intro": """⚠️ Je n'ai pas trouvé d'information spécifique à ce sujet dans la base de connaissances.

Pour être aidé(e) directement, contactez :""",
        "contacto_outro": """Précisez votre nom, votre service et votre question ; réponse sous **48-72 h** ouvrées.
En cas d'urgence, rendez-vous au bureau des RH.""",
        "directorio_intro": "Pour **{tema}**, la personne qui peut vous répondre est :",
        "fuera_alcance": """🙅 Cela sort de mon domaine de compétence.

Je suis **My Pocket RH Assistant**, l'assistant **exclusif des Ressources Humaines** de l'entreprise.
Je ne peux vous aider que sur :

• 🤝 Convention collective et accords syndicaux
• 💶 Paie et SMIC
• 🧾 Bulletins de paie
• 🏖️ Congés et autorisations d'absence
• ⚖️ Législation du travail française (Code du travail)

Si votre question concerne les RH, reformulez-la et je serai ravi de vous aider. 😊""",
        "ayuda_temas": "🗂 Thèmes disponibles : convention collective, paie, bulletins de paie, congés, législation du travail française.",
        "despedida": "À bientôt ! 👋",
        "etiqueta_consulta": "🔎 Requête :",
        "etiqueta_respuesta": "💬 **Réponse :**",
        "etiqueta_fuentes": "📎 **Sources :**",
        "confirmar_idioma": "Oui ! 😊 Je peux répondre en **français**, espagnol ou anglais. "
                            "Que souhaitez-vous savoir ? Par exemple : *« Combien de jours "
                            "de congés payés par an ? »*",
        "saludo": """Bonjour ! 😊 Je suis **My Pocket RH Assistant**, votre assistant Ressources Humaines.

Je peux vous aider avec la **convention collective**, la **paie**, les **bulletins de paie**, les **congés** et la **législation du travail française**.

Vous pouvez **utiliser les questions suggérées** ci-dessus ou **écrire directement votre question RH**.

Comment puis-je vous aider ?""",
        "aviso_vencida": "⚠️ Fiche EXPIRÉE ({fecha}) : les RH doivent la réviser avant d'utiliser cette information.",
        "aviso_sin_vigencia": "⚠️ Fiche SANS date de validité : à confirmer avec les RH avant de répondre.",
        "aviso_sin_revision": "⚠️ Non révisée depuis {dias} jours : confirmer la validité.",
    },
    "en": {
        "respuesta_base": "ℹ️ Answer based solely on the company's knowledge base (sources and dates above).",
        "footer": "⚠️ General information based on current regulations. Not legal advice. For your specific case, contact HR.",
        "sin_resultados": """⚠️ I couldn't find information on that in the knowledge base.

To avoid giving you inaccurate data, I prefer **not to answer without a verified source**.
Please contact the HR team or check the company's collective agreement.""",
        "contacto_intro": """⚠️ I couldn't find specific information on that in the knowledge base.

To get direct help, contact:""",
        "contacto_outro": """Please include your name, department and question; they reply within **48-72 business hours**.
For urgent matters, visit the HR office.""",
        "directorio_intro": "For **{tema}**, the person who can answer your question is:",
        "fuera_alcance": """🙅 That's outside my scope.

I am **My Pocket RH Assistant**, the company's **exclusive Human Resources assistant**.
I can only help with HR-related topics:

• 🤝 Collective agreements and union topics
• 💶 Payroll and minimum wage (SMIC)
• 🧾 Payslip explanations (bulletin de paie)
• 🏖️ Holidays and leave
• ⚖️ French labor law (Code du travail)

If your question is HR-related, please rephrase it and I'll be happy to help. 😊""",
        "ayuda_temas": "🗂 Available topics: collective agreement, payroll, payslips, holidays, French labor law.",
        "despedida": "See you soon! 👋",
        "etiqueta_consulta": "🔎 Query:",
        "etiqueta_respuesta": "💬 **Answer:**",
        "etiqueta_fuentes": "📎 **Sources:**",
        "confirmar_idioma": "Yes! 😊 I can answer in **English**, Spanish or French. "
                            "What would you like to know? For example: *\"How many paid "
                            "vacation days per year?\"*",
        "saludo": """Hello! 😊 I'm **My Pocket RH Assistant**, your HR assistant.

I can help you with the **collective agreement**, **payroll**, **payslips**, **holidays** and **French labor law**.

You can **use the suggested questions** above or **type your HR question** directly.

How can I help you?""",
        "aviso_vencida": "⚠️ EXPIRED record ({fecha}): HR must review it before using this information.",
        "aviso_sin_vigencia": "⚠️ Record WITHOUT an expiry date: confirm with HR before answering.",
        "aviso_sin_revision": "⚠️ Not reviewed in {dias} days: confirm validity.",
    },
}

# Palabras clave para detectar el idioma de la consulta
CLAVES_IDIOMA = {
    "es": ["vacaciones", "nómina", "nomina", "recibo", "recibos", "convenio", "salario",
           "despido", "preaviso", "indemnización", "indemnizacion", "tengo", "estoy",
           "cuántos", "cuánto", "cómo", "qué", "el", "los", "las", "días", "dias",
           "horas", "baja", "hola", "gracias", "trabajo", "empresa", "smic",
           "español", "espanol", "castellano", "puedes", "hablas", "hablar"],
    "fr": ["congés", "conges", "salaire", "paie", "bulletin", "vacances", "convention",
           "combien", "comment", "quelle", "quel", "quels", "quelles", "bonjour", "merci",
           "est-ce", "mon", "ma", "mes", "les", "des", "je", "suis", "pourrais", "durée",
           "jours", "ouvrables", "heures", "travail", "entreprise", "emploi", "licenciement",
           "préavis", "indemnité", "moi", "période", "smic",
           "français", "francais", "frances", "peux", "parles", "parler"],
    "en": ["vacation", "holidays", "holiday", "payslip", "payroll", "salary", "wage",
           "overtime", "contract", "union", "agreement", "how", "what", "many", "much",
           "my", "me", "the", "sick", "leave", "days", "hello", "hi", "thanks", "please",
           "entitled", "minimum", "work", "company", "job", "termination", "notice",
           "severance", "probation", "smic",
           "english", "speak", "speaking", "can"],
}

PALABRAS_SALIR = {
    "es": {"salir", "adios", "adiós", "chao", "hasta luego", "hasta pronto"},
    "en": {"exit", "quit", "bye", "goodbye", "q", "see you"},
    "fr": {"quitter", "sortir", "au revoir", "adieu", "à bientôt"},
}

PALABRAS_AYUDA = {
    "es": {"ayuda", "?"},
    "en": {"help"},
    "fr": {"aide", "aidez"},
}


# ---------------------------------------------------------------- utilidades

def hoy() -> date:
    """Fecha actual, sobreescribible con NESTOR_HOY (para pruebas)."""
    try:
        return date.fromisoformat(os.environ.get("NESTOR_HOY", ""))
    except ValueError:
        return date.today()


def normalizar_termino(t: str) -> str:
    """Canoniza un token: sin acentos y con plural simple.

    'días'/'dias' → 'dia'; 'laborales' → 'laboral'; 'jours' → 'jour'.
    Así una consulta escrita sin acentos o en plural encuentra su sección
    aunque la base use "días" o "laboral". Solo se usa para COMPARAR;
    los textos que se muestran no cambian.
    """
    t = "".join(c for c in unicodedata.normalize("NFD", t)
                if not unicodedata.combining(c))
    if len(t) > 4 and t.endswith("es"):
        t = t[:-2]
    elif len(t) > 3 and t.endswith("s"):
        t = t[:-1]
    return t


def tokenizar(texto: str) -> set:
    """Tokens significativos (minúsculas, sin puntuación, sin stopwords),
    normalizados para que acentos y plurales no rompan las coincidencias.

    Los ACRÓNIMOS (palabras en mayúsculas, p. ej. IJSS, SMIC, RH) se conservan
    sin stemming: "IJSS" no debe convertirse en "ijs"."""
    acronimos = {t.lower() for t in re.findall(r"[A-ZÀ-Ý0-9]{2,}", texto)}
    return {t if t in acronimos else normalizar_termino(t)
            for t in re.findall(r"[a-zà-ÿ0-9]+", texto.lower())
            if t not in STOPWORDS}


def detectar_idioma(texto: str) -> str:
    """Detecta el idioma de la consulta: 'es', 'fr' o 'en'.

    Las claves se comparan como PALABRAS COMPLETAS (límites de palabra), no
    como subcadenas: así "des" (fr) no se cuela dentro de "pueDES" y "me"
    (en) no lo hace dentro de "perMEso".
    Idioma por defecto: 'fr' (francés) cuando no hay pistas suficientes;
    en caso de empate, se prefiere el francés.
    """
    baja = texto.lower()
    puntuaciones = {}
    for lang, claves in CLAVES_IDIOMA.items():
        puntuaciones[lang] = sum(
            1 for c in claves
            if re.search(r"\b" + re.escape(c) + r"\b", baja))
    mejor = max(puntuaciones, key=lambda l: (puntuaciones[l], l == "fr"))
    return mejor if puntuaciones[mejor] > 0 else "fr"


def expandir_consulta(consulta: str) -> set:
    """Tokens de la consulta + sinónimos (ES/FR/EN) del/los tema(s) RH detectado(s)."""
    toks = tokenizar(consulta)
    extra = set()
    baja = consulta.lower()
    for terminos in SINONIMOS.values():
        if any(t in baja for t in terminos):
            extra.update(tokenizar(" ".join(terminos)))
    return toks | extra


# ------------------------------------------------------- base de conocimientos

def parsear_cabecera(cabecera: str) -> dict:
    """Extrae URL(s) oficial(es), fecha de revisión y vigencia de la ficha."""
    urls = re.findall(r"https?://\S+", cabecera)
    def fecha(clave):
        m = re.search(rf"{clave}[:：]?\s*(\d{{4}}-\d{{2}}-\d{{2}})", cabecera)
        return m.group(1) if m else None
    return {
        "urls": urls,
        "revision": fecha("Última revisión"),
        "vigencia": fecha("Vigencia"),
    }


def avisos_vigencia(meta: dict, lang: str = "es") -> list:
    """Comprueba si la ficha está vencida o pendiente de revisión
    (mensajes en el idioma indicado)."""
    hoy_ = hoy()
    m = MENSAJES[lang]
    avisos = []
    if meta["vigencia"]:
        try:
            if hoy_ > date.fromisoformat(meta["vigencia"]):
                avisos.append(m["aviso_vencida"].format(fecha=meta["vigencia"]))
        except ValueError:
            pass
    else:
        avisos.append(m["aviso_sin_vigencia"])
    if meta["revision"]:
        try:
            dias = (hoy_ - date.fromisoformat(meta["revision"])).days
            if dias > 180:
                avisos.append(m["aviso_sin_revision"].format(dias=dias))
        except ValueError:
            pass
    return avisos


def cargar_base(directorio: Path):
    """Carga todos los .md de la carpeta (y subcarpetas de idioma) y los
    divide en secciones (##). Cada sección se etiqueta con su idioma
    ('es', 'fr', 'en') y un identificador estable (archivo|nº) que permite
    emparejar las versiones traducidas de una misma sección."""
    secciones = []
    subcarpetas = [p for p in sorted(directorio.iterdir()) if p.is_dir()]
    carpetas = subcarpetas if subcarpetas else [directorio]  # compatibilidad: archivos planos = español
    for carpeta in carpetas:
        lang = carpeta.name if carpeta != directorio else "es"
        for archivo in sorted(carpeta.glob("*.md")):
            texto = archivo.read_text(encoding="utf-8")
            partes = re.split(r"^##\s+(.+)$", texto, flags=re.M)
            cabecera = partes[0].strip()
            meta = parsear_cabecera(cabecera)
            i, idx = 1, 0
            while i < len(partes):
                idx += 1
                secciones.append({
                    "fuente": archivo.stem,
                    "titulo": partes[i].strip(),
                    "cuerpo": partes[i + 1].strip(),
                    "meta": meta,
                    "avisos": avisos_vigencia(meta),
                    "lang": lang,
                    "seccion_id": f"{archivo.stem}|{idx}",
                })
                i += 2
    return secciones


# ---------------------------------------------------------------- búsqueda

def puntuar(consulta_expandida: set, seccion: dict) -> int:
    """Los aciertos en el título pesan 3x más que los del cuerpo."""
    titulo = tokenizar(seccion["titulo"])
    cuerpo = tokenizar(seccion["cuerpo"])
    return 3 * len(consulta_expandida & titulo) + len(consulta_expandida & cuerpo)


def buscar(consulta: str, secciones, limite=3):
    expandida = expandir_consulta(consulta)
    puntuados = [(s, puntuar(expandida, s)) for s in secciones]
    puntuados = [(s, p) for s, p in puntuados if p >= MIN_SCORE]
    puntuados.sort(key=lambda x: x[1], reverse=True)
    # Podado relativo: descartar secciones muy por debajo de la mejor
    if puntuados:
        top = puntuados[0][1]
        puntuados = [(s, p) for s, p in puntuados if p >= FACTOR_RELEVANCIA * top]
    # Respuesta débil: admitir que no hay información específica
    if puntuados and puntuados[0][1] < MIN_SCORE_TOP:
        return []
    return [s for s, _ in puntuados[:limite]]


def es_fuera_alcance(consulta: str) -> bool:
    """¿La consulta es GENÉRICA (matemáticas, fecha/hora, saludos...) y no de RH?

    Se comprueba SIEMPRE antes de la recuperación, para que estas consultas
    reciban el recordatorio de exclusividad y nunca contenido de la base.
    """
    baja = consulta.lower()
    if any(f in baja for f in FRASES_FUERA_ALCANCE):
        return True
    return any(re.search(p, baja) for p in PATRONES_FUERA_ALCANCE)


# Saludos por idioma (se comparan SIN acentos y por palabra completa)
SALUDOS = {
    "fr": ["bonjour a tous", "bonsoir a tous", "bonjour", "bonsoir", "salut",
           "coucou", "allo", "bonne journee", "comment ca va", "ca va"],
    "en": ["good morning", "good afternoon", "good evening", "good day",
           "hello there", "hi there", "how are you doing", "how are you",
           "hello", "hi", "hey", "howdy"],
    "es": ["buenos dias", "buen dia", "buenas tardes", "buenas noches",
           "hola buenas", "que tal estas", "que tal", "como estas",
           "como estais", "como va", "hola", "buenas", "saludos"],
}


def _sin_acentos(t: str) -> str:
    """Elimina los acentos de un texto ('días' → 'dias')."""
    return "".join(c for c in unicodedata.normalize("NFD", t)
                   if not unicodedata.combining(c))


def es_saludo(consulta: str):
    """Si la consulta es SOLO un saludo, devuelve su idioma ('es'/'fr'/'en').

    Devuelve None si hay algo más detrás (p. ej. "hola, ¿cuántas vacaciones?").
    Requiere que se haya ELIMINADO al menos un saludo: así "who are you?" (todo
    stopwords, sin saludo real) no se confunde con un saludo en francés.
    El idioma sale del propio saludo, no de detectar_idioma: así "good morning"
    se detecta como inglés aunque ninguna clave de idioma lo reconozca.
    """
    baja = _sin_acentos(consulta.lower())
    for lang, saludos in SALUDOS.items():
        resto = baja
        quito = False
        for s in sorted(saludos, key=len, reverse=True):
            nuevo = re.sub(r"\b" + re.escape(s) + r"\b", " ", resto)
            if nuevo != resto:
                quito = True
            resto = nuevo
        if quito and tokenizar(resto) == set():
            return lang
    return None


# Preguntas sobre el propio asistente ("¿quién eres?", "what can you do?"...)
PATRONES_IDENTIDAD = {
    "fr": [
        r"^qui (est|es|etes|êtes)[- ]?(vous|tu|toi|ce robot|cette application|cette app)\b",
        r"\bqui es[- ]tu\b", r"\bqui (etes|êtes)[- ]vous\b",
        r"\bque (peux[- ]tu|pouvez[- ]vous) faire\b",
        r"\bque fais[- ]?(tu|vous)\b",
        r"\b(c'est quoi|qu'est[- ]ce que c'est)\b.*\b(toi|vous|tu|ce robot|cette app|cette application)\b",
        r"\bà quoi (tu sers|ça sert|ca sert)\b|\btu sers à quoi\b",
        r"\btu es qui\b|\bvous êtes qui\b|\bvous etes qui\b",
    ],
    "es": [
        r"\bqui[eé]n eres\b", r"\bquien sos\b", r"\bqui[eé]n es usted\b",
        r"\bqui[eé]n es (el|este|tu) (asistente|bot|robot|chatbot)\b",
        r"\bqu[eé] eres\b", r"\bqu[eé] puedes hacer\b",
        r"\bqu[eé] haces\b", r"\bqu[eé] hace (esta app|esta aplicacion|este asistente)\b",
        r"\bpara qu[eé] sirves\b",
        r"\bpara qu[eé] sirve (esta app|esta aplicacion|este asistente)\b",
        r"\ba qu[eé] te dedicas\b",
    ],
    "en": [
        r"\bwho are you\b", r"\bwho is this\b", r"\bwhat are you\b",
        r"\bwhat can you do\b", r"\bwhat do you do\b",
        r"\bwhat is your purpose\b", r"\bwhat are you for\b",
        r"\bare you (a bot|an ai|human|real|a human)\b", r"\bwho made you\b",
    ],
}


def es_identidad(consulta: str):
    """¿La consulta pregunta por el propio asistente? Devuelve su idioma o None."""
    for lang, patrones in PATRONES_IDENTIDAD.items():
        if any(re.search(p, consulta, re.I) for p in patrones):
            return lang
    return None


def idioma_solicitado(consulta: str):
    """¿El usuario pide cambiar de idioma? Devuelve 'es'/'fr'/'en' o None.

    Ej.: "¿puedes responder en español?" → 'es'. El agente responde en el
    idioma solicitado, confirmando que puede usarlo y sugiriendo una pregunta.
    """
    baja = consulta.lower()
    for pat, lang in PATRONES_IDIOMA_SOLICITADO:
        if re.search(pat, baja):
            return lang
    return None


def es_tema_rh(consulta: str, secciones) -> bool:
    """¿La consulta pertenece al ámbito de RR.HH.?"""
    if es_fuera_alcance(consulta):
        return False
    baja = consulta.lower()
    if any(t in baja for terminos in SINONIMOS.values() for t in terminos):
        return True
    toks = tokenizar(consulta)
    if toks & TERMINOS_RH:
        return True
    todo = set()
    for s in secciones:
        todo |= tokenizar(s["titulo"] + " " + s["cuerpo"])
    return len(toks & todo) >= 2


def seleccionar_idioma(resultados, lang, secciones=None):
    """Devuelve los resultados en el idioma de la consulta.

    Si se pasa 'secciones' (índice completo), busca la versión traducida de
    cada sección recuperada en TODO el índice, no solo entre los recuperados.
    Conserva el orden de relevancia original.
    """
    por_clave = {}
    for r in resultados:
        por_clave.setdefault(r["seccion_id"], {}).setdefault(r["lang"], r)
    if secciones:
        for clave in por_clave:
            if lang not in por_clave[clave]:
                for s in secciones:
                    if s["seccion_id"] == clave and s["lang"] == lang:
                        por_clave[clave][lang] = s
                        break
    elegidos = []
    for versiones in por_clave.values():
        elegidos.append(versiones.get(lang) or next(iter(versiones.values())))
    return elegidos


def formatear(resultados, consulta: str, secciones) -> str:
    """Formato: RESPUESTA primero (en el idioma de la consulta) y FUENTES al final."""
    lang = detectar_idioma(consulta)
    m = MENSAJES[lang]
    solicitado = idioma_solicitado(consulta)
    if solicitado:
        return MENSAJES[solicitado]["confirmar_idioma"]
    if es_saludo(consulta):
        return MENSAJES[es_saludo(consulta)]["saludo"]
    ident = es_identidad(consulta)
    if ident:
        return MENSAJES[ident]["saludo"]
    pide_contacto = es_peticion_contacto(consulta)
    if pide_contacto:
        return mensaje_directorio(consulta, pide_contacto)
    if es_fuera_alcance(consulta):
        return m["fuera_alcance"]
    if not resultados:
        return m["fuera_alcance"] if not es_tema_rh(consulta, secciones) else mensaje_contacto(consulta, lang)

    elegidos = seleccionar_idioma(resultados, lang, secciones)
    lineas = [f"{m['etiqueta_consulta']} {consulta}", "", m["etiqueta_respuesta"], ""]
    for i, r in enumerate(elegidos, 1):
        lineas.append(f"**[{i}] {r['titulo']}**")
        cuerpo = re.sub(r"\s+", " ", r["cuerpo"]).strip()
        lineas.append(cuerpo)
        lineas.append("")
    lineas.append(m["etiqueta_fuentes"])
    for i, r in enumerate(elegidos, 1):
        meta = r["meta"]
        url = " + ".join(meta["urls"]) if meta["urls"] else "documento interno de la empresa (RR.HH.)"
        avisos = " ".join(avisos_vigencia(meta, lang))
        sufijo = f" {avisos}".rstrip()
        lineas.append(
            f"- [{i}] {r['titulo']} — {url} "
            f"(revisado: {meta['revision'] or '—'}, vigencia: {meta['vigencia'] or '—'}){sufijo}"
        )
    lineas.append("")
    lineas.append("—")
    lineas.append(m["respuesta_base"])
    lineas.append(m["footer"])
    return "\n".join(lineas)


# ------------------------------------------------------------------- modos

# ------------------------------------------------------------------ contactos
# Directorio ficticio de RR.HH. de "Enterprise 1X" (Francia): cuando la
# consulta es de RH pero no hay contenido en la KB, el agente dirige al
# responsable del tema (nombre, cargo, correo y teléfono ficticios).
CONTACTO_GENERAL = {
    "nombre": "Sophie Martin",
    "cargo": {"es": "Responsable de Recursos Humanos", "fr": "Responsable des Ressources Humaines",
              "en": "HR Manager"},
    "etiqueta": {"es": "consultas de RR.HH.", "fr": "vos questions RH", "en": "your HR questions"},
    "email": "rh@enterprise1x.fr",
    "telefono": "+33 1 84 88 12 00",
}

CONTACTOS = [
    {"tema": "paie", "nombre": "Camille Dubois",
     "cargo": {"es": "Responsable de nómina y recibos de pago",
               "fr": "Responsable de la paie et des bulletins de salaire",
               "en": "Payroll & payslips manager"},
     "etiqueta": {"es": "nómina y recibos de pago", "fr": "la paie et les bulletins de salaire",
                  "en": "payroll and payslips"},
     "email": "paie@enterprise1x.fr", "telefono": "+33 1 84 88 12 01",
     "claves": ["paie", "bulletin", "bulletins", "recibo", "recibos", "nomina",
                "nómina", "payslip", "payslips", "payroll", "salaire", "salario",
                "sueldo", "net imposable", "fiche de paie", "boleta"]},
    {"tema": "administrativo", "nombre": "Thomas Lefèvre",
     "cargo": {"es": "Encargado de asuntos administrativos",
               "fr": "Chargé des affaires administratives",
               "en": "Administrative affairs officer"},
     "etiqueta": {"es": "asuntos administrativos", "fr": "les affaires administratives",
                  "en": "administrative matters"},
     "email": "administratif@enterprise1x.fr", "telefono": "+33 1 84 88 12 02",
     "claves": ["administrat", "certificat", "certificado", "attestation",
                "dossier", "expediente", "papel", "papiers", "documentos",
                "justificatif", "justificante", "fin de contrat", "fin de contrato",
                "solde de tout compte", "liquidación", "liquidacion"]},
    {"tema": "formacion", "nombre": "Nadia Benali",
     "cargo": {"es": "Responsable de formación y recepción de nuevos empleados",
               "fr": "Responsable formation et intégration des nouveaux salariés",
               "en": "Training & onboarding manager"},
     "etiqueta": {"es": "formación y recepción de nuevos empleados",
                  "fr": "la formation et l'intégration des nouveaux salariés",
                  "en": "training and onboarding"},
     "email": "formation@enterprise1x.fr", "telefono": "+33 1 84 88 12 03",
     "claves": ["formation", "formación", "formacion", "training", "onboarding",
                "nouveaux", "nuevos empleados", "nuevo empleado", "intégration",
                "integracion", "bienvenue", "bienvenida", "welcome", "curso",
                "cours", "acogida", "accueil"]},
    {"tema": "disciplinario", "nombre": "Julien Moreau",
     "cargo": {"es": "Referente de asuntos disciplinarios",
               "fr": "Référent disciplinaire",
               "en": "Disciplinary matters officer"},
     "etiqueta": {"es": "asuntos disciplinarios", "fr": "les affaires disciplinaires",
                  "en": "disciplinary matters"},
     "email": "discipline@enterprise1x.fr", "telefono": "+33 1 84 88 12 04",
     "claves": ["disciplin", "sanction", "sanción", "sancion", "avertissement",
                "amonestación", "amonestacion", "warning", "faute", "falta",
                "mise à pied", "mise a pied", "suspensión", "suspension",
                "despido por falta", "licenciement pour faute"]},
    {"tema": "legal", "nombre": "Isabelle Rousseau",
     "cargo": {"es": "Jurista en derecho laboral",
               "fr": "Juriste en droit social",
               "en": "Employment lawyer"},
     "etiqueta": {"es": "asuntos legales", "fr": "les affaires juridiques",
                  "en": "legal matters"},
     "email": "juridique@enterprise1x.fr", "telefono": "+33 1 84 88 12 05",
     "claves": ["juridique", "juridico", "jurídico", "legal", "abogado",
                "avocat", "lawyer", "droit", "derecho laboral", "litige",
                "litigio", "conflit", "conflicto", "tribunal", "prud'homme",
                "prudhomme", "asesoría legal", "conseil juridique"]},
    {"tema": "convenio", "nombre": "Antoine Girard",
     "cargo": {"es": "Encargado de acuerdos y convenciones colectivas",
               "fr": "Chargé des accords et conventions collectives",
               "en": "Collective agreements officer"},
     "etiqueta": {"es": "acuerdos y convenciones colectivas",
                  "fr": "les accords et conventions collectives",
                  "en": "collective agreements"},
     "email": "conventions@enterprise1x.fr", "telefono": "+33 1 84 88 12 06",
     "claves": ["convention", "convenio", "convenios", "acuerdo", "acuerdos",
                "accord", "accords", "collective", "colectivo", "idcc",
                "sindical", "sindicato", "syndicat", "négociation", "negociacion",
                "negociación", "agreement", "agreements", "règles conventionnelles",
                "reglas convencionales"]},
]


def contacto_para(consulta: str):
    """Devuelve el contacto de RR.HH. cuyo tema coincide con la consulta (o None)."""
    baja = consulta.lower()
    for c in CONTACTOS:
        if any(clave in baja for clave in c["claves"]):
            return c
    return None


# Preguntas que piden una PERSONA ("¿quién se encarga...?", "qui contacter ?"...)
PATRONES_PETICION_CONTACTO = {
    "fr": [
        r"\bqui (peut|peux|dois|doit|va)[- ]?(je|tu|vous|me|m'|m|nous|on|te|t')?\s*(r[ée]s?pondr|contacter|aider|renseigner|r[ée]pondre)",
        r"\bqui (contacter|appeler|joindre)\b",
        r"\b(à|a) qui (m'adresser|s'adresser|parler|m'adresse)\b",
        r"\bqui (s'occupe|s'en occupe|gère|s'occupe de|est en charge|est responsable)\b",
        r"\bcomment (contacter|joindre|me contacter)\b",
        r"\bqui dois[- ]je contacter\b",
    ],
    "es": [
        r"\bqui[eé]n (puede|podr[íi]a|me puede|me podr[íi]a|debo|puedo|responde|me responde|contesta)\b",
        r"\bqui[eé]n (se encarga|gestiona|maneja|atiende|resuelve|es el encargado|es la encargada|es el responsable|es la responsable)\b",
        r"\bcon qui[eé]n\b|\ba qui[eé]n (contacto|escribo|llamo|acudo|recurro|me dirijo)\b",
        r"\bco[oó]mo (contacto|me contacto|puedo contactar|puedo hablar)\b",
        r"\bqui[eé]n me puede (responder|ayudar|atender|contestar)\b",
    ],
    "en": [
        r"\bwho can (help|answer|respond|assist|tell)\b",
        r"\bwho (handles|deals with|is in charge of|is responsible for|manages|answers)\b",
        r"\bwho (should|do|can) i (contact|call|ask|talk to|see)\b",
        r"\bhow (do|can) i contact\b",
    ],
}


def es_peticion_contacto(consulta: str):
    """¿La consulta pide una PERSONA del directorio? Devuelve su idioma o None."""
    for lang, patrones in PATRONES_PETICION_CONTACTO.items():
        if any(re.search(p, consulta, re.I) for p in patrones):
            return lang
    return None


def mensaje_directorio(consulta: str, lang: str = "es") -> str:
    """'Quién puede responderme sobre X' → persona del directorio (o general)."""
    c = contacto_para(consulta) or CONTACTO_GENERAL
    m = MENSAJES[lang]
    intro = m["directorio_intro"].format(tema=c["etiqueta"][lang])
    return (f"{intro}\n\n"
            f"**{c['nombre']}** — {c['cargo'][lang]} · *Enterprise 1X*\n"
            f"✉️ {c['email']}\n"
            f"📞 {c['telefono']}\n\n"
            f"{m['contacto_outro']}")


def mensaje_contacto(consulta: str, lang: str = "es") -> str:
    """Mensaje de derivación: 'no encontré información específica' + contacto."""
    c = contacto_para(consulta) or CONTACTO_GENERAL
    m = MENSAJES[lang]
    return (f"{m['contacto_intro']}\n\n"
            f"**{c['nombre']}** — {c['cargo'][lang]} · *Enterprise 1X*\n"
            f"✉️ {c['email']}\n"
            f"📞 {c['telefono']}\n\n"
            f"{m['contacto_outro']}")


# ------------------------------------------------------------------ contexto
# Memoria de conversación: si la nueva consulta es una CONTINUACIÓN de la
# anterior (referencias "ça/eso/it", "y si / et si / what about", preguntas
# muy cortas), se fusiona con el tema previo antes de razonar, para que la
# app "conecte" preguntas sobre el mismo asunto.
PATRONES_REFERENCIA = [
    # fr
    r"\b(ca|ça|cela|ceci|ce sujet|la-dessus|là-dessus|et si|dans ce cas|en ce qui concerne|au sujet de|a propos de|à propos de|précédent|précédente|alors|suite|ensuite|puis|aussi|encore)\b",
    # es
    r"\b(eso|esto|ello|este tema|ese tema|ese asunto|este asunto|al respecto|y si|en ese caso|en tal caso|sobre eso|sobre esto|lo mismo|dicho|anterior|hablando de|por cierto|acerca de eso|luego|entonces|después|despues|además|ademas|también|tambien)\b",
    # en
    r"\b(it|that|this|same|about that|regarding|concerning|what about|and what about|in that case|the previous|related|about it|with that|then|also|after that|and for)\b",
]


def es_followup(consulta: str, ultima_consulta: str = ""):
    """¿La consulta depende del tema anterior (anáfora o pregunta corta)?"""
    if not ultima_consulta:
        return False
    baja = _sin_acentos(consulta.lower())
    if any(re.search(p, baja) for p in PATRONES_REFERENCIA):
        return True
    # Pregunta MUY corta (≤2 tokens) que empieza con conector ("y/et/and/ou...")
    # → continuación; pero NO si es una pregunta completa tipo "What is the SMIC?"
    toks = tokenizar(consulta)
    if (len(toks) <= 2 and not es_saludo(consulta)
            and not es_identidad(consulta) and not es_fuera_alcance(consulta)
            and re.search(r"^(y|et|and|mais|but|o|ou|or|puis)\b", baja)):
        return True
    return False


def tema_contexto(consulta_efectiva: str) -> str:
    """Términos que representan el tema de la conversación actual."""
    c = contacto_para(consulta_efectiva)
    if c:
        return " ".join(c["claves"][:8])
    toks = [t for t in tokenizar(consulta_efectiva) if len(t) > 3][:8]
    return " ".join(toks) if toks else consulta_efectiva


def unir_contexto(consulta: str, ultima_consulta: str = "", ultimo_tema: str = "") -> str:
    """Fusiona la consulta con el tema anterior cuando es continuación."""
    tema = ultimo_tema or tema_contexto(ultima_consulta)
    return f"{consulta} {tema}" if tema else consulta


# ------------------------------------------------------------------ contexto


# ------------------------------------------------------------------ contactos

def mostrar_ayuda(lang: str):
    print(MENSAJES[lang]["ayuda_temas"])
    print("\n💡 Preguntas sugeridas / Suggested questions / Questions suggérées :")
    for i, p in enumerate(PREGUNTAS_SUGERIDAS, 1):
        print(f"   {i}. {p}")
    print()


def modo_interactivo(secciones):
    print(BANNER)
    while True:
        try:
            consulta = input("\nTú: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n" + MENSAJES["fr"]["despedida"])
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
        print(formatear(buscar(consulta, secciones), consulta, secciones))


def main():
    if not KB_DIR.exists():
        print(f"❌ No se encontró la carpeta de base de conocimientos: {KB_DIR}")
        sys.exit(1)
    secciones = cargar_base(KB_DIR)
    print(f"📚 Base de conocimientos cargada: {len(secciones)} secciones.\n")
    if len(sys.argv) > 1:
        consulta = " ".join(sys.argv[1:])
        print(formatear(buscar(consulta, secciones), consulta, secciones))
    else:
        modo_interactivo(secciones)


if __name__ == "__main__":
    main()
