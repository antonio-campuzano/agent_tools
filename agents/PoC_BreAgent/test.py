import subprocess
import json
import os

def extract_valid_attributes(file_path="request.txt", fields_file="inventory_fields.json"):
    # Get the directory of the current script
    base_dir = os.path.dirname(os.path.abspath(__file__))

    # Build full paths for request.txt and inventory_fields.json
    file_path = os.path.join(base_dir, file_path)
    fields_file = os.path.join(base_dir, fields_file)

    # Read the file containing the curl command
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Clean the curl command (remove ^ and line breaks from Windows format)
    curl_command = content.replace("^\n", " ").replace("\n", " ").replace("^", "")

    # Execute the curl command
    result = subprocess.run(curl_command, shell=True, capture_output=True, text=True)

    try:
        # Parse response as JSON
        response_json = json.loads(result.stdout)
        data = response_json["d"]["data"]

        # Keep only attributes with non-empty values and convert keys to uppercase
        filtered = {k.upper(): v for k, v in data.items() if v not in ("", None)}

        # Load the inventory fields library
        with open(fields_file, "r", encoding="utf-8") as f:
            inventory_fields = json.load(f)

        # Cross: return only those objects where CleanedName exists in filtered
        matched_fields = [
            field for field in inventory_fields
            if field.get("CleanedName", "").upper() in filtered
        ]

        print("Matched attributes from inventory_fields.json:")
        print("Extracted attributes:", list(filtered.keys()))

        return matched_fields
    except Exception as e:
        print("Error:", e)
        print("Raw response:\n", result.stdout)
