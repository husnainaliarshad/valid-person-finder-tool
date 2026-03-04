# Valid Person Finder Tool

A search tool that takes a **company name** and **designation** (e.g. "Facebook" + "CEO") and finds the relevant person's first and last name from public sources (search snippets, news, company sites, LinkedIn snippets, etc.) using free, publicly available search APIs.

## Features

- **Query construction**: Accepts company and designation; expands aliases (e.g. "CEO" → "Chief Executive Officer") and builds 2–3 search query variations.
- **Search integration**: Uses [DuckDuckGo via ddgs](https://pypi.org/project/ddgs/) (no API key) for both **text** and **news** search to satisfy “at least two search sources” and cross-validate results.
- **Name extraction**: Extracts first and last name from result snippets; prefers credible domains (LinkedIn, Wikipedia, news, company sites, etc.); records source URL.
- **Structured output**: JSON with `first_name`, `last_name`, `current_title`, `source_url`, `confidence_score`, and graceful handling when no person is found.
- **Frontend**: Simple React UI to enter company/designation, submit, and view results.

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

All secrets (e.g. future Brave Search API key) must be stored in `.env` and **never hardcoded**.

## How to run locally

1. Start the **backend**: `cd backend && venv\Scripts\activate && python app.py`
2. Start the **frontend**: `cd frontend/valid-person-finder-tool && npm run dev`
3. In the browser, enter a company (e.g. "Meta") and designation (e.g. "CEO"), then click **Search**. Results show the person’s name, title, source URL, and confidence score when found.

## Project structure

```
Valid Person Finder tool/
├── backend/
│   ├── app.py              # Flask API (POST /api/find, GET /health)
│   ├── query_builder.py    # Query variations + designation aliases
│   ├── search_service.py   # DDGS text + news search, rate limiting
│   ├── extractor.py        # Name extraction, source credibility, confidence
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── valid-person-finder-tool/
│       └── src/
│           ├── App.jsx     # Form + results UI
│           └── App.css
└── README.md
```

## Cross-validation

Results are cross-validated from **two search sources**: DuckDuckGo **text** search and DuckDuckGo **news** search. The extractor merges results, scores by domain credibility and relevance, and boosts confidence when the same name appears in multiple sources.

## Demo video

Record a 2–3 minute screen capture showing: entering company/designation, running the search, and viewing the structured result. Optionally walk through the code structure. Upload to YouTube (unlisted) or Google Drive and add the link in this README.
