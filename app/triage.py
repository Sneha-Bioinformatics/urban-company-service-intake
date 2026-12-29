
import json
import os
import re

import httpx


# --------------------------------------------------
# 1. Allowed output values
# --------------------------------------------------

CATEGORIES = {
    "ac_repair",
    "plumbing",
    "electrical",
    "cleaning",
    "salon",
    "appliance_repair",
}

PRIORITIES = {"urgent", "normal", "low"}

PROVIDERS = {"fake", "fail", "gemini", "groq", "ollama"}


# --------------------------------------------------
# 2. Normalise the customer's message
# --------------------------------------------------

def normalise(message: str) -> str:
    return " ".join(message.lower().split())


# --------------------------------------------------
# 3. Detect service category
# --------------------------------------------------

def detect_category(message: str) -> str:
    text = normalise(message)

    # Rule 1: Salon has the highest precedence.
    salon_words = [
        "haircut", "hair cut", "beard", "facial",
        "waxing", "wax", "threading", "manicure",
        "pedicure", "massage", "makeup", "make up",
        "hair spa", "salon"
    ]

    if any(word in text for word in salon_words):
        return "salon"

    # Rule 2: AC problems take precedence over plumbing.
    if re.search(
        r"\b(?:ac|a/c|ca)\b|air.?condition|split unit|window unit|compressor",
        text
    ):
        return "ac_repair"

    # Rule 3: Household appliances.
    appliance_words = [
        "geyser", "ro purifier", "ro filter",
        "water purifier", "purifier", "fridge",
        "refrigerator", "washing machine",
        "wash machine", "washer", "microwave",
        "micrwoave", "chimney", "dishwasher",
        "induction", "induction cooktop",
        "cooktop", "electric stove", "hob"
    ]

    if re.search(r"\bro\b", text) or any(
        word in text for word in appliance_words
    ):
        return "appliance_repair"

    # Rule 4: Cleaning.
    cleaning_words = [
        "cleaning", "clean", "cleaner", "deep clean",
        "move-out", "move out", "sofa cleaning",
        "carpet cleaning", "bathroom cleaning",
        "kitchen cleaning", "toilet cleaning",
        "safai", "dhulai"
    ]

    if any(word in text for word in cleaning_words):
        return "cleaning"

    # Rule 5: Electrical.
    electrical_words = [
        "fan", "pankha", "light", "switch",
        "switchboard", "switch board", "socket",
        "wiring", "mcb", "doorbell", "electric"
    ]

    if any(word in text for word in electrical_words):
        return "electrical"

    # Rule 6: Plumbing.
    plumbing_words = [
        "tap", "nal", "pipe", "drain", "flush",
        "plumbing", "plumber", "leak", "leaking",
        "blockage", "blocked", "clog", "water pressure",
        "basin", "fitting", "toilet flush"
    ]

    if any(word in text for word in plumbing_words):
        return "plumbing"

    # Existing fallback for unrecognised messages.
    return "cleaning"


# --------------------------------------------------
# 4. Detect priority
# --------------------------------------------------

def detect_priority(message: str) -> str:
    text = normalise(message)

    # Low-priority phrases must be checked first.
    low_phrases = [
        "not urgent",
        "urgent nahi",
        "no rush",
        "no hurry",
        "koi jaldi nahi",
        "hurry nahi",
        "when convenient",
        "jab time mile",
        "jab convenient ho",
        "whenever free",
        "next week",
        "agle hafte",
        "this weekend",
        "this month",
        "is mahine kabhi bhi chalega"
    ]

    if any(phrase in text for phrase in low_phrases):
        return "low"

    # Urgent timing and safety cues.
    urgent_phrases = [
        "urgent",
        "emergency",
        "immediately",
        "asap",
        "right now",
        "today itself",
        "abhi",
        "turant",
        "aaj hi",
        "jaldi se jaldi",
        "chingari",
        "sparks",
        "burning smell",
        "water everywhere"
    ]

    if any(phrase in text for phrase in urgent_phrases):
        return "urgent"

    return "normal"


# --------------------------------------------------
# 5. Detect Hinglish language
# --------------------------------------------------

def is_hinglish(message: str) -> bool:
    text = normalise(message)

    hinglish_words = [
        "hai", "hain", "chahiye", "karwana",
        "karwani", "bhej do", "aa jao",
        "kal", "parso", "abhi", "turant",
        "paani", "ghar", "mein", "ka", "ki",
        "ko", "nahi", "jaldi", "koi",
        "safai", "dhulai", "pankha", "nal"
    ]

    return any(
        re.search(r"\b" + re.escape(word) + r"\b", text)
        for word in hinglish_words
    )


# --------------------------------------------------
# 6. Generate draft reply
# --------------------------------------------------

def generate_reply(message: str, priority: str) -> str:
    hinglish = is_hinglish(message)

    if hinglish:
        if priority == "urgent":
            reply = (
                "Hamari team aapki request ko urgent treat kar rahi hai. "
                "Professional assign hoga aur aapko call karega."
            )
        else:
            reply = (
                "Aapki request receive ho gayi hai. "
                "Professional assign hoga aur aapko call karega."
            )
    else:
        if priority == "urgent":
            reply = (
                "Our team is treating your request as urgent. "
                "A service professional will be assigned and will call you."
            )
        else:
            reply = (
                "Your request has been received. "
                "A service professional will be assigned and will call you."
            )

    return reply[:300]


# --------------------------------------------------
# 7. Fake provider
# --------------------------------------------------

def fake_provider(message: str) -> dict:
    category = detect_category(message)
    priority = detect_priority(message)
    draft_reply = generate_reply(message, priority)

    return {
        "category": category,
        "priority": priority,
        "draft_reply": draft_reply
    }


# --------------------------------------------------
# 8. Build real-provider prompt
# --------------------------------------------------

def build_prompt(message: str) -> str:
    return f"""
You are an assistant for an Urban Company service-request intake system.

Classify the customer's message and generate a short customer-facing reply.

CATEGORY RULES:
Choose exactly one:
ac_repair, plumbing, electrical, cleaning, salon, appliance_repair.

Apply these precedence rules:
1. Salon requests have the highest precedence.
2. AC problems take precedence over plumbing, including AC water dripping.
3. Geyser, RO purifier, fridge, washing machine, microwave,
   chimney, dishwasher, induction cooktop and electric stove
   problems are appliance_repair.
4. Bathroom, kitchen and toilet cleaning are cleaning.
5. Fan, light, switch, socket, wiring and MCB problems are electrical.
6. Household pipe, tap, drain and blockage problems are plumbing.

PRIORITY RULES:
Choose exactly one: urgent, normal, low.

- "Not urgent", "urgent nahi", "no rush", "no hurry",
  "koi jaldi nahi" and "jab time mile" mean low.
- Next week and whenever convenient mean low.
- Urgent cues include emergency, immediately, ASAP,
  right now, today itself, abhi, turant and aaj hi.
- Sparks, burning smell and water everywhere are urgent.
- Water leaking alone is not automatically urgent.
- If no urgent or low-priority cue is present, choose normal.

REPLY RULES:
- Reply in the same language as the customer.
- Use at most two short sentences.
- Maximum 300 characters.
- State that a service professional will be assigned and will call.
- For urgent requests, say the team is treating the request as urgent.
- Never promise a price or ask for payment details.

EXAMPLES:

Input: AC is not cooling. Please send someone immediately.
Output:
{{
  "category": "ac_repair",
  "priority": "urgent",
  "draft_reply": "Our team is treating your request as urgent. A service professional will be assigned and will call you."
}}

Input: Sir ghar pe haircut aur beard trim chahiye, kal shaam tak aa jao.
Output:
{{
  "category": "salon",
  "priority": "normal",
  "draft_reply": "Aapki request receive ho gayi hai. Professional assign hoga aur aapko call karega."
}}

Input: I need sofa cleaning next week, no rush.
Output:
{{
  "category": "cleaning",
  "priority": "low",
  "draft_reply": "Your request has been received. A service professional will be assigned and will call you."
}}

Return only valid JSON with exactly these keys:
category, priority, draft_reply.

Do not include Markdown fences, explanations or additional keys.

Customer message:
{message}
"""


# --------------------------------------------------
# 9. Validate provider output
# --------------------------------------------------

def validate_result(result: dict) -> dict:
    if not isinstance(result, dict):
        raise ValueError("Provider returned invalid JSON data")

    category = result.get("category")
    priority = result.get("priority")
    draft_reply = result.get("draft_reply")

    if category not in CATEGORIES:
        raise ValueError("Invalid category returned by provider")

    if priority not in PRIORITIES:
        raise ValueError("Invalid priority returned by provider")

    if not isinstance(draft_reply, str):
        raise ValueError("Invalid draft reply returned by provider")

    draft_reply = draft_reply.strip()

    if not draft_reply or len(draft_reply) > 300:
        raise ValueError(
            "Draft reply must contain 1 to 300 characters"
        )

    sentences = [
        sentence for sentence in re.split(
            r"[.!?]+", draft_reply
        )
        if sentence.strip()
    ]

    if len(sentences) > 2:
        raise ValueError(
            "Draft reply must contain at most two sentences"
        )

    return {
        "category": category,
        "priority": priority,
        "draft_reply": draft_reply
    }


def parse_json_response(content: str) -> dict:
    content = content.strip()

    content = re.sub(r"^```(?:json)?\s*", "", content)
    content = re.sub(r"\s*```$", "", content)

    return validate_result(json.loads(content))


# --------------------------------------------------
# 10. Gemini provider
# --------------------------------------------------

def gemini_provider(message: str) -> dict:
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing")

    model = os.getenv(
        "GEMINI_MODEL",
        "gemini-2.5-flash"
    )

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/"
        f"models/{model}:generateContent"
    )

    response = httpx.post(
        url,
        params={"key": api_key},
        json={
            "contents": [
                {
                    "parts": [
                        {"text": build_prompt(message)}
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json"
            }
        },
        timeout=30.0
    )

    response.raise_for_status()

    data = response.json()

    content = (
        data["candidates"][0]["content"]["parts"][0]["text"]
    )

    return parse_json_response(content)


# --------------------------------------------------
# 11. Groq provider
# --------------------------------------------------

def groq_provider(message: str) -> dict:
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing")

    model = os.getenv(
        "GROQ_MODEL",
        "llama-3.3-70b-versatile"
    )

    response = httpx.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json={
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": "Return valid JSON only."
                },
                {
                    "role": "user",
                    "content": build_prompt(message)
                }
            ],
            "response_format": {
                "type": "json_object"
            },
            "temperature": 0
        },
        timeout=30.0
    )

    response.raise_for_status()

    data = response.json()

    content = data["choices"][0]["message"]["content"]

    return parse_json_response(content)


# --------------------------------------------------
# 12. Ollama provider
# --------------------------------------------------

def ollama_provider(message: str) -> dict:
    base_url = os.getenv(
        "OLLAMA_BASE_URL",
        "http://localhost:11434"
    ).rstrip("/")

    model = os.getenv(
        "OLLAMA_MODEL",
        "llama3.2"
    )

    response = httpx.post(
        f"{base_url}/api/chat",
        json={
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": "Return valid JSON only."
                },
                {
                    "role": "user",
                    "content": build_prompt(message)
                }
            ],
            "format": "json",
            "stream": False
        },
        timeout=60.0
    )

    response.raise_for_status()

    data = response.json()

    content = data["message"]["content"]

    return parse_json_response(content)


# --------------------------------------------------
# 13. Main provider selector
# --------------------------------------------------

def triage_message(message: str) -> dict:
    # Read LLM_PROVIDER every time the function is called.
    provider = os.getenv(
        "LLM_PROVIDER",
        "fake"
    ).strip().lower()

    if provider not in PROVIDERS:
        raise ValueError("Unsupported LLM_PROVIDER")

    if provider == "fail":
        raise RuntimeError("Configured provider failure")

    if provider == "fake":
        result = fake_provider(message)

    elif provider == "gemini":
        result = gemini_provider(message)

    elif provider == "groq":
        result = groq_provider(message)

    elif provider == "ollama":
        result = ollama_provider(message)

    else:
        raise RuntimeError("Provider could not be selected")

    validated = validate_result(result)
    validated["provider"] = provider

    return validated
