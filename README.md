# Urban Company Service Request Intake System

A web-based service request intake application built using Python, FastAPI, SQLAlchemy and SQLite. It helps support staff register customer requests, detect duplicate submissions, classify service categories, assign priorities and generate draft replies.

## Features

- Register customer service requests.
- Detect duplicate requests using customer ID and normalized message text.
- View requests with pagination.
- Retrieve individual requests.
- Update request status and triage information.
- Suggest service category, priority and draft reply.
- Support English and Hinglish messages.
- Switch between fake, fail, Gemini, Groq and Ollama providers.
- Validate AI provider output before returning it.
- Browser-based interface with loading and error messages.

## Technology Stack

- Python 3.11
- FastAPI
- Uvicorn
- SQLAlchemy
- SQLite
- Pydantic
- HTML, CSS and JavaScript
- pytest
- httpx

## Project Structure

```text
urbancompany_capstone/
│
├── app/
│   ├── static/
│   │   ├── index.html
│   │   ├── style.css
│   │   └── script.js
│   ├── __init__.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   └── triage.py
│
├── tests/
│   └── test_api.py
│
├── data/                 # Local dataset; do not commit
├── .gitignore
├── DECISIONS.md
├── SPEC.md
├── MEMO.md
├── PROMPT.md
├── AI_LOG.md
├── findings.py
├── findings.json
├── eval.py
├── eval_results.json
├── requirements.txt
└── README.md
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Sneha-Bioinformatics/urban-company-service-intake.git
cd urban-company-service-intake
```

### 2. Create a virtual environment

```bash
py -3.11 -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Add the dataset locally

Extract the supplied dataset into a folder named `data/` at the project root.

The required CSV files include:

- customers.csv
- requests.csv
- bookings.csv
- labelled_eval.csv

The data folder is not committed to GitHub.

## Run the Application

From the project root:

```bash
uvicorn app.main:app --port 8000
```

Open the application:

```text
http://127.0.0.1:8000
```

FastAPI interactive documentation:

```text
http://127.0.0.1:8000/docs
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check application health |
| POST | `/requests` | Create a service request |
| GET | `/requests` | List service requests |
| GET | `/requests/{id}` | Retrieve a request |
| PUT | `/requests/{id}` | Update a request |
| POST | `/triage` | Classify and generate a draft reply |

## AI Triage Configuration

The application supports the following providers through the `LLM_PROVIDER` environment variable:

| Provider | Description |
|---|---|
| fake | Local rule-based provider; no network required |
| fail | Simulates provider failure |
| gemini | Google Gemini provider |
| groq | Groq provider |
| ollama | Local Ollama provider |

The default provider is `fake`.

For real providers, configure the required environment variables locally. Never commit API keys or `.env` files.

## Data Findings

Run the findings script from the project root:

```bash
python findings.py
```

It generates `findings.json` containing:

- `test_account_requests`
- `duplicate_gap_p95_min`
- `urgent_breach_pct`

The duplicate detection window is **60 minutes**, based on the observed **54-minute duplicate-gap P95**. This provides a six-minute buffer while remaining within the permitted 30–120-minute range.

## Evaluation

Run the evaluation script:

```bash
python eval.py
```

The script uses the fake provider and evaluates the supplied labelled dataset without starting the server.

It generates `eval_results.json` with:

- `n`
- `category_accuracy`
- `priority_accuracy`

### Evaluation Results

| Metric | Result |
|---|---:|
| Number of records | 200 |
| Category accuracy | 100% |
| Priority accuracy | 100% |

These results describe performance on the supplied labelled dataset. They do not establish accuracy on unseen customer messages.


## Tests

Run the automated test suite:

```bash
python -m pytest -v
```

**Latest test result:** 20 passed.

The tests use in-memory SQLite and a database dependency override.

## Important Notes

- Python 3.11 is the required runtime.
- SQLite is the default database.
- The application creates database tables at startup.
- The fake provider works without an API key or network connection.
- The dataset, database file, API keys and `.env` must not be committed.

## Project Documentation

- `SPEC.md` – Software specification.
- `DECISIONS.md` – Assumptions and design decisions.
- `MEMO.md` – Pilot recommendation and evaluation discussion.
- `PROMPT.md` – AI triage prompt and examples.
- `AI_LOG.md` – AI usage record.