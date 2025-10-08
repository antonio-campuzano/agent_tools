import re
from typing import List, Tuple

class BreFunctionExtractor:
    _FUNC_NAME = re.compile(r'\b([A-Z_][A-Z0-9_]*)\s*\(', re.IGNORECASE)

    @staticmethod
    def _find_string_spans(s: str) -> List[Tuple[int, int]]:
        """Return (start, end) spans of quoted strings."""
        spans = []
        i = 0
        while i < len(s):
            ch = s[i]
            if ch in ("'", '"'):
                q = ch
                j = i + 1
                esc = False
                while j < len(s):
                    cj = s[j]
                    if cj == q and not esc:
                        spans.append((i, j + 1))
                        i = j + 1
                        break
                    if cj == "\\" and not esc:
                        esc = True
                    else:
                        esc = False
                    j += 1
                else:
                    spans.append((i, len(s)))
                    i = len(s)
            else:
                i += 1
        return spans

    @staticmethod
    def _inside_spans(idx: int, spans: List[Tuple[int, int]]) -> bool:
        for a, b in spans:
            if a <= idx < b:
                return True
        return False

    @classmethod
    def extract_functions(cls, expr: str) -> List[str]:
        """Return a list of function names appearing in the expression."""
        spans = cls._find_string_spans(expr)
        results = []

        for m in cls._FUNC_NAME.finditer(expr):
            if cls._inside_spans(m.start(), spans):
                continue
            # ignore IF inside string etc.
            name = m.group(1).upper()
            results.append(name)

        return results

    @classmethod
    def count_functions(cls, expr: str) -> int:
        return len(cls.extract_functions(expr))
