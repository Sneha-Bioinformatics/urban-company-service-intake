# AI Usage Log

## 1. Tools

- **ChatGPT (GPT-6):** Used for project planning, Python code implementation, debugging, evaluation, reviewing results and preparing documentation.
- **Visual Studio Code:** Used to create and edit project files.
- **PowerShell:** Used to run Python scripts, execute tests and verify application behaviour.

## 2. Chat logs

### Chat 1 – Capstone implementation and documentation

**Tool:** ChatGPT (GPT-6)

**Stage:** Specification, backend development, frontend development, evaluation and documentation.

**Used for:** Understanding project requirements, implementing the service, validating evaluation results and preparing submission documents.

**My key prompts:**

1. You are a back-end engineer building the Urban Company service-request intake service provide steps according to the project requirements

2. Is it valid to have 100 percent accuracy in this case

3. Create the documentation for the capstone project

**What you gave:**

1. Provided step-by-step guidance for backend implementation, frontend development, API testing and project structure.
2. Explained evaluation accuracy, dataset independence and the limitations of reporting perfect accuracy.
3. Helped with preparing documentation files.

**Corrections:**

- An incorrect duplicate-gap P95 value was initially suggested. The generated findings output was checked and showed 5 minutes, so the duplicate-window decision was revised to 30 minutes.

## 3. One catch

The AI initially suggested an incorrect duplicate-gap P95 value of 54 minutes. Running `findings.py` produced 5 minutes instead. The discrepancy was identified by checking the generated output, and the duplicate-window decision was revised to 30 minutes.