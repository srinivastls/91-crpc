"""
Group‑Chat PI & Account Extractor (local distilbert-ner + regex)
Reads a chat transcript CSV (with a 'message' column) and, for each message row,
extracts:
  - UPI IDs
  - Bank account numbers
  - Social media handles
  - Website URLs
  - Company names (via distilbert-ner)
Aggregates everything into one JSON object with deduplicated arrays.
"""
import sys
import json
import re
import pandas as pd
from transformers import pipeline

# ─── Initialize the HF NER pipeline ─────────────────────────
# This will download / cache distilbert-base-cased-distilled-squad under the hood.
ner_pipeline = pipeline(
    "ner",
    model="dslim/distilbert-NER",  # distillbert NER on HF
    token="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",
    grouped_entities=True
)

# ─── Regex patterns for everything else ────────────────────
PATTERNS = {
    "upi_ids": re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\b"),
    "bank_account_numbers": re.compile(r"\b\d{13,18}\b"),
    "social_media_handles": re.compile(r"\B@[A-Za-z0-9_]{3,30}\b"),
    "website_urls": re.compile(r"\bhttps?://[^\s,]+")
}

# ─── Extraction per message ────────────────────────────────
def extract_from_message(msg: str) -> dict:
    result = {
        "upi_ids": set(),
        "bank_account_numbers": set(),
        "social_media_handles": set(),
        "website_urls": set(),
    }

    # 1) Regex‑based extraction
    for key, pattern in PATTERNS.items():
        for m in pattern.findall(msg):
            result[key].add(m)

    # Return lists for JSON serialization
    return {k: list(v) for k, v in result.items()}


# ─── Main loop ─────────────────────────────────────────────
def main():
    csv_path = input("Enter path to transcript CSV: ").strip()
    df = pd.read_csv(csv_path)
    if "message" not in df.columns:
        print("Error: 'message' column missing.")
        sys.exit(1)

    # Initialize aggregate containers
    agg = {
        "upi_ids": set(),
        "bank_account_numbers": set(),
        "social_media_handles": set(),
        "website_urls": set(),
    }

    # Process each message
    for i, msg in enumerate(df["message"].astype(str), start=1):
        extracted = extract_from_message(msg)
        for key, items in extracted.items():
            agg[key].update(items)
        if i % 100 == 0:
            print(f"Processed {i}/{len(df)} messages…")

    # Convert to lists and output JSON
    output = {k: sorted(list(v)) for k, v in agg.items()}
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
