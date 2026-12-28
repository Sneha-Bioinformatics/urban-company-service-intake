
import csv
import json
import math
from datetime import datetime


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def norm_customer_id(value):
    digits = "".join(
        character for character in value
        if character.isdigit()
    )
    return "C" + digits.zfill(6)


def parse_ts(value):
    formats = (
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d %b %Y %I:%M %p"
    )

    for fmt in formats:
        try:
            return datetime.strptime(value.strip(), fmt)
        except ValueError:
            pass

    raise ValueError(f"Invalid timestamp: {value}")


def calculate_findings():

    customers = read_csv("data/customers.csv")
    requests = read_csv("data/requests.csv")
    bookings = read_csv("data/bookings.csv")

    # 1. Identify test customers
    test_ids = {
        norm_customer_id(customer["customer_id"])
        for customer in customers
        if customer["name"].strip().upper().startswith("TEST")
    }

    test_account_requests = sum(
        1 for request in requests
        if norm_customer_id(request["customer_id"]) in test_ids
    )

    # 2. Calculate duplicate gap P95
    request_lookup = {
        request["request_id"]: request
        for request in requests
    }

    cutoff = datetime(2026, 3, 18)
    duplicate_gaps = []

    for request in requests:

        if not request["dup_of"].strip():
            continue

        customer_id = norm_customer_id(
            request["customer_id"]
        )

        if customer_id in test_ids:
            continue

        received_at = parse_ts(request["received_at"])

        if received_at >= cutoff:
            continue

        original = request_lookup.get(request["dup_of"])

        if original is None:
            continue

        original_at = parse_ts(original["received_at"])

        gap = abs(
            (received_at - original_at).total_seconds()
        ) / 60

        duplicate_gaps.append(gap)

    if not duplicate_gaps:
        raise ValueError("No labelled duplicate gaps found")

    duplicate_gaps.sort()

    position = math.ceil(0.95 * len(duplicate_gaps))

    duplicate_gap_p95_min = round(
        duplicate_gaps[position - 1]
    )

    # 3. Calculate urgent SLA breach percentage
    urgent_total = 0
    urgent_breaches = 0

    for booking in bookings:

        if booking["priority"] != "urgent":
            continue

        if booking["status"] == "cancelled":
            continue

        if not booking["first_response_min"].strip():
            continue

        response_time = float(
            booking["first_response_min"]
        )

        # Values from March 1 onwards are seconds.
        if booking["slot_date"] >= "2026-03-01":
            response_time /= 60

        urgent_total += 1

        if response_time > 30:
            urgent_breaches += 1

    if urgent_total == 0:
        raise ValueError("No eligible urgent bookings found")

    urgent_breach_pct = round(
        urgent_breaches / urgent_total * 100,
        1
    )

    findings = {
        "test_account_requests": test_account_requests,
        "duplicate_gap_p95_min": duplicate_gap_p95_min,
        "urgent_breach_pct": urgent_breach_pct
    }

    with open(
        "findings.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            findings,
            file,
            indent=4
        )

    print("Findings generated successfully!")
    print(json.dumps(findings, indent=4))


if __name__ == "__main__":
    calculate_findings()
