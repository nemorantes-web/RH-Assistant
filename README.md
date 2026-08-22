# 🤝 My Pocket RH Assistant

> **Your friendly HR assistant for French labor law** — answers employee questions about pay,
> collective agreements, vacations, sick leave and French employment legislation, in **French,
> Spanish or English**, always with **verified official sources**.

<p align="center">
  <img src="docs/screenshots/1-inicio.png" alt="My Pocket RH Assistant — main screen" width="720">
</p>

Built for **Enterprise 1X** (a company under French labor law), this assistant helps employees
get fast, trustworthy answers to their HR questions — reducing the workload of the HR team while
never inventing information.

> 📘 **Detailed rebuild guide (Spanish)**: see [GUIA_RECONSTRUCCION_ES.md](GUIA_RECONSTRUCCION_ES.md)
> for the step-by-step, version-by-version build documentation.

---

## ✨ Features

| | Feature | What it does |
|---|---|---|
| 🌍 | **Trilingual** (FR / ES / EN) | Detects the language of the question and answers in that language. **French is the default** when no language clue is found. |
| 📚 | **Verified knowledge base** | 105 sections (35 per language) covering pay, payslips, collective agreements, vacations, retirement, absences, IJSS, HR procedures and counters. |
| 📎 | **Always cites sources** | Every answer shows the official source URL (legifrance, service-public…) plus the **review and expiry dates** of the data. |
| 🧠 | **Conversation memory** | Follow-up questions ("and what about…?", "et si…?", "¿y si…?") are **connected to the previous topic** — the assistant reasons across turns. |
| 📇 | **HR contact directory** | When a question needs a human, the assistant routes you to the right person of the **Enterprise 1X** HR team (payroll, administration, training, disciplinary, legal, agreements) with name, role, e-mail and phone. |
| 🛡️ | **Guardrails** | Strictly **HR-only** topics; generic questions (math, time, weather) are politely declined; the assistant **never invents** — if it has no verified source, it says so and points you to the right contact. |
| 🎨 | **Custom avatar** | Your own company avatar in the header. |

### Greetings & identity — in the language of the user

<p align="center">
  <img src="docs/screenshots/2-saludo.png" alt="Greeting in French" width="720">
</p>

A simple "bonjour" gets a warm presentation in French. "Who are you?" — the assistant introduces
itself instead of treating the question as out of scope.

### Verified answers with official sources

<p align="center">
  <img src="docs/screenshots/3-conges.png" alt="Paid leave answer with sources" width="720">
</p>

The answer comes **first**, the sources **at the end** — always with the official URL and the
revision/expiry dates of the knowledge record.

### Follow-up questions are connected (conversation memory)

<p align="center">
  <img src="docs/screenshots/4-seguimiento.png" alt="Follow-up question connected to previous topic" width="720">
</p>

After asking about vacation days, the follow-up *"¿y si estoy de baja por enfermedad?"* is
understood in context: the assistant explains that **sick leave now accrues paid vacation**
(2024 reform) — no need to repeat the topic.

---

## 🧠 The research behind the knowledge base

This is not generic HR content — every record was **researched and audited**:

### Sources audit (official French sources only)

The knowledge base cites **only official French government sources**, cross-checked against the
client's own documentation (*"Fuentes de información para chatbot disponibles al público"*,
Aug 2026):

| Source | Use |
|---|---|
| [Légifrance](https://www.legifrance.gouv.fr) — *Code du travail* | Citable legal articles (art. L.XXXX-X) |
| [Service-Public.fr](https://www.service-public.fr/particuliers/vosdroits) | Practical factsheets (IJSS, sick leave & paid vacation…) |
| [travail-emploi.gouv.fr](https://travail-emploi.gouv.fr) | Leave compensation rules, SMIC, current affairs |
| [code.travail.gouv.fr](https://code.travail.gouv.fr) | 2024 paid-vacation reform (accrual during sick leave) |
| [ameli.fr](https://www.ameli.fr) | IJSS, sick-leave certificates, télétransmission |

### 2024/2025 labor reforms integrated

- **Paid vacation during sick leave** (April 2024 reform, retroactive to 1/12/2009):
  up to **24 days/year** for non-occupational illness; **2.5 days/month without limit** for
  work accidents (AT/MP); unused days can be **carried over up to 15 months**.
- **IJSS employer top-up corrected**: **90 % for the first 30 days, then 66.66 % (2/3)**,
  with a **7-day waiting period** (none for AT/MP).
- **Net social** (mandatory on payslips since 2023): net pay after employee contributions,
  **before** tax; basis for RSA, *prime d'activité* and housing benefits.

### Client deliverables used as input

- **"Matrice de synthèse"** (client PPTX) → the **9 suggested questions** (chips) are the
  Phase-1 use cases from the client's matrix (congés, absences, conventions, droits, procédures,
  compteurs, bulletins, arrêts maladie, IJSS).
- **"Bulletin de paie 2026 – Modèle conforme"** (client PDF) → structure of the French payslip
  and its mandatory mentions.
- **"Fuentes de información…"** (client DOCX) → the official-sources audit.

---

## 🏗️ Architecture

```
┌────────────────────────────────────────────────────────────┐
│                    Web app (browser chat)                   │
│            Python stdlib HTTP server · no deps             │
└──────────────────────────┬─────────────────────────────────┘
                           │ POST /api/consulta
┌──────────────────────────▼─────────────────────────────────┐
│  Phase B — RAG engine (nestor_rh_rag.py)                   │
│  • Retrieval: TF-IDF hybrid scoring (keyword + synonyms    │
│    ES/FR/EN, title-weighted, relevance pruning)            │
│  • Generation: LLM (DeepSeek API, ~1.5 s) or fallback to   │
│    verified fragments when no LLM is configured            │
│  • Conversation memory: follow-ups joined to previous topic│
└──────────────────────────┬─────────────────────────────────┘
┌──────────────────────────▼─────────────────────────────────┐
│  Knowledge base (base_conocimientos/)                      │
│  es / fr / en × 4 files · 35 sections each · headers with │
│  source URL + review/expiry dates + responsible            │
└────────────────────────────────────────────────────────────┘
```

- **Phase A** (`nestor_rh.py`): zero-dependency prototype — keyword + synonym search.
- **Phase B** (`nestor_rh_rag.py`): retrieval-augmented generation with the LLM writing the
  final answer from the retrieved fragments **only**, citing `[1]`, `[2]`…
- **Web app** (`app_web.py`): chat interface, no external dependencies (Python standard library).
- **LLM**: DeepSeek API (`deepseek-chat`) via a launcher that reads the key from a local `.bat`
  file — **the API key never touches the repository, logs or command line**.

---

## 🚀 Quick start

```bash
# 1) Clone
git clone https://github.com/nemorantes-web/RH-assistant.git
cd RH-assistant

# 2) Virtual environment (uv recommended; the app itself needs NO packages)
uv venv .venv

# 3) Configure your LLM key (DeepSeek or any OpenAI-compatible API)
copy iniciar_web_con_llm.bat.example iniciar_web_con_llm.bat
#    → edit iniciar_web_con_llm.bat and paste your API key in PHR_LLM_API_KEY

# 4) Run the web app (LLM mode)
.venv/Scripts/python.exe agente/arrancar_con_llm.py --port 8787
#    → open http://127.0.0.1:8787

# 5) Verify the installation (66 checks)
python verificar.py
```

> ⚠️ `iniciar_web_con_llm.bat` contains your API key and is **excluded via `.gitignore`** —
> only the placeholder template `.example` is committed.

**Without an LLM key** the app still works: it answers with verified fragments + sources
(Phase A mode, instant responses).

---

## 🗂️ Project structure

```
RH-assistant/
├── agente/                  # The assistant's brain
│   ├── nestor_rh.py         # Phase A: retrieval, languages, contacts, guardrails
│   ├── nestor_rh_rag.py     # Phase B: RAG + LLM generation with citations
│   ├── app_web.py           # Web chat (stdlib HTTP server)
│   ├── arrancar_con_llm.py  # Launcher (reads the key from the .bat, never the CLI)
│   ├── system_prompt.md     # Agent identity and rules
│   └── avatar.png / avatar.svg
├── base_conocimientos/      # Knowledge base: es/ fr/ en/ (35 sections each)
├── docs/screenshots/        # Screenshots used in this README
├── demo_preguntas.md / .pdf # 🎤 Demo script (25 validated questions, 5 blocks)
├── verificar.py             # Installation verification (66 checks)
├── backup_proyecto.bat      # One-click backup to a ZIP on the Desktop
├── GUIA_RECONSTRUCCION_ES.md # 📘 Detailed rebuild guide (Spanish, step-by-step)
└── README.md                # This file
```

---

## 🎤 Demo script

`demo_preguntas.md` (+ a ready-to-print **PDF**) contains **25 questions, all validated live
against the app**, organized in 5 blocks: opening & identity → content with sources →
**chained follow-up questions** → **HR contact directory** → guardrails.

---

## ⚠️ Disclaimer

The assistant provides **general information based on French legislation in force** and does
**not** constitute legal advice. For individual cases, employees are directed to the HR team.
The contact directory (names, e-mails, phones) is **fictional** — replace it with your real
HR team in `agente/nestor_rh.py` (`CONTACTOS`).

---

*Built with ❤️ for Enterprise 1X · Knowledge base audited Aug 2026 · Sources: official French
government sites only.*
