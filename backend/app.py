"""
Valid Person Finder API: accepts company + designation, returns structured JSON.
"""

import os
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


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")
