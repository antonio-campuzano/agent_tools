import re
from typing import List, Tuple

class BreExpressionNormalizer:
    """
    Utility class for post-processing and normalizing BRE expressions.
    Ensures expressions follow syntax standards:
      • Converts single-quoted literals ('...') → double quotes ("...")
      • Normalizes boolean comparisons (= true / = false / = 1 / = 0)
    """

    _BOOLEAN_CMP = re.compile(
        r'(?P<attr>(?:\$\w+|GETATTRIBUTEVALUE\(\s*"[^"]+"\s*\)))\s*=\s*(?P<val>true|TRUE|1|false|FALSE|0)\b'
    )

    @staticmethod
    def _find_string_spans(s: str) -> List[Tuple[int, int, str]]:
        """
        Find all quoted string spans in a text.
        Returns tuples of (start_index, end_index, quote_char).
        """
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
                        spans.append((i, j + 1, q))
                        i = j + 1
                        break
                    if cj == '\\' and not esc:
                        esc = True
                    else:
                        esc = False
                    j += 1
                else:
                    spans.append((i, len(s), q))
                    i = len(s)
                    break
            else:
                i += 1
        return spans

    @classmethod
    def _replace_single_quoted(cls, s: str) -> str:
        """
        Replace literals delimited by single quotes ('...') with double quotes ("..."),
        keeping apostrophes like "Men's Shoes" intact.
        """
        spans = cls._find_string_spans(s)
        if not spans:
            return s

        out = []
        last = 0
        for start, end, q in spans:
            out.append(s[last:start])
            if q == "'":
                content = s[start + 1:end - 1]
                content = content.replace("\\'", "'")     # unescape internal apostrophes
                content = content.replace('"', '\\"')     # escape internal double quotes
                out.append(f'"{content}"')
            else:
                out.append(s[start:end])
            last = end

        out.append(s[last:])
        return ''.join(out)

    @classmethod
    def _fix_boolean_comparisons(cls, s: str) -> str:
        """
        Normalize boolean comparisons to BRE-valid syntax:
          $ATTR = true  → $ATTR
          $ATTR = false → NOT($ATTR)
          GETATTRIBUTEVALUE("Flag") = 1  → GETATTRIBUTEVALUE("Flag")
          GETATTRIBUTEVALUE("Flag") = 0  → NOT(GETATTRIBUTEVALUE("Flag"))
        """
        out = []
        last = 0
        for m in cls._BOOLEAN_CMP.finditer(s):
            out.append(s[last:m.start()])
            attr = m.group('attr')
            val = m.group('val').lower()
            out.append(attr if val in ('true', '1') else f'NOT({attr})')
            last = m.end()
        out.append(s[last:])
        return ''.join(out)

    @classmethod
    def normalize(cls, expr: str) -> str:
        """
        Normalize a BRE expression string by:
          1. Replacing single quotes with double quotes for literals.
          2. Correcting boolean comparisons to valid syntax.
        """
        expr = cls._replace_single_quoted(expr)
        expr = cls._fix_boolean_comparisons(expr)
        return expr
