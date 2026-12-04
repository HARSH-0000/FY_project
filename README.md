# IRIUM - Multi-Agent FinTech Research and Document Analysis

IRIUM is a FinTech-focused AI research application. It routes questions through specialized LangGraph workflows, retrieves supporting information, and produces answers with evidence. It also includes document-analysis workflows for uploaded files.

The project is an MVP and is being developed iteratively.

## What it does

- **Query routing:** Classifies requests into simple, verification, and complex research paths.
- **Multi-agent research:** Uses planner, reader, evidence, writer, and critic components for complex queries.
- **Current-information retrieval:** Integrates Tavily search and source attribution.
- **Document analysis:** Includes parsing and analysis support for PDF, DOCX, text, and image inputs.
- **API and web interface:** FastAPI backend with a browser-based landing and chat interface.
- **Application services:** Includes caching, conversation memory, PII detection, report generation, and observability modules.

## Architecture

The FastAPI application exposes API routes and coordinates LangGraph workflows. The workflows call specialized agents and supporting services for LLM access, search, document processing, caching, and response generation.

Key implementation areas:

- `app/agents/` - specialized research and document agents
- `app/workflows/` - LangGraph workflow orchestration
- `app/api/routes/` - research, documents, authentication, memory, cache, reports, and health endpoints
- `app/services/` - LLM, search, document, cache, memory, PII, and reporting services
- `app/database/` - SQLAlchemy database models and session setup
- `frontend/` - landing page and chat interface
- `docs/` - feature-specific documentation

## Technology

- Python, FastAPI, Uvicorn
- LangGraph and LangChain
- Google Gemini and Groq integrations
- Tavily search
- SQLAlchemy and PostgreSQL driver
- Redis caching
- Docker and Docker Compose
- HTML, CSS, and JavaScript

## Local setup

The repository includes a Python 3.12 setup script for Windows and a `requirements.txt` file.

1. Clone the repository:

   ```bash
   git clone https://github.com/HARSH-0000/FY_project.git
   cd FY_project
   ```

2. Create and activate a Python 3.12 virtual environment, then install dependencies:

   ```powershell
   py -3.12 -m venv venv
   .\venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

   A Windows setup helper is also provided as `SETUP_WITH_312.ps1`.

3. Create a local `.env` file. Configure the provider credentials and settings used by `app/core/config.py`, including the appropriate LLM API key, `TAVILY_API_KEY`, `DATABASE_URL`, and a non-default `SECRET_KEY`. Keep credentials out of Git.

4. Start the API from the repository root:

   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

5. Open the application at `http://localhost:8000` and the API documentation at `http://localhost:8000/docs`.

Redis and database services must be configured separately when using the corresponding features. Review `docker-compose.yml` and the configuration in `app/core/config.py` for the current local service settings.

## Documentation

- [Document RAG](docs/DOCUMENT_RAG.md)
- [Observability](docs/OBSERVABILITY.md)
- [Persistent memory](docs/PERSISTENT_MEMORY.md)
- [PII protection](docs/PII_PROTECTION.md)
- [Redis caching](docs/REDIS_CACHING.md)

## Project status

This is an actively evolving MVP. Feature availability and setup requirements may change as the implementation develops.
