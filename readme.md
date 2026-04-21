# Multi-Agent Healthcare Assistant

A conversational AI system that helps patients in Nigeria describe their symptoms and understand what might be wrong — in plain English or Nigerian Pidgin. It also generates a professional referral note they can hand to a doctor at the hospital.

Built for a hackathon using [Groq](https://groq.com) (free API) and Llama 3.3 70B.

---

## What it does

Most people struggle to explain their symptoms clearly to a doctor, especially under stress or when English isn't their first language. This system bridges that gap by:

1. Listening to how the patient naturally describes how they feel
2. Asking smart follow-up questions to get the full picture
3. Suggesting possible causes and when to seek care — in plain language or Pidgin
4. Generating a clean, professional referral note the patient can show to a doctor

---

## How the pipeline works

The system runs four AI agents in sequence, each with a specific job:

```
User describes symptoms
        ↓
  Emergency check  ──── (if critical) ──→  "Go to hospital now"
        ↓
   Agent 1: Symptom Structurer
   Converts messy free-text into clean structured data (JSON)
        ↓
   Agent 1.5: Follow-up Questioner
   Generates 2–4 clarifying questions, collects answers,
   then merges everything into an enriched symptom profile
        ↓
   Agent 2: Clinical Reasoner
   Lists possible conditions ranked by likelihood,
   safe remedies, warning signs, and how urgently to seek care
        ↓
   Agent 3: Communication Simplifier
   Rewrites the clinical output into a friendly message
   in English or Nigerian Pidgin
        ↓
   Agent 4: Doctor's Report Generator  (optional)
   Rewrites the patient's symptoms as a professional
   clinical referral note for the doctor
```

---

## Project structure

```
agents.py       — the entire pipeline (all agents + CLI test harness)
.env            — your API key goes here (see setup below)
requirements.txt — Python dependencies
README.md       — this file
```

Everything lives in `agents.py`. There is no separate file per agent — each agent is a Python function with its own system prompt defined just above it.

---

## Setup

### 1. Clone or download the project

```bash
git clone <your-repo-url>
cd healthcare-assistant
```

### 2. Create a virtual environment (recommended)

A virtual environment keeps your project's dependencies separate from the rest of your computer.

```bash
python -m venv venv

# On Mac/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install groq python-dotenv
```

### 4. Get a free Groq API key

1. Go to [https://console.groq.com](https://console.groq.com) and sign up (it's free)
2. Click **API Keys** in the sidebar
3. Click **Create API Key** and copy it

### 5. Create your `.env` file

Create a file called `.env` in the project folder and paste your key in:

```
GROQ_API_KEY=your_api_key_here
```

> **Important:** Never share this file or commit it to GitHub. Add `.env` to your `.gitignore`.

---

## Running the app

```bash
python agents.py
```

You'll see a prompt in the terminal. Describe your symptoms in plain English or Pidgin, answer the follow-up questions, and the system will walk you through the rest.

Example session:

```
=== Healthcare Assistant (CLI Test) ===

Describe your symptoms: I get headache and fever since two days, my body dey pain me

📋 A few follow-up questions to help us understand better:

  1. Did your symptoms start suddenly or gradually?
  2. Have you eaten anything unusual recently or visited any waterlogged areas?
  3. Is anyone around you experiencing similar symptoms?

Please answer the questions above (you can answer them all together):
> E start sudden. I chop suya for roadside yesterday. Nobody else sick.

==================================================
E be like say na malaria or food poisoning dey worry you...
==================================================

⏰ Seek care: within 24 hours

Generate a doctor's report to bring to the hospital? (y/n): y

==================================================
Patient presents with fever, headache, and generalised body pain of 2 days duration...
==================================================
```

---

## Using it in your own app (Flask, FastAPI, etc.)

The pipeline is split into two functions you can call from any web framework:

```python
from agents import start_session, complete_session, generate_doctors_report

# Step 1 — user submits their symptoms
session = start_session("I have fever and headache for two days")

# session["questions"] contains the follow-up questions — show these to the user
# session["structured_symptoms"] — save this, you'll need it in step 2

# Step 2 — user submits their answers
result = complete_session(
    structured_symptoms=session["structured_symptoms"],
    questions=session["questions"],
    answers="It started suddenly, I ate street food yesterday"
)

# result["simplified_message"] — show this to the user
# result["seek_care_urgency"]  — how urgently they should see a doctor

# Step 3 (optional) — generate the doctor's referral note
final = generate_doctors_report(result)
print(final["doctors_report"])
```

---

## Key design decisions

**Why Groq instead of OpenAI?**
Groq's free tier is fast and generous enough for a hackathon. The Llama 3.3 70B model performs well on structured JSON tasks, which this pipeline depends on heavily.

**Why Nigerian Pidgin?**
A large portion of Nigeria's population is more comfortable communicating in Pidgin than in formal English. The system automatically detects which language the patient is using and responds accordingly — including in the follow-up questions.

**Why split into two stages (`start_session` / `complete_session`)?**
The pipeline pauses after generating follow-up questions so the user can answer them. A single function wouldn't work here because a real app (web or mobile) needs to show the questions on screen and wait for user input before continuing.

**Why no diagnosis?**
The system is legally and ethically designed to never claim a patient has a specific condition. It uses probabilistic language ("these symptoms are consistent with...") and always ends with a disclaimer to see a healthcare professional.

---

## Limitations

- The emergency keyword check is pattern-based, not AI-powered. It may miss unusual phrasings.
- The system has no memory between sessions — each conversation starts fresh.
- It is not a substitute for professional medical advice. Do not use it to make medical decisions.

---

## Built with

- [Groq API](https://groq.com) — fast LLM inference, free tier
- [Llama 3.3 70B](https://huggingface.co/meta-llama/Llama-3.3-70B) — the underlying language model
- [python-dotenv](https://pypi.org/project/python-dotenv/) — loads the API key from `.env`
- Python 3.10+

---

## Disclaimer

This project is a hackathon demo. It is not a certified medical device and should not be used for real clinical decision-making. Always consult a qualified healthcare professional for medical advice.
