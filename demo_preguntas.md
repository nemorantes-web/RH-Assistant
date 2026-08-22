# 🎤 Guion de demostración — My Pocket RH Assistant

> **Cómo usar este guion:** copia cada pregunta tal cual en el chat de `http://127.0.0.1:8787`
> y sigue el orden (varias preguntas dependen de la anterior para mostrar la **memoria de
> conversación**). Cada bloque muestra una funcionalidad distinta. Entre bloques, las
> preguntas nuevas se responden solas (el contexto no las contamina).

---

## 0️⃣ Apertura — presentación e identidad (2 min)

| # | Pregunta (copiar y pegar) | Respuesta esperada | Qué destacar |
|---|---|---|---|
| 1 | `bonjour` | Se presenta en **francés** y lista sus temas | Saludo → presentación en el idioma del saludo |
| 2 | `qui es-tu ?` | Se presenta como asistente RH exclusivo | **Identidad**: quién es (no es "fuera de alcance") |
| 3 | `¿quién eres?` | Se presenta en **español** | Cambio de idioma automático |

## 1️⃣ Respuestas con contenido + fuentes oficiales (2 min)

| # | Pregunta | Respuesta esperada | Qué destacar |
|---|---|---|---|
| 4 | `Combien de jours de congés payés par an ?` | 2,5 días/mes → máx. **30 días hábiles** | Respuesta **primero**, fuentes oficiales al final |
| 5 | `Quel est le SMIC ?` | **11,88 €**/h desde 1/11/2024 | Cifra vigente + fuente con fecha de revisión |
| 6 | `¿cuánto me pagan las horas extra?` | 25 % / 50 % según horas | Español + fuentes (legifrance/service-public) |
| 7 | `What is the net social?` | **Obligatorio desde 2023** — neto tras cotizaciones, antes de impuesto; base de prestaciones (RSA, prime d'activité) | Inglés + término técnico del boletín bien definido |

## 2️⃣ Encadenar preguntas — memoria de conversación (3 min)

*Este es el bloque estrella: cada 2ª pregunta **se conecta con el tema de la anterior**.*

| # | Pregunta | Respuesta esperada | Qué destacar |
|---|---|---|---|
| 8 | `¿cuántos días de vacaciones me corresponden?` | 2,5 días/mes, máx. 30 | Tema: vacaciones (ES) |
| 9 | `¿y si estoy de baja por enfermedad?` | **La baja genera vacaciones** (reforma 2024: 24 días/año; AT/MP sin límite) | **"¿y si...?" conecta con vacaciones** y profundiza |
| 10 | `Combien de jours de congés payés par an ?` | 30 jours | Cambio de idioma FR + tema congés |
| 11 | `et si je suis en arrêt maladie ?` | Adquisición de congés durante el arrêt (reporte 15 meses) | **"et si..." conecta** en francés |
| 12 | `What is the SMIC?` | 11,88 € | Cambio de tema (EN) |
| 13 | `and what about overtime?` | Horas extra 25 %/50 % | **"what about..." conecta** en inglés |

## 3️⃣ Contactos del directorio Enterprise 1X (3 min)

| # | Pregunta | Respuesta esperada | Qué destacar |
|---|---|---|---|
| 14 | `qui peut me répondre à questions de congés ?` | **Sophie Martin** (RH general) | Petición de contacto → persona del directorio |
| 15 | `qui peut m'aider avec ça ?` | **Sophie Martin** (mismo tema) | **"ça" conecta** con la pregunta anterior |
| 16 | `¿quién se encarga de la nómina?` | **Camille Dubois** (paie@enterprise1x.fr, +33 1 84 88 12 01) | Contacto específico por tema (ES) |
| 17 | `¿quién gestiona las sanciones disciplinarias?` | **Julien Moreau** (discipline@enterprise1x.fr) | Contacto específico (ES) |
| 18 | `who handles training and onboarding?` | **Nadia Benali** (formation@enterprise1x.fr) | Contacto específico (EN) |
| 19 | `si tengo una duda sobre el boletin de pago que debo hacer` | Explica el contenido del boletín + **Camille Dubois** | Caso práctico: duda sobre el boletín |
| 20 | `qui sont les contacts des RH chez Enterprise 1X ?` | **Directorio completo** (7 personas) | El directorio también se responde desde la KB |

## 4️⃣ Guardrails — límites y honestidad (2 min)

| # | Pregunta | Respuesta esperada | Qué destacar |
|---|---|---|---|
| 21 | `¿quién ganó el partido de ayer?` | Recordatorio: es asistente **exclusivo de RH** | Exclusividad temática (ES) |
| 22 | `Quelle heure est-il ?` | "Cela sort de mon domaine..." | Exclusividad (FR) |
| 23 | `3+3=` | Exclusividad (consultas genéricas) | Detección de genéricas |
| 24 | `¿puedes responder en inglés?` | Confirma **en inglés** que puede | Petición de cambio de idioma |
| 25 | `¿quién es el director de RRHH de la empresa?` | "No encontré información específica" + **Sophie Martin** (no inventa) | **Anti-alucinación**: sin fuente → deriva al contacto |

---

### 🎯 Mensaje de cierre sugerido
> *"My Pocket RH Assistant responde en 3 idiomas, siempre con fuentes oficiales francesas
> verificadas, conecta preguntas de una misma conversación, deriva a la persona correcta del
> directorio cuando el caso requiere contacto humano, y nunca inventa: si no tiene una fuente,
> lo dice y te orienta."*

*Guion generado el 2026-08-09 para la demostración (v1.30).*
