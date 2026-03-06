"""
Valid Person Finder API: accepts company + designation, returns structured JSON.
Includes optional agentic endpoint (CrewAI Researcher / Validator / Reporter).
"""

import os
from pathlib import Path

# Load .env from backend directory (e.g. OLLAMA_MODEL)
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent / ".env")

# Agentic mode uses Ollama only; CrewAI/LangChain still require OPENAI_API_KEY to be set in some paths.
# Set a placeholder so they don't error; OpenAI is never called.
if not os.environ.get("OPENAI_API_KEY"):
    os.environ["OPENAI_API_KEY"] = "ollama-no-openai"

from flask import Flask, request, jsonify
from flask_cors import CORS

from query_builder import build_search_queries
from search_service import fetch_search_results
from extractor import extract_from_results

app = Flask(__name__)
CORS(app)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/api/find", methods=["POST"])
def find_person():
    """
    POST body: { "company": "...", "designation": "..." }
    Returns: { first_name, last_name, current_title, source_url, confidence_score, found, message, ... }
    """
    try:
        data = request.get_json() or {}
        company = (data.get("company") or "").strip()
        designation = (data.get("designation") or "").strip()

        if not company or not designation:
            return jsonify({
                "first_name": None,
                "last_name": None,
                "current_title": designation or None,
                "source_url": None,
                "confidence_score": 0.0,
                "found": False,
                "message": "Please provide both company and designation.",
            }), 400

        queries = build_search_queries(company, designation)
        if not queries:
            return jsonify({
                "first_name": None,
                "last_name": None,
                "current_title": designation,
                "source_url": None,
                "confidence_score": 0.0,
                "found": False,
                "message": "Could not build search queries.",
            }), 400

        text_results, news_results = fetch_search_results(queries)
        result = extract_from_results(text_results, news_results, company, designation)
        return jsonify(result)
    except Exception as e:
        return jsonify({
            "first_name": None,
            "last_name": None,
            "current_title": None,
            "source_url": None,
            "confidence_score": 0.0,
            "found": False,
            "message": f"An error occurred: {str(e)}",
        }), 500


@app.route("/api/find-agentic", methods=["POST"])
def find_person_agentic():
    """
    Same as /api/find but uses the CrewAI agentic pipeline (Researcher, Validator, Reporter).
    POST body: { "company": "...", "designation": "..." }
    Uses Ollama (run: ollama run llama2). No API key.
    """
    try:
        data = request.get_json() or {}
        company = (data.get("company") or "").strip()
        designation = (data.get("designation") or "").strip()

        if not company or not designation:
            return jsonify({
                "first_name": None,
                "last_name": None,
                "current_title": designation or None,
                "source_url": None,
                "confidence_score": 0.0,
                "found": False,
                "message": "Please provide both company and designation.",
                "agentic": True,
            }), 400

        try:
            from crew_person_finder import run_agentic_find
        except ImportError as e:
            return jsonify({
                "first_name": None,
                "last_name": None,
                "current_title": None,
                "source_url": None,
                "confidence_score": 0.0,
                "found": False,
                "message": (
                    "Agentic mode requires optional dependencies. "
                    "Use Python 3.10–3.12 and run: pip install -r requirements-agentic.txt. "
                    "Then install Ollama and run: ollama run llama2"
                ),
                "agentic": True,
            }), 503

        result = run_agentic_find(company, designation)
        return jsonify(result)
    except Exception as e:
        return jsonify({
            "first_name": None,
            "last_name": None,
            "current_title": None,
            "source_url": None,
            "confidence_score": 0.0,
            "found": False,
            "message": f"Agentic error: {str(e)}",
            "agentic": True,
        }), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")
