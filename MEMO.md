# Memo: Urban Company Service Request Intake System

**To:** Meera Nair, Head of Support Operations  
**Subject:** Recommendation for a support-team pilot

## Decision:

Pilot with changes, starting with a limited support team and human review of AI suggestions.

## What it does:

The service stores customer requests, detects duplicate submissions and manages request status through a FastAPI backend and SQLite database.

It also suggests a service category, priority and draft reply using a rule-based fake AI provider, with a browser-based interface for support staff.

## Evidence:

The evaluation covered 200 labelled messages and reported 100% category accuracy and 100% priority accuracy. These results are measured on the supplied dataset; independence from rule development has not been established, so they do not prove performance on unseen messages.

The reproducible data findings report 455 test-account requests, a 54-minute duplicate-gap P95 and a 40.6% urgent-response SLA breach rate. A 60-minute duplicate window was selected to cover the observed P95 with a small buffer. Fifteen API tests passed, including tests for duplicate-window behaviour.

## Risks:

The main risk is incorrect classification of unfamiliar or ambiguous customer messages. The rule-based provider may perform differently on messages outside the evaluation dataset, and incorrect priority suggestions could affect support response decisions.

## Next step:

Run a limited pilot with support-agent review of every category and priority suggestion, and collect new labelled messages to evaluate performance before wider deployment.

---

## 1. Which three inputs make your system fail, and why?

1. Messages shorter than 5 or longer than 500 characters are rejected by input validation.
2. Messages with unfamiliar wording, spelling or mixed meanings may be assigned the wrong category or priority by the rule-based provider.
3. If a real LLM provider is selected without its required API key or with an unavailable service, triage can fail and return an error.

## 2. Which number would you not trust first?

The 100% category and priority accuracy would be my first concern. It is measured on 200 supplied examples, and we have not established whether those examples were independent of rule development. It needs validation on unseen messages.

## 3. What would a version without the AI feature cost us?

Support agents would need to classify requests and draft replies manually. This would increase handling time and workload, reduce consistency in category and priority assignment, and make it harder to prioritise urgent requests quickly.