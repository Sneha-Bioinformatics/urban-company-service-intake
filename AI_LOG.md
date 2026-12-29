# AI Usage Log

## 1. Chat logs

### Chat 1 – Documentation and final validation

Tool: ChatGPT (GPT-6)

Stage: Documentation, duplicate detection decisions, AI usage logging and submission preparation.

Used for: Reviewing and correcting capstone documentation, validating project findings and preparing the final AI usage log.

**My key prompts:**

1. You are a back-end engineer building the Urban Company service-request intake service provide steps according to the project requirements

2. Is it valid to have 100 percent accuracy in this case

3. Create the documentation for the capstone project

**What you gave:**

1. Provided step-by-step guidance for backend implementation, frontend development, API testing and project structure.
2. Explained evaluation accuracy, dataset independence and the limitations of reporting perfect accuracy.
3. Helped with preparing documentation files.

Corrections:

- The initial AI-generated documentation did not fully follow the assignment's prescribed AI log format. I reviewed the official instructions and revised the document to include the required sections: Tool, Stage, Used for, My key prompts, What you gave and Corrections.

## 2. Tools

- ChatGPT (GPT-6): Project planning, implementation guidance, debugging, evaluation, documentation and final review.
- Visual Studio Code: Creating and editing project files.
- PowerShell: Running Python scripts, executing tests and verifying application behaviour.

## 3. One catch

AI initially suggested an incorrect duplicate-gap P95 value of 5 minutes. I reran `findings.py` and checked the generated `findings.json`, which reported 54 minutes. I corrected the duplicate detection window to 60 minutes and updated the related documentation.