import os
import json
from sentence_transformers import SentenceTransformer

# --- Config ---
MODEL_NAME = "sentence-transformers/all-mpnet-base-v2"
OUTPUT_FILENAME = "functions_with_embeddings.json"

# --- Load model ---
print(f"Loading model: {MODEL_NAME}")
model = SentenceTransformer(MODEL_NAME)

# --- Paths ---
base_dir = os.path.dirname(os.path.abspath(__file__))
functions_file = os.path.join(base_dir, "functions_lib_with_examples.json")

# Carpeta de salida: ./<model-name>/
model_dir = MODEL_NAME.split("/")[-1]   # e.g. "all-mpnet-base-v2"
output_dir = os.path.join(base_dir, model_dir)
os.makedirs(output_dir, exist_ok=True)
output_path = os.path.join(output_dir, OUTPUT_FILENAME)

# --- Load functions ---
with open(functions_file, "r", encoding="utf-8") as f:
    functions = json.load(f)

# --- Build embeddings (multi-vector) ---
for fn in functions:
    fn["embeddings"] = []

    # user query examples
    for ex in fn.get("UserQueryExamples", []):
        fn["embeddings"].append({
            "type": "user_example",
            "text": ex,
            "embedding": model.encode(ex).tolist()
        })

    # description
    if "Description" in fn and fn["Description"]:
        fn["embeddings"].append({
            "type": "description",
            "text": fn["Description"],
            "embedding": model.encode(fn["Description"]).tolist()
        })

    # example usage
    if "ExampleUsage" in fn and fn["ExampleUsage"]:
        fn["embeddings"].append({
            "type": "example_usage",
            "text": fn["ExampleUsage"],
            "embedding": model.encode(fn["ExampleUsage"]).tolist()
        })

# --- Save ---
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(functions, f, indent=2)

print(f"Multi-vector embeddings generated with {MODEL_NAME}")
print(f"Saved to: {output_path}")
