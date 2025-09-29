import os
from sentence_transformers import SentenceTransformer
import json

# load model
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

base_dir = os.path.dirname(os.path.abspath(__file__))
functions_file = os.path.join(base_dir, "functions_lib.json")
# load functions
with open(functions_file, "r", encoding="utf-8") as f:
    functions = json.load(f)

# build embeddings
for fn in functions:
    text = fn["Description"] + " " + fn.get("ExampleUsage", "")
    fn["embedding"] = model.encode(text).tolist()

# now you can save them back to disk
with open("functions_with_embeddings.json", "w", encoding="utf-8") as f:
    json.dump(functions, f, indent=2)
