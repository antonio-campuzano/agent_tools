import logging
import json, os
import traceback
import numpy as np
from sentence_transformers import SentenceTransformer

from models.BackendResponse import BackendResponse

class FunctionService:
    def __init__(self):
        self.model = SentenceTransformer("BAAI/bge-small-en-v1.5")
        base_dir = os.path.dirname(os.path.abspath(__file__))
        functions_file = os.path.join(base_dir, "functions_with_embeddings.json")
        with open(functions_file, "r", encoding="utf-8") as f:
            self.functions = json.load(f)

    # --- Utilities ---
    def cosine(self, a, b):
        a, b = np.array(a), np.array(b)
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

    def _clean(self, functions):
        """Remove embeddings before returning to LLM"""
        return [{k: v for k, v in fn.items() if k != "embedding"} for fn in functions]

    # --- Filtering steps ---
    def _filter_raw(self, filters):
        return [
            fn for fn in self.functions
            if "Filters" in fn and any(tag in filters for tag in fn["Filters"])
        ]

    def _filter_combined(self, functions, filters):
        return [
            fn for fn in functions
            if sum(tag in filters for tag in fn["Filters"]) >= 2
        ]

    def _filter_embeddings(self, functions, user_query, top_n):
        q_emb = self.model.encode(user_query)
        scored = [(self.cosine(q_emb, fn["embedding"]), fn) for fn in functions if "embedding" in fn]
        scored.sort(key=lambda x: x[0], reverse=True)
        return [fn for _, fn in scored[:top_n]]

    def _normalize_filters(self, filters) -> list[str]:
        """Accepts: list | str | None. Returns clean list[str]."""
        if not filters:
            return []
        # Already a list/tuple/set
        if isinstance(filters, (list, tuple, set)):
            return [str(f).strip().lower() for f in filters if str(f).strip()]
        # String cases
        s = str(filters).strip()
        # Looks like "['a','b']" or ["a","b"]
        if (s.startswith("[") and s.endswith("]")):
            inner = s[1:-1]
            parts = inner.split(",")
            return [p.strip().strip("'\"").lower() for p in parts if p.strip()]
        # Plain comma-separated "a,b,c"
        return [p.strip().lower() for p in s.split(",") if p.strip()]
    
    def get_functions(self, user_query: str, filters: str | list | None = None, top_n: int = 15):
        try:
            filt = self._normalize_filters(filters)
            logging.debug("filters raw=%r -> normalized=%r", filters, filt)

            if not filt:
                return BackendResponse(
                    success=True, entity="AvailableFunctions",
                    message="Available functions retrieved successfully",
                    data=self._clean(self.functions[:top_n])
                )

            raw = self._filter_raw(filt)
            if len(raw) <= top_n:
                return BackendResponse(success=True, entity="AvailableFunctions",
                                    message="Available functions retrieved successfully",
                                    data=self._clean(raw))

            combined = self._filter_combined(raw, filt)
            if 0 < len(combined) <= top_n:
                return BackendResponse(success=True, entity="AvailableFunctions",
                                    message="Available functions retrieved successfully",
                                    data=self._clean(combined))
            candidates = combined if combined else raw

            top = self._filter_embeddings(candidates, user_query, top_n)
            return BackendResponse(success=True, entity="AvailableFunctions",
                                message="Available functions retrieved successfully",
                                data=self._clean(top))
        except Exception as e:
            logging.exception("Error in get_functions")
            return BackendResponse(success=False, entity="AvailableFunctions",
                                message=f"Error while retrieving functions: {e}", data=[])


