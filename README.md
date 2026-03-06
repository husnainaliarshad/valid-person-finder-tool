# Valid Person Finder Tool

A search tool that takes a **company name** and **designation** (e.g. "Facebook" + "CEO") and finds the relevant person's first and last name from public sources (search snippets, news, company sites, LinkedIn snippets, etc.) using free, publicly available search APIs.

## Features

- **Query construction**: Accepts company and designation; expands aliases (e.g. "CEO" → "Chief Executive Officer") and builds 2–3 search query variations.
- **Search integration**: Uses [DuckDuckGo via ddgs](https://pypi.org/project/ddgs/) (no API key) for both **text** and **news** search to satisfy “at least two search sources” and cross-validate results.
- **Name extraction**: Extracts first and last name from result snippets; prefers credible domains (LinkedIn, Wikipedia, news, company sites, etc.); records source URL.
- **Structured output**: JSON with `first_name`, `last_name`, `current_title`, `source_url`, `confidence_score`, and graceful handling when no person is found.
- **Frontend**: Simple React UI to enter company/designation, submit, and view results.
- **Bonus – Agentic framework**: Optional CrewAI pipeline with **Researcher**, **Validator**, and **Reporter** agents (see below).

## Setup

### Prerequisites

- **Python 3.10+** (for backend)
- **Node.js 18+** (for frontend)

### Backend

1. Create a virtual environment and install dependencies:

   ```bash
   cd backend
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. (Optional) Copy `.env.example` to `.env` and set any variables. **No API keys are required** for the default DuckDuckGo-based search.

   ```bash
   copy .env.example .env   # Windows
   # cp .env.example .env  # macOS/Linux
   ```

3. Run the API server:

   ```bash
   python app.py
   ```

   Backend runs at **http://localhost:5000**.

### Frontend

1. From the project root:

   ```bash
   cd frontend/valid-person-finder-tool
   npm install
   npm run dev
   ```

2. Open the URL shown (e.g. **http://localhost:5173**). The Vite dev server proxies `/api` to `http://localhost:5000`, so the frontend talks to the backend without CORS issues.

### Environment variables

| Variable       | Where   | Required | Description |
|----------------|---------|----------|-------------|
| `PORT`         | Backend | No       | API port (default `5000`). |
| `FLASK_DEBUG`  | Backend | No       | Set to `true` for debug mode. |
| `VITE_API_URL`| Frontend| No       | Backend base URL if not using proxy (e.g. `http://localhost:5000`). |
| `OLLAMA_MODEL` | Backend | No | For agentic: Ollama model (default `llama2`). No API key. |
| `OLLAMA_BASE_URL` | Backend | No | Ollama server (default `http://localhost:11434`). |

All secrets (e.g. API keys) must be stored in `.env` and **never hardcoded**.

## How to run locally

1. Start the **backend**: `cd backend && venv\Scripts\activate && python app.py`
2. Start the **frontend**: `cd frontend/valid-person-finder-tool && npm run dev`
3. In the browser, enter a company (e.g. "Meta") and designation (e.g. "CEO"), then click **Search**. Results show the person’s name, title, source URL, and confidence score when found.

## Project structure

```
Valid Person Finder tool/
├── backend/
│   ├── app.py              # Flask API (POST /api/find, POST /api/find-agentic, GET /health)
│   ├── query_builder.py    # Query variations + designation aliases
│   ├── search_service.py   # DDGS text + news search, rate limiting
│   ├── extractor.py        # Name extraction, source credibility, confidence
│   ├── crew_tools.py       # CrewAI tools: Person search, Refined search
│   ├── crew_person_finder.py # CrewAI crew: Researcher, Validator, Reporter
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── valid-person-finder-tool/
│       └── src/
│           ├── App.jsx     # Form + results UI (+ agentic checkbox)
│           └── App.css
└── README.md
```

## Cross-validation

Results are cross-validated from **two search sources**: DuckDuckGo **text** search and DuckDuckGo **news** search. The extractor merges results, scores by domain credibility and relevance, and boosts confidence when the same name appears in multiple sources.

---

## Bonus: Agentic framework (CrewAI)

The app includes an **agentic layer** using **CrewAI** with three agents that work in sequence. Use it by checking **“Use agentic search (CrewAI)”** in the UI, or by calling `POST /api/find-agentic` with `{ "company": "...", "designation": "..." }`.

### How it works

1. **Researcher agent**  
   - **Goal**: Find the person’s full name using the search tools.  
   - **Tools**:  
     - **Person search**: Runs the same pipeline as the non-agentic flow (query builder → DDGS text + news → extraction) and returns a summary (found/not found, name, confidence, sources).  
     - **Refined search**: Runs one extra search with a **custom query** you choose (e.g. “Meta CEO 2024”, “Facebook Chief Executive Officer name”).  
   - **Behaviour**: Calls Person search first. If the summary says results are weak or no name was found, the agent **autonomously decides** to call Refined search with a better query to improve coverage.

2. **Validator agent**  
   - **Goal**: Cross-validate the person’s name across the sources the Researcher found.  
   - **Input**: The Researcher’s summary (name(s), source URLs, confidence indication).  
   - **Behaviour**: Checks that the same name appears across multiple sources, considers source credibility, and **assigns a confidence score** (0.0–1.0) with a short justification.

3. **Reporter agent**  
   - **Goal**: Turn the Validator’s output into the **final structured JSON** for the API.  
   - **Output**: Same shape as the non-agentic API: `first_name`, `last_name`, `current_title`, `source_url`, `confidence_score`, `found`, `message`.

The crew runs with **sequential process**: Researcher → Validator → Reporter. Each task receives the previous task’s output as **context**.

### How to run the agentic pipeline

Use **Ollama** (local, no API key):

1. Install [Ollama](https://ollama.com), then run: `ollama run llama2`  
2. Optional: in `backend/.env` set `OLLAMA_MODEL=llama2`, `OLLAMA_BASE_URL=http://localhost:11434`

Then:

1. **Install backend deps** (includes `crewai` and LangChain LLM packages):

   ```bash
   cd backend && pip install -r requirements.txt
   ```

3. **Start backend and frontend** as in “How to run locally”.

4. In the UI, check **“Use agentic search (CrewAI)”** and click **Search**. The request goes to `/api/find-agentic`; the result shows an **Agentic** badge when it came from the crew.

### Code layout (agentic)

- **`backend/crew_tools.py`** – Custom CrewAI tools: `Person search` (main pipeline) and `Refined search` (single custom query).
- **`backend/crew_person_finder.py`** – Defines the three agents (Researcher, Validator, Reporter), their tasks with `context=[previous_task]`, and the sequential `Crew`; `run_agentic_find(company, designation)` runs the crew and parses the Reporter’s JSON.
- **`backend/app.py`** – Route `POST /api/find-agentic` calls `run_agentic_find` and returns the same JSON shape as `/api/find`.

## Demo video

Record a 2–3 minute screen capture showing: entering company/designation, running the search, and viewing the structured result. Optionally walk through the code structure. Upload to YouTube (unlisted) or Google Drive and add the link in this README.
