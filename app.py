"""
Flask API for the healthcare assistant pipeline (agents.py).
Serves the UI and exposes JSON endpoints for start / complete / doctor report.
"""

import os
import sys
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

# agents.py lives in ./Agents/agents.py
_AGENTS_DIR = Path(__file__).resolve().parent / "Agents"
if str(_AGENTS_DIR) not in sys.path:
    sys.path.insert(0, str(_AGENTS_DIR))

import agents_pipeline as healthcare_agents  # noqa: E402

ROOT = Path(__file__).resolve().parent

app = Flask(__name__)


@app.route("/")
def index():
    return send_from_directory(ROOT, "index.html")


@app.post("/api/start")
def api_start():
    """Stage 1: symptom text → structured data + follow-up questions (or emergency/error)."""
    data = request.get_json(silent=True) or {}
    text = (data.get("symptoms") or data.get("text") or "").strip()
    result = healthcare_agents.start_session(text)
    return jsonify(result)


@app.post("/api/complete")
def api_complete():
    """Stage 2: answers + saved session payload → clinical result + simplified message."""
    data = request.get_json(silent=True) or {}
    structured = data.get("structured_symptoms")
    questions = data.get("questions")
    answers = (data.get("answers") or "").strip()

    if not isinstance(structured, dict):
        return jsonify({"error": True, "message": "Missing or invalid structured_symptoms."}), 400
    if not isinstance(questions, list):
        return jsonify({"error": True, "message": "Missing or invalid questions."}), 400
    if not answers:
        return jsonify({"error": True, "message": "Please provide answers to the follow-up questions."}), 400

    result = healthcare_agents.complete_session(
        structured_symptoms=structured,
        questions=questions,
        answers=answers,
    )
    return jsonify(result)


@app.post("/api/doctors-report")
def api_doctors_report():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict) or data.get("stage") != "complete":
        return (
            jsonify(
                {
                    "error": True,
                    "message": "Send the full JSON body returned by /api/complete (stage must be 'complete').",
                }
            ),
            400,
        )
    result = healthcare_agents.generate_doctors_report(data)
    return jsonify(result)


@app.get("/api/health")
def api_health():
    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8001"))
    app.run(port=port, debug=True)
