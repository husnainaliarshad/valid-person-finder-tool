"""
CrewAI multi-agent setup for the Valid Person Finder (bonus agentic framework).
Three agents: Researcher (search + optional query refinement), Validator (cross-validate + confidence),
Reporter (structured JSON output).
Uses Ollama only; no OpenAI.
"""

import json
import re
import os

# CrewAI/LangChain still check OPENAI_API_KEY on import in some code paths. We use only Ollama;
# set a placeholder so that check passes. OpenAI is never called (every agent gets llm=ChatOllama).
if not os.environ.get("OPENAI_API_KEY"):
    os.environ["OPENAI_API_KEY"] = "ollama-no-openai"

from crewai import Agent, Crew, Process, Task
from crew_tools import create_person_search_tool, create_refined_search_tool

# Tools used by the Researcher
_person_search = create_person_search_tool()
_refined_search = create_refined_search_tool()


def _get_llm():
    """Use Ollama (local). No API key. Optional: OLLAMA_MODEL (default llama2), OLLAMA_BASE_URL (default http://localhost:11434)."""
    try:
        from langchain_ollama import ChatOllama
        model = os.environ.get("OLLAMA_MODEL", "llama2").strip()
        # Ollama API often wants base name only (e.g. "tinyllama" not "tinyllama:latest")
        if model.endswith(":latest"):
            model = model[:-7]  # strip ":latest"
        base_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
        return ChatOllama(model=model, base_url=base_url, temperature=0)
    except Exception:
        return None


def build_person_finder_crew():
    """Build the Crew with Researcher, Validator, and Reporter agents and sequential tasks."""
    llm = _get_llm()
    if llm is None:
        raise RuntimeError(
            "Agentic mode needs Ollama. Install Ollama, run 'ollama run llama2', then start the backend. "
            "Install: pip install langchain-ollama"
        )

    # ---- Agents ----
    researcher = Agent(
        role="Researcher",
        goal="Find the full name of the person who holds the given designation at the given company using search tools. If initial results are weak or empty, use the Refined search tool with a better query (e.g. adding the company legal name or year).",
        backstory="You are an expert at gathering information from public sources. You use search tools to find the right person and decide when to refine the query.",
        tools=[_person_search, _refined_search],
        llm=llm,
        verbose=True,
    )

    validator = Agent(
        role="Validator",
        goal="Cross-validate the person's name across the sources reported by the Researcher. Assign a confidence score (0.0 to 1.0) based on how many sources agree and how credible they are.",
        backstory="You are a fact-checker. You ensure the name is consistent across sources and assign a confidence score.",
        llm=llm,
        verbose=True,
    )

    reporter = Agent(
        role="Reporter",
        goal="Produce the final structured result: first name, last name, current title, source URL, confidence score, and a short message. Output valid JSON only.",
        backstory="You turn validated findings into a clear, structured JSON output for the API.",
        llm=llm,
        verbose=True,
    )

    # ---- Tasks (sequential) ----
    research_task = Task(
        description=(
            "Search for the person who holds the designation '{designation}' at the company '{company}'. "
            "Use the Person search tool first. If the result has low confidence or no name found, use the Refined search tool with an improved query (e.g. '{company} {designation} name', or company legal name). "
            "Summarize your findings: the person's first and last name (if found), source URL(s), and whether results were strong or weak."
        ),
        agent=researcher,
        expected_output="A summary of search results: name (if found), source URLs, confidence indication, and whether you used a refined search.",
    )

    validation_task = Task(
        description=(
            "Using the Researcher's summary, cross-validate the person's name across the sources. "
            "If the same name appears in multiple sources, that supports higher confidence. "
            "Output: the validated first name, last name, best source URL, and a confidence score between 0.0 and 1.0 with a one-line justification."
        ),
        agent=validator,
        expected_output="Validated first name, last name, source URL, confidence score (0.0-1.0), and brief justification.",
        context=[research_task],
    )

    report_task = Task(
        description=(
            "From the Validator's output, produce a single JSON object with exactly these keys: "
            "first_name, last_name, current_title, source_url, confidence_score, found, message. "
            "found must be true if a name was validated, false otherwise. "
            "current_title should be the designation. Output nothing but the JSON object, no markdown code block."
        ),
        agent=reporter,
        expected_output="A single line of valid JSON with keys: first_name, last_name, current_title, source_url, confidence_score, found, message.",
        context=[validation_task],
    )

    crew = Crew(
        agents=[researcher, validator, reporter],
        tasks=[research_task, validation_task, report_task],
        process=Process.sequential,
    )
    return crew


def run_agentic_find(company: str, designation: str) -> dict:
    """
    Run the agentic crew and return a structured result dict compatible with the API.
    On failure or parse error, returns a safe fallback dict with found=False.
    """
    company = (company or "").strip()
    designation = (designation or "").strip()
    if not company or not designation:
        return {
            "first_name": None,
            "last_name": None,
            "current_title": designation or None,
            "source_url": None,
            "confidence_score": 0.0,
            "found": False,
            "message": "Company and designation are required.",
            "agentic": True,
        }

    try:
        crew = build_person_finder_crew()
        result = crew.kickoff(inputs={"company": company, "designation": designation})
        # CrewOutput.raw is the final output (last task = Reporter)
        output = getattr(result, "raw", None) or str(result)
        if isinstance(output, list) and output:
            output = output[-1] if isinstance(output[-1], str) else str(output[-1])
        output = str(output)
        # Parse JSON from the reporter's output (may be wrapped in markdown code block)
        parsed = _parse_reporter_json(output, designation)
        parsed["agentic"] = True
        return parsed
    except Exception as e:
        return {
            "first_name": None,
            "last_name": None,
            "current_title": designation,
            "source_url": None,
            "confidence_score": 0.0,
            "found": False,
            "message": f"Agentic pipeline error: {str(e)}",
            "agentic": True,
        }


def _parse_reporter_json(text: str, designation: str) -> dict:
    """Extract JSON from reporter output; handle markdown code blocks."""
    text = (text or "").strip()
    # Try to find a JSON object: from first { to matching }
    start = text.find("{")
    if start == -1:
        return _fallback_result(designation, "No JSON object in output.")
    depth = 0
    end = -1
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                end = i
                break
    if end == -1:
        return _fallback_result(designation, "Unbalanced braces in output.")
    try:
        data = json.loads(text[start : end + 1])
        return {
            "first_name": data.get("first_name"),
            "last_name": data.get("last_name"),
            "current_title": data.get("current_title", designation),
            "source_url": data.get("source_url"),
            "confidence_score": float(data.get("confidence_score", 0)),
            "found": bool(data.get("found", False)),
            "message": data.get("message", ""),
        }
    except (json.JSONDecodeError, TypeError, ValueError) as e:
        return _fallback_result(designation, f"Invalid JSON: {e}")


def _fallback_result(designation: str, message: str) -> dict:
    return {
        "first_name": None,
        "last_name": None,
        "current_title": designation,
        "source_url": None,
        "confidence_score": 0.0,
        "found": False,
        "message": message,
    }
