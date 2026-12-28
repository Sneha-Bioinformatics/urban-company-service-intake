import csv
import json
import os

from app.triage import triage_message


def run_evaluation():
    # Use the fake provider so evaluation makes no external API calls.
    os.environ["LLM_PROVIDER"] = "fake"

    total = 0
    category_correct = 0
    priority_correct = 0

    with open(
        "data/labelled_eval.csv",
        newline="",
        encoding="utf-8"
    ) as file:
        reader = csv.DictReader(file)

        for row in reader:
            message = row["message"]

            expected_category = row["category"].strip()
            expected_priority = row["priority"].strip()

            prediction = triage_message(message)

            total += 1

            if prediction["category"] == expected_category:
                category_correct += 1

            if prediction["priority"] == expected_priority:
                priority_correct += 1

    if total == 0:
        raise ValueError("Evaluation dataset is empty")

    results = {
        "n": total,
        "category_accuracy": round(category_correct / total, 4),
        "priority_accuracy": round(priority_correct / total, 4)
    }

    with open(
        "eval_results.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(results, file, indent=4)

    print(json.dumps(results, indent=4))


if __name__ == "__main__":
    run_evaluation()