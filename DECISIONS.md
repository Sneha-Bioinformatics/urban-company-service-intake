# DECISIONS.md

# Assumptions and decisions

## 1. Duplicate detection window

**Decision: 30 minutes.**

The initial data analysis reported a 95th-percentile duplicate gap of 5 minutes after excluding test accounts and applying the assignment's date cutoff.

I selected a 30-minute duplicate detection window. This is the minimum permitted window in the assignment and provides a buffer beyond the observed duplicate gap while reducing the risk of incorrectly rejecting a genuinely new request.

Two requests are considered duplicates when:

- Their customer IDs match.
- Their messages match after lowercasing, trimming and collapsing repeated spaces.
- Their creation timestamps are within 30 minutes of each other, in either direction.

I rejected a shorter window because it is outside the permitted range. I also rejected longer windows because they could incorrectly classify separate customer requests as duplicates.

The five-minute percentile finding should be independently reproducible before final submission.

## 2. Customer and request data

- Customer IDs are normalised to the required format when analysing the supplied datasets.
- Leading zeros must be preserved in identifiers and PIN codes.
- Customer messages are stored as submitted.
- Test-account requests are excluded from the duplicate-gap calculation as required by the brief.
- Original dataset files are retained without modification.

## 3. Timestamp handling

- API timestamps use UTC.
- Input and output timestamps follow the format `YYYY-MM-DDTHH:MM:SSZ`.
- If `created_at` is not supplied, the application uses the current UTC time.
- Duplicate comparisons use the stored timestamps.

## 4. Database and storage

- SQLite is used for persistent storage.
- SQLAlchemy manages database operations.
- Database tables are created when the application starts.
- New requests initially have the status `open`.
- New requests have `null` values for category, priority and draft reply.

## 5. API behaviour

The application implements the following endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Check service availability |
| POST | `/requests` | Create a service request |
| GET | `/requests` | List service requests |
| GET | `/requests/{id}` | Retrieve one request |
| PUT | `/requests/{id}` | Update a request |
| POST | `/triage` | Generate AI triage suggestions |

The API follows the status codes and error response strings specified in the official assignment brief.

The list endpoint will support pagination using `limit` and `offset`.

Requests will be ordered by newest creation timestamp first, followed by highest ID.

A request marked `done` cannot transition back to `open` or `in_progress`.

## 6. AI triage decisions

- The system supports six fixed service categories: `ac_repair`, `plumbing`, `electrical`, `cleaning`, `salon` and `appliance_repair`.
- The supported priorities are `urgent`, `normal` and `low`.
- The fake AI provider must work without an external API or paid subscription.
- The `LLM_PROVIDER` environment variable determines the selected provider.
- AI output must be validated before being returned.
- Invalid provider output or provider failures must return the specified `llm_error` response.
- English and Hinglish messages must both be supported.

The routing, priority and reply-style policy files are used to guide triage decisions.

## 7. Priority and SLA interpretation

The official priority policy defines:

- Urgent: emergency, immediate or same-day requests and specified safety-related cues.
- Normal: tomorrow, the day after, named weekdays or requests without a specified time.
- Low: requests without urgency, such as next week or whenever convenient.

A message explicitly saying that it is not urgent must be classified as low.

Water leakage alone does not automatically mean urgent.

The SLA limits are:

| Priority | First response limit |
|---|---:|
| Urgent | 30 minutes |
| Normal | 240 minutes |
| Low | 1440 minutes |

Cancelled bookings are excluded from SLA calculations.

The bookings dataset changes the unit of `first_response_min` from minutes to seconds starting on 1 March 2026. Values from that date onwards must be converted to minutes before calculating SLA breaches.

## 8. Frontend decisions

- The frontend uses plain HTML, CSS and JavaScript.
- No frontend framework or build step is required.
- FastAPI serves the page at `/`.
- The interface provides customer request entry, AI triage, request saving and a list of recent requests.
- Loading and error states are displayed during API operations.

## 9. AI usage and implementation

ChatGPT was used to help understand the assignment, configure the Python environment, develop the initial backend implementation, troubleshoot errors and review data-analysis logic.

AI-generated code and suggestions must be reviewed, tested and understood before submission.

AI usage is documented in `AI_LOG.md`.

## 10. Remaining validation

Before final submission, the following must be completed:

- Independently verify all three findings.
- Compare all endpoint behaviour against the official API specification.
- Implement and test the AI triage feature.
- Evaluate category and priority accuracy using the labelled dataset.
- Complete automated endpoint tests using in-memory SQLite.
- Verify the frontend and error handling.
- Complete the README, SPEC, PROMPT and MEMO files.
- Confirm that no dataset ZIP, data folder, database file, `.env` file or API keys are committed to GitHub.
