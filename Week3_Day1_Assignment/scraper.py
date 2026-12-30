
import json
import time
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_URL = "https://www.tnagrisnet.tn.gov.in"

PAGE_URL = f"{BASE_URL}/home/schemes/en?dept=A"

SCHEMES_API = f"{BASE_URL}/Scheme_master/getSchemesYear/A"

INPUT_TYPE_API = (
    f"{BASE_URL}/Scheme_master/loadInputTypeYear/{{scheme_id}}/A"
)

COMPONENT_API = (
    f"{BASE_URL}/Scheme_master/getInputClassYear/{{input_type_id}}/A"
)

DETAIL_API = f"{BASE_URL}/Scheme_master/viewSchemeYear"

OUTPUT_FILE = Path(__file__).resolve().parent / "schemes_detailed.json"


# --------------------------------------------------
# CREATE SESSION
# --------------------------------------------------

session = requests.Session()

session.headers.update({
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json;charset=UTF-8",
    "Origin": BASE_URL,
    "Referer": PAGE_URL
})


# --------------------------------------------------
# HELPER: MAKE API REQUEST
# --------------------------------------------------

def get_api_response(url, payload=None):

    try:
        if payload is None:
            response = session.post(url, timeout=30)
        else:
            response = session.post(
                url,
                json=payload,
                timeout=30
            )

        response.raise_for_status()

        try:
            return response.json()

        except ValueError:
            return response.text

    except requests.RequestException as error:
        print(f"API request failed: {url}")
        print(f"Reason: {error}")
        return None


# --------------------------------------------------
# HELPER: EXTRACT TEXT FROM HTML
# --------------------------------------------------

def extract_text(data):

    if data is None:
        return ""

    if isinstance(data, str):

        soup = BeautifulSoup(data, "html.parser")

        for element in soup([
            "script",
            "style",
            "noscript"
        ]):
            element.decompose()

        return soup.get_text(" ", strip=True)

    if isinstance(data, dict):

        text_parts = []

        for value in data.values():
            extracted = extract_text(value)

            if extracted:
                text_parts.append(extracted)

        return " ".join(text_parts)

    if isinstance(data, list):

        text_parts = [
            extract_text(item)
            for item in data
        ]

        return " ".join(
            part for part in text_parts if part
        )

    return str(data)


# --------------------------------------------------
# HELPER: NORMALIZE API RESPONSE TO LIST
# --------------------------------------------------

def as_list(data):

    if isinstance(data, list):
        return data

    if isinstance(data, dict):

        # Handle common API response wrappers.
        for key in [
            "data",
            "result",
            "records",
            "schemes",
            "items"
        ]:

            if isinstance(data.get(key), list):
                return data[key]

        print("Unexpected API object:", list(data.keys()))

    return []


# --------------------------------------------------
# STEP 1: GET ALL SCHEMES
# --------------------------------------------------

def get_schemes():

    print("\nFetching Agriculture schemes...")

    data = get_api_response(SCHEMES_API)

    schemes = as_list(data)

    print(f"Total schemes found: {len(schemes)}")

    return schemes


# --------------------------------------------------
# STEP 2: GET INPUT TYPES
# --------------------------------------------------

def get_input_types(scheme_id):

    url = INPUT_TYPE_API.format(
        scheme_id=scheme_id
    )

    data = get_api_response(url)

    return as_list(data)


# --------------------------------------------------
# STEP 3: GET COMPONENTS
# --------------------------------------------------

def get_components(input_type_id):

    url = COMPONENT_API.format(
        input_type_id=input_type_id
    )

    data = get_api_response(url)

    return as_list(data)


# --------------------------------------------------
# STEP 4: GET DETAILED SCHEME INFORMATION
# --------------------------------------------------

def get_scheme_details(scheme_id, class_id):

    payload = {
        "dept": "A",
        "scheme_id": str(scheme_id),
        "class_id": str(class_id)
    }

    return get_api_response(
        DETAIL_API,
        payload
    )


# --------------------------------------------------
# MAIN SCRAPER
# --------------------------------------------------

def main():

    print("=" * 60)
    print("TAMIL NADU AGRICULTURE SCHEME SCRAPER")
    print("=" * 60)

    # Establish a fresh website session.
    try:
        page = session.get(
            PAGE_URL,
            timeout=30
        )
        page.raise_for_status()

        print("Website session established.")

    except requests.RequestException as error:
        print("Could not establish website session:", error)
        return

    schemes = get_schemes()

    if not schemes:
        print("No schemes returned. Stopping.")
        return

    all_records = []

    for index, scheme in enumerate(schemes, start=1):

        scheme_id = scheme.get("scheme_id")
        scheme_name = scheme.get("Scheme_Name", "Unknown scheme")

        print("\n" + "=" * 60)
        print(f"Scheme {index}/{len(schemes)}: {scheme_name}")
        print(f"Scheme ID: {scheme_id}")

        scheme_record = {
            "department": "Agriculture - Farmers Welfare",
            "department_code": "A",
            "scheme_id": str(scheme_id),
            "scheme_name": scheme_name,
            "scheme_name_tamil": scheme.get(
                "Scheme_Name_Tamil", ""
            ),
            "input_types": [],
            "details": [],
            "errors": []
        }

        if not scheme_id:
            scheme_record["errors"].append(
                "Scheme ID missing"
            )
            all_records.append(scheme_record)
            continue

        # Get input types for this scheme.
        input_types = get_input_types(scheme_id)

        print(f"Input types found: {len(input_types)}")

        for input_type in input_types:

            input_type_id = input_type.get("input_type_id")

            input_type_name = input_type.get(
                "input_type_name", ""
            )

            input_record = {
                "input_type_id": str(input_type_id),
                "input_type_name": input_type_name,
                "components": []
            }

            if not input_type_id:
                scheme_record["errors"].append(
                    f"Input type ID missing for {input_type_name}"
                )
                continue

            # Get components for this input type.
            components = get_components(input_type_id)

            print(
                f"  Input type: {input_type_name}"
                f" | Components: {len(components)}"
            )

            for component in components:

                class_id = component.get("class_id")

                class_name = component.get(
                    "class_Name",
                    component.get("class_name", "")
                )

                component_record = {
                    "class_id": str(class_id),
                    "class_name": class_name,
                    "class_name_tamil": component.get(
                        "class_name_Tamil", ""
                    )
                }

                input_record["components"].append(
                    component_record
                )

                if not class_id:
                    scheme_record["errors"].append(
                        f"Class ID missing for {class_name}"
                    )
                    continue

                # Retrieve detailed scheme information.
                detail_response = get_scheme_details(
                    scheme_id,
                    class_id
                )

                if detail_response is None:
                    scheme_record["errors"].append(
                        f"Details request failed for class {class_id}"
                    )
                    continue

                detail_text = extract_text(detail_response)

                detail_record = {
                    "scheme_id": str(scheme_id),
                    "scheme_name": scheme_name,
                    "input_type_id": str(input_type_id),
                    "input_type_name": input_type_name,
                    "class_id": str(class_id),
                    "class_name": class_name,
                    "source_url": PAGE_URL,
                    "details_text": detail_text,
                    "raw_response": detail_response
                }

                scheme_record["details"].append(detail_record)

                print(f"    Extracted: {class_name}")

                # Small delay between requests.
                time.sleep(0.3)

            scheme_record["input_types"].append(
                input_record
            )

            time.sleep(0.3)

        all_records.append(scheme_record)

    # --------------------------------------------------
    # SAVE RESULTS
    # --------------------------------------------------

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            all_records,
            file,
            ensure_ascii=False,
            indent=4
        )

    total_details = sum(
        len(scheme["details"])
        for scheme in all_records
    )

    print("\n" + "=" * 60)
    print("SCRAPING COMPLETED")
    print("=" * 60)

    print(f"Total schemes processed: {len(all_records)}")
    print(f"Detailed records extracted: {total_details}")

    print(f"\nOutput saved to: {OUTPUT_FILE}")

    schemes_with_errors = sum(
        bool(scheme["errors"])
        for scheme in all_records
    )

    print(
        f"Schemes with extraction errors: "
        f"{schemes_with_errors}"
    )


if __name__ == "__main__":
    main()
