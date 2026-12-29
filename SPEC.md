# Urban Company Service Request Intake System
## Software Specification

### 1. Project Overview

The Urban Company Service Request Intake System is a web-based application for registering, classifying and managing customer service requests.

The system provides a FastAPI backend, SQLite database, browser-based frontend and AI-powered triage functionality.

### 2. Technology Stack

- Python 3.11
- FastAPI
- Uvicorn
- SQLAlchemy ORM
- SQLite
- HTML, CSS and JavaScript
- Pytest for automated testing

The application must run using:

`uvicorn app.main:app --port 8000`

### 3. Database Specification

The application must create a `requests` table at startup.

Each service request contains:

| Field | Type | Requirement |
|---|---|---|
| id | Integer | Primary key |
| customer_id | String | 1–20 characters |
| message | String | 5–500 characters |
| pin_code | String | Exactly 6 digits; first digit cannot be zero |
| status | String | open, in_progress or done |
| created_at | DateTime | UTC timestamp |
| category | String / null | One of six categories |
| priority | String / null | urgent, normal or low |
| draft_reply | String / null | Maximum 300 characters |

The database URL must be read from `DATABASE_URL` at application startup. The default is `sqlite:///./service.db`.

### 4. API Endpoints

#### 4.1 Health Check

`GET /health`

Returns HTTP 200:

`{"status": "ok"}`

#### 4.2 Create Service Request

`POST /requests`

Creates a new service request.

Required fields:
- customer_id
- message
- pin_code

Optional field:
- created_at

Returns HTTP 201 with the complete created request.

New requests must have:
- status = open
- category = null
- priority = null
- draft_reply = null

#### 4.3 List Service Requests

`GET /requests`

Supports:
- limit: default 20, minimum 1, maximum 100
- offset: default 0, minimum 0

Returns the total number of requests and the requested page of items.

Requests must be sorted by newest created_at first, with highest ID first when timestamps match.

#### 4.4 Retrieve a Service Request

`GET /requests/{id}`

Returns the requested service request.

If the ID does not exist, return HTTP 404 with:

`request_not_found`

#### 4.5 Update a Service Request

`PUT /requests/{id}`

The status field is required.

Optional fields:
- category
- priority
- draft_reply

Allowed statuses:
- open
- in_progress
- done

A request with status `done` cannot be reopened or moved to `in_progress`.

All other status transitions are allowed, including `done` to `done`.

If an optional field is omitted or explicitly set to null, its existing value must remain unchanged.

Invalid transitions return HTTP 400:

`invalid_transition`

A missing request returns HTTP 404:

`request_not_found`

Rejected updates must not modify the database.

#### 4.6 AI Triage

`POST /triage`

Accepts:

`{"message": "Customer service message"}`

The endpoint must classify the message and generate a customer reply.

Returns:
- category
- priority
- draft_reply
- provider

The endpoint must not create or modify a database record.

If the LLM provider fails, return HTTP 500:

`llm_error`

### 5. Input Validation

- customer_id must contain 1–20 characters.
- message must contain 5–500 characters.
- pin_code must contain exactly six digits and cannot start with zero.
- created_at, when supplied, must follow the exact UTC format `YYYY-MM-DDTHH:MM:SSZ`.
- Timestamps must be stored and returned at whole-second precision.
- Invalid request input must return HTTP 422.

### 6. Duplicate Request Detection

A request is considered a duplicate when:

1. The customer ID matches.
2. The messages match after converting to lowercase, trimming and collapsing repeated whitespace.
3. The difference between their creation timestamps is within 60 minutes, in either direction.

A duplicate request must not be stored.

Return HTTP 400:

`duplicate_request`

The duplicate window is **60 minutes**, selected using the dataset analysis documented in `DECISIONS.md`. The observed duplicate-gap 95th percentile is 54 minutes, so the selected window provides a six-minute buffer while remaining within the permitted 30–120-minute range.

The API must reject matching requests within this window and accept matching requests when the time difference exceeds 60 minutes.


### 7. AI Classification Rules

Every message must receive exactly one category.

Allowed categories:

- `ac_repair`
- `plumbing`
- `electrical`
- `cleaning`
- `salon`
- `appliance_repair`

#### Category routing precedence

Apply the first matching rule:

1. Salon-related services such as haircut, facial, waxing, manicure, massage and makeup → salon.
2. Problems with the AC unit itself, including water dripping from the AC → ac_repair.
3. Geyser, RO purifier, fridge, washing machine, microwave and chimney problems → appliance_repair.
4. Bathroom, kitchen or toilet cleaning → cleaning.
5. Fan, light, switch, socket, wiring and MCB problems → electrical.
6. House plumbing leaks, blockages and breakages → plumbing.

The classifier must understand common Hinglish terms and known typos, including:
- safai and dhulai → cleaning
- pankha → fan
- switch board and switchboard → electrical
- CA → AC

### 8. Priority Classification Rules

Allowed priorities:

- `urgent`
- `normal`
- `low`

#### Urgent

Assign urgent when the message includes explicit urgent or emergency wording, such as:
- urgent
- emergency
- now
- immediately
- ASAP
- today itself
- urgent hai
- emergency hai
- abhi
- turant
- aaj hi
- jaldi se jaldi

Water everywhere, sparks and burning smells are also urgent indicators.

#### Normal

Normal is the default priority when no urgent or low-priority indicators apply.

Examples:
- tomorrow
- day after tomorrow
- a named weekday
- no specified timing

#### Low

Assign low when the customer explicitly indicates there is no rush.

Examples:
- no rush
- next week
- whenever free
- this weekend is fine
- this month is fine
- when convenient
- urgent nahi hai
- not urgent

The phrase "not urgent" must never be interpreted as urgent.

Water leaking or running by itself is not sufficient to classify a request as urgent.

### 9. Draft Customer Reply Rules

The generated reply must:

- Contain no more than two short sentences.
- Contain no more than 300 characters in total.
- Use simple English for English messages.
- Use Hinglish for Hinglish messages.
- Explain that a service professional will be assigned and will call.
- Explicitly state that the team is treating the request as urgent when priority is urgent.
- Never promise a price.
- Never request payment details.

### 10. LLM Provider Configuration

The provider must be controlled by the `LLM_PROVIDER` environment variable.

Supported values:

- `fake`
- `fail`
- `gemini`
- `groq`
- `ollama`

The provider must be read on every triage call.

The fake provider must work without network access.

The fail provider must always raise an error, resulting in HTTP 500 with `llm_error`.

### 11. Frontend Requirements

The application must serve its frontend from `/`.

Static files must be served from `/static`.

The frontend must provide:

- Dashboard with total, open, in-progress and completed request counts.
- Service request creation form.
- Customer ID, PIN code and service description inputs.
- AI-powered triage interface.
- Classification result and suggested customer reply display.
- Service request list.
- Status filtering.
- Request status update controls.
- Pagination and refresh functionality.
- Loading indicators and error messages.
- Success feedback after successful operations.

The following HTML element IDs are required:

- `customer-id`
- `pin-code`
- `message`
- `triage-btn`
- `save-btn`
- `loading`
- `error-box`
- `result-category`
- `result-priority`
- `result-reply`
- `requests-list`

### 12. Error Handling

| Situation | HTTP Status | Error |
|---|---:|---|
| Request not found | 404 | request_not_found |
| Duplicate request | 400 | duplicate_request |
| Invalid status transition | 400 | invalid_transition |
| LLM provider failure | 500 | llm_error |
| Invalid input | 422 | FastAPI validation error |

Internal provider errors and sensitive credentials must not be exposed to clients.

### 13. Evaluation Requirements

The fake provider must be evaluated against the labelled evaluation dataset.

Evaluation must calculate:

- Number of evaluated messages (`n`)
- Category accuracy
- Priority accuracy

Accuracy must be rounded to three decimal places.

Target performance:

- Category accuracy: at least 0.90
- Priority accuracy: at least 0.85

The evaluation script must run using:

`python eval.py`

It must not require the API server to be running.

It must use `LLM_PROVIDER=fake` and write the results to `eval_results.json`.

### 14. Dataset Findings

The data analysis script must run using:

`python findings.py`

It must produce `findings.json` containing:

- `test_account_requests`
- `duplicate_gap_p95_min`
- `urgent_breach_pct`

The calculations must follow the official dataset analysis definitions.

### 15. Testing Requirements

Automated tests must verify:

- Health check.
- Successful request creation.
- Duplicate request rejection.
- Duplicate detection within the 60-minute window.
- Acceptance of the same request after the 60-minute window.
- Acceptance of the same message from a different customer.
- Request listing and pagination.
- Retrieving an existing request.
- Handling a missing request.
- Successful request updates.
- Invalid status transitions.
- AI triage success.
- AI provider failure.
- Invalid PIN code.
- Invalid message length.

Tests must be runnable using:

`python -m pytest -v`

The current test suite contains 15 tests, including the three duplicate-window tests.


### 16. Documentation and Submission

The project must include:

- `SPEC.md`
- `DECISIONS.md`
- `MEMO.md`
- `AI_LOG.md`
- `PROMPT.md`
- `findings.py`
- `findings.json`
- `eval.py`
- `eval_results.json`
- `README.md`
- Automated tests

The README must explain installation, application startup, testing and evaluation.

Dataset files, database files, virtual environments, `.env` files and API credentials must not be committed to the public GitHub repository.

The completed project must be committed to the main branch of a public GitHub repository.