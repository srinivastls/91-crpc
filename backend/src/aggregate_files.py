import json
from pathlib import Path


def aggregate_files(
    input_files,
    output_file="output/aggregated_extracted_info.json",
    classification_file=None
):
    """
    Merge extracted info from input_files into an existing aggregated file (if any).
    Also adds admin & decoy numbers from a classification file.
    """

    # 🗄 Load existing aggregate if it exists
    upi_ids = set()
    emails = set()
    bank_accounts = set()
    links = set()
    phone_numbers = set()
    social_handles = set()

    if Path(output_file).exists():
        print(f"Loading existing aggregated file: {output_file}")
        with open(output_file, "r", encoding="utf-8") as f:
            existing_data = json.load(f)
        upi_ids.update(existing_data.get("upi_ids", []))
        emails.update(existing_data.get("emails", []))
        bank_accounts.update(existing_data.get("bank_accounts", []))
        links.update(existing_data.get("links", []))
        phone_numbers.update(existing_data.get("phone_numbers", []))
        social_handles.update(existing_data.get("social_handles", []))

    admin_numbers = set()
    decoy_numbers = set()

    # 🔄 Process new input files
    for file in input_files:
        print(f"Processing: {file}")
        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data, dict):
            upi_ids.update(data.get("upi_ids", []))
            emails.update(data.get("emails", []))
            bank_accounts.update(data.get("bank_accounts", []))
            links.update(data.get("links", []))
            phone_numbers.update(data.get("phone_numbers", []))
            social_handles.update(data.get("social_handles", []))
        elif isinstance(data, list):
            for item in data:
                if not isinstance(item, dict):
                    continue
                # Add mobile_number directly
                mobile = item.get("mobile_number")
                if mobile:
                    phone_numbers.add(mobile.strip())

                extracted = item.get("extracted", {})
                upi_ids.update(extracted.get("upi_ids", []))
                emails.update(extracted.get("emails", []))
                bank_accounts.update(extracted.get("bank_accounts", []))
                links.update(extracted.get("links", []))
                phone_numbers.update(extracted.get("phone_numbers", []))
                social_handles.update(extracted.get("social_handles", []))

    # 🧩 Add admin & decoy numbers
    if classification_file and Path(classification_file).exists():
        print(f"Processing classification file: {classification_file}")
        with open(classification_file, "r", encoding="utf-8") as f:
            classifications = json.load(f)

        for number, label in classifications.items():
            if label == "admin":
                admin_numbers.add(number)
            elif label == "decoy":
                decoy_numbers.add(number)

    # 📦 Final output
    result = {
        "upi_ids": sorted(upi_ids),
        "emails": sorted(emails),
        "bank_accounts": sorted(bank_accounts),
        "links": sorted(links),
        "phone_numbers": sorted(phone_numbers.union(admin_numbers, decoy_numbers)),
        "social_handles": sorted(social_handles)
    }

    # ✅ Save
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=4, ensure_ascii=False)

    print(f"\n✅ Aggregation updated! Saved to: {output_file}")
    return result


if __name__ == "__main__":
    # Example usage
    files = ["output/extracted_info_azure.json"]

    classification = "output/decoy_classification_azure.json"

    aggregate_files(
        input_files=files,
        output_file="output/aggregated_extracted_info.json",
        classification_file=classification
    )