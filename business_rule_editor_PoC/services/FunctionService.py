import logging
import json, os
import numpy as np
from sentence_transformers import SentenceTransformer

from models.BackendResponse import BackendResponse
# ADD imports at top
import re
from collections import Counter
from math import sqrt
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

class FunctionServiceV2:
    def __init__(self, model_name: str = "sentence-transformers/all-mpnet-base-v2"):
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        model_dir = model_name.split("/")[-1]   # e.g. "all-mpnet-base-v2"
        functions_file = os.path.join(base_dir, model_dir, "functions_with_embeddings.json")

        if not os.path.exists(functions_file):
            raise FileNotFoundError(f"Embeddings file not found: {functions_file}")

        with open(functions_file, "r", encoding="utf-8") as f:
            self.functions = json.load(f)

        # Build a generic lexical corpus per function (aligned to self.functions order)
        self._fn_corpus = []
        for fn in self.functions:
            parts = [
                fn.get("Name", ""), fn.get("Category", ""), fn.get("GroupName", ""),
                fn.get("Description", ""), fn.get("ExampleUsage", ""),
                " ".join(fn.get("UserQueryExamples", []) or [])
            ]
            self._fn_corpus.append(" | ".join(p for p in parts if p))

        # TF-IDF model over function corpora
        self._tfidf = TfidfVectorizer(ngram_range=(1, 2), min_df=1, lowercase=True)
        self._tfidf_matrix = self._tfidf.fit_transform(self._fn_corpus)
        self._tfidf_matrix = normalize(self._tfidf_matrix)  # L2-normalized

        # Pre-tokenize corpora for generic n-gram overlap (1..3)
        self._fn_ngrams = [self._ngrams_bag(t, n_min=1, n_max=3) for t in self._fn_corpus]
        self._fn_norms  = [self._l2_norm_bag(bag) for bag in self._fn_ngrams]

        # Fast index from Name -> global position in self.functions (assumes unique names)
        self._name_to_idx = {fn.get("Name", f"idx{i}"): i for i, fn in enumerate(self.functions)}


    # --- Utilities ---
    def cosine(self, a, b):
        a, b = np.array(a), np.array(b)
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

    def _clean(self, functions):
        """Remove embeddings before returning to LLM"""
        return [{k: v for k, v in fn.items() if k != "embeddings"} for fn in functions]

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

    # ---------- Generic text utilities (no hardcoded operator→function) ----------

    def _tokens(self, s: str) -> list[str]:
        """Basic alphanumeric tokenization, lowercased."""
        return re.findall(r"[a-zA-Z0-9]+", (s or "").lower())

    def _ngrams_bag(self, s: str, n_min=1, n_max=3) -> Counter:
        """Return a bag of 1..3-grams from the string."""
        toks = self._tokens(s)
        bag = Counter()
        L = len(toks)
        for n in range(n_min, n_max + 1):
            for i in range(max(0, L - n + 1)):
                ng = " ".join(toks[i:i+n])
                bag[ng] += 1
        return bag

    def _l2_norm_bag(self, bag: Counter) -> float:
        """L2 norm of an n-gram bag; returns 1.0 to avoid division by zero."""
        val = sqrt(sum(v*v for v in bag.values()))
        return val if val > 0 else 1.0

    def _cos_bag(self, a: Counter, b: Counter, norm_a: float = None, norm_b: float = None) -> float:
        """Cosine similarity between two n-gram bags."""
        if norm_a is None: norm_a = self._l2_norm_bag(a)
        if norm_b is None: norm_b = self._l2_norm_bag(b)
        # Iterate over smaller bag for speed
        if len(a) > len(b):
            a, b = b, a
            norm_a, norm_b = norm_b, norm_a
        dot = 0.0
        for k, va in a.items():
            vb = b.get(k)
            if vb:
                dot += va * vb
        return dot / (norm_a * norm_b)

    def _tfidf_scores(self, query: str) -> np.ndarray:
        """TF-IDF cosine scores aligned to self.functions order."""
        qv = self._tfidf.transform([query])
        qv = normalize(qv)
        sims = (qv @ self._tfidf_matrix.T).toarray().ravel()  # safe conversion
        return sims


    def _overlap_scores(self, query: str) -> list[float]:
        """1..3-gram overlap cosine scores aligned to self.functions order."""
        qbag = self._ngrams_bag(query, n_min=1, n_max=3)
        qnorm = self._l2_norm_bag(qbag)
        return [self._cos_bag(qbag, fbag, qnorm, fnorm) for fbag, fnorm in zip(self._fn_ngrams, self._fn_norms)]

    def _minmax(self, arr: list[float] | np.ndarray) -> np.ndarray:
        """Min-max normalize to [0,1]; returns zeros if constant."""
        a = np.asarray(arr, dtype=float)
        mn, mx = np.min(a), np.max(a)
        if mx <= mn:
            return np.zeros_like(a)
        return (a - mn) / (mx - mn)

        # ---------- Hybrid ranking (semantic + lexical + overlap) ----------
    def _filter_embeddings(self, functions, user_query, top_n):
        # 1) Semantic: max cosine across all vectors per function (subset)
        q_emb = self.model.encode(user_query)
        sem_scores = []
        best_match_text = []  # keep best matching snippet for logging/explainability
        for fn in functions:
            if "embeddings" not in fn or not fn["embeddings"]:
                sem_scores.append(0.0)
                best_match_text.append(None)
                continue
            best = -1.0
            best_text = None
            for ex in fn["embeddings"]:
                sim = self.cosine(q_emb, ex["embedding"])
                if sim > best:
                    best = sim
                    best_text = ex.get("text")
            sem_scores.append(float(max(best, 0.0)))
            best_match_text.append(best_text)

        # 2) Lexical TF-IDF: compute once globally, then project to the subset by Name
        tfidf_all = self._tfidf_scores(user_query)  # aligned to self.functions
        subset_idxs = [self._name_to_idx.get(fn.get("Name", ""), None) for fn in functions]
        lex_scores = [float(tfidf_all[i]) if i is not None else 0.0 for i in subset_idxs]

        # 3) Token n-gram overlap (1..3): compute once globally, project to subset
        ovlp_all = self._overlap_scores(user_query)  # aligned to self.functions
        ovlp_scores = [float(ovlp_all[i]) if i is not None else 0.0 for i in subset_idxs]

        # 4) Normalize each channel to [0,1] to make weights meaningful
        sem_n = self._minmax(sem_scores)
        lex_n = self._minmax(lex_scores)
        ovl_n = self._minmax(ovlp_scores)

        # 5) Combine with tunable weights (sum to 1.0)
        w_sem, w_lex, w_ovl = 0.55, 0.30, 0.15
        final = w_sem * sem_n + w_lex * lex_n + w_ovl * ovl_n

        # 6) Rank and return top N
        ranked = sorted(
            zip(final, functions, sem_scores, lex_scores, ovlp_scores, best_match_text),
            key=lambda x: x[0],
            reverse=True
        )

        # Debug log: name + final score + which snippet matched semantically
        logging.debug("Hybrid ranking for query=%r", user_query)
        for score, fn, s_sem, s_lex, s_ovl, best_txt in ranked[:max(top_n, 15)]:
            logging.debug("  %s -> final=%.4f | sem=%.4f lex=%.4f ovl=%.4f | match=%s",
                          fn.get("Name", "UNKNOWN"), score, s_sem, s_lex, s_ovl, best_txt)

        return [fn for score, fn, *_ in ranked[:top_n]]



    def _normalize_filters(self, filters) -> list[str]:
        if not filters:
            return []
        if isinstance(filters, (list, tuple, set)):
            return [str(f).strip().lower() for f in filters if str(f).strip()]
        s = str(filters).strip()
        if (s.startswith("[") and s.endswith("]")):
            inner = s[1:-1]
            parts = inner.split(",")
            return [p.strip().strip("'\"").lower() for p in parts if p.strip()]
        return [p.strip().lower() for p in s.split(",") if p.strip()]

    def _xml_escape(self, v) -> str:
        if v is None:
            return ""
        s = str(v)
        return (s.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
                .replace("'", "&apos;"))

    def xml_beautify_functions(self, functions: list[dict]) -> str:
        lines = ["<BACKEND_CONTEXT>", "  <FUNCTIONS>"]
        for fn in functions:
            name = self._xml_escape(fn.get("Name", ""))
            category = self._xml_escape(fn.get("Category", ""))
            group = self._xml_escape(fn.get("GroupName", ""))
            desc = self._xml_escape(fn.get("Description", ""))
            example = self._xml_escape(fn.get("ExampleUsage", ""))
            filters = ",".join(fn.get("Filters", []) or [])
            lines.append("    <FUNCTION>")
            lines.append(f"      <NAME>{name}</NAME>")
            if category: lines.append(f"      <CATEGORY>{category}</CATEGORY>")
            if group:    lines.append(f"      <GROUP>{group}</GROUP>")
            if filters:  lines.append(f"      <FILTERS>{self._xml_escape(filters)}</FILTERS>")
            if desc:     lines.append(f"      <DESCRIPTION>{desc}</DESCRIPTION>")
            if example:  lines.append(f"      <EXAMPLE>{example}</EXAMPLE>")
            lines.append("    </FUNCTION>")
        lines.append("  </FUNCTIONS>")
        lines.append("</BACKEND_CONTEXT>")
        return "\n".join(lines)

    # Lighter version, tokens reduction for LLM context
    def format_functions_for_llm(self, functions: list[dict]) -> str:
        """
        Produces a compact, LLM-optimized summary of available BRE functions.

        Philosophy:
        - Remove XML overhead (tags, filters, groups, categories)
        - Keep only what's semantically useful for the model: name, short description, and example
        - One function per line for easy token scanning
        - Uses natural language phrasing to help the model infer usage patterns

        Example output:
            <BACKEND_CONTEXT>
            <FUNCTIONS_SUMMARY>
            - ISNUMERIC: Checks whether a text string can be evaluated as a number. Example: ISNUMERIC("9.95").
            - CEILING: Rounds a number up to the nearest whole number. Example: CEILING(1.23).
            - JOIN: Joins multiple text strings with a given separator. Example: JOIN(",", "Hello", "World").
            </FUNCTIONS_SUMMARY>
            </BACKEND_CONTEXT>
        """
        lines = ["<BACKEND_CONTEXT>", "  <FUNCTIONS_SUMMARY>"]
        for fn in functions:
            name = fn.get("Name", "").strip()
            desc = fn.get("Description", "").strip()
            example = fn.get("ExampleUsage", "").strip().replace("&quot;", '"')

            if not name:
                continue

            # Normalize description
            if desc and not desc.endswith("."):
                desc += "."
            desc = desc[0].upper() + desc[1:] if desc else ""

            # Compact, readable line for LLM
            if example:
                lines.append(f"  - {name}: {desc} Example: {example}.")
            else:
                lines.append(f"  - {name}: {desc}")

        lines.append("  </FUNCTIONS_SUMMARY>")
        lines.append("</BACKEND_CONTEXT>")
        return "\n".join(lines)

    def get_functions(self, user_query: str, filters: str | list | None = None, top_n: int = 10):
        try:
            filt = self._normalize_filters(filters)
            logging.debug("filters raw=%r -> normalized=%r", filters, filt)

            if not filt:
                return BackendResponse(
                    success=True, entity="AvailableFunctions",
                    message="Available functions retrieved successfully",
                    data=self.xml_beautify_functions(self._clean(self.functions[:top_n]))
                )

            raw = self._filter_raw(filt)
            if len(raw) <= 1:
                return BackendResponse(
                    success=True, entity="AvailableFunctions",
                    message="Available functions retrieved successfully",
                    data=self.xml_beautify_functions(self._clean(raw))
                )
            # combined = self._filter_combined(raw, filt)
            # if 0 < len(combined) <= top_n:
            #     return BackendResponse(success=True, entity="AvailableFunctions",
            #                         message="Available functions retrieved successfully",
            #                         data=self.xml_beautify_functions(self._clean(combined)))
            # candidates = combined if combined else raw
            top = self._filter_embeddings(raw, user_query, top_n)
            # print filtered functions
            cleaned_top = self._clean(top)
            for f in cleaned_top:
                print("Selected function: %s", f.get("Name", "UNKNOWN"))

            return BackendResponse(
                success=True, entity="AvailableFunctions",
                message="Available functions retrieved successfully",
                data=self.format_functions_for_llm(cleaned_top)
            )
        except Exception as e:
            logging.exception("Error in get_functions")
            return BackendResponse(
                success=False, entity="AvailableFunctions",
                message=f"Error while retrieving functions: {e}", data=[]
            )
