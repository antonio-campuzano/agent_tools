import re
from typing import List, Tuple

class BreExpressionNormalizer:
    # Accept quoted or unquoted true/false/1/0 and only when followed by a
    # comma, right paren, AND/OR, or end-of-string. This avoids
    # leaving a trailing quote and preserves outside whitespace.
    _BOOLEAN_CMP = re.compile(
        r'(?P<attr>(?:\$\w+|GETATTRIBUTEVALUE\(\s*"[^"]+"\s*\)))\s*=\s*'
        r'(?:(?:"\s*(?P<val1>true|false|1|0)\s*")|(?P<val2>true|false|1|0))'
        r'(?=\s*(?:[,)]|\b(?:AND|OR)\b|$))',
        re.IGNORECASE,
    )

    @staticmethod
    def _find_string_spans(s: str) -> List[Tuple[int, int, str]]:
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
                    if cj == "\\" and not esc:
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

    @staticmethod
    def _inside_spans(idx: int, spans: List[Tuple[int, int, str]]) -> bool:
        for a, b, _ in spans:
            if a <= idx < b:
                return True
        return False

    @classmethod
    def _replace_single_quoted(cls, s: str) -> str:
        spans = cls._find_string_spans(s)
        if not spans:
            return s

        out = []
        last = 0
        for start, end, q in spans:
            out.append(s[last:start])
            if q == "'":
                content = s[start + 1:end - 1]
                content = content.replace("\\'", "'")
                content = content.replace('"', '\\"')
                out.append(f'"{content}"')
            else:
                out.append(s[start:end])
            last = end

        out.append(s[last:])
        return ''.join(out)

    @classmethod
    def _fix_boolean_comparisons(cls, s: str) -> str:
        out = []
        last = 0
        for m in cls._BOOLEAN_CMP.finditer(s):
            out.append(s[last:m.start()])
            val = (m.group('val1') or m.group('val2')).lower()
            attr = m.group('attr')
            out.append(attr if val in ('true', '1') else f'NOT({attr})')
            last = m.end()  # we don't consume whitespace here; it's preserved in the tail
        out.append(s[last:])
        # Ensure `)AND` / `)OR` retains a space
        s2 = ''.join(out)
        s2 = re.sub(r'\)(?=(AND|OR)\b)', r') ', s2)
        return s2

    @staticmethod
    def _split_top_level_args(text: str) -> List[str]:
        args = []
        buf = []
        depth = 0
        quote = None
        esc = False
        i = 0
        while i < len(text):
            c = text[i]
            if quote:
                buf.append(c)
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == quote:
                    quote = None
            else:
                if c in ("'", '"'):
                    quote = c
                    buf.append(c)
                elif c == '(':
                    depth += 1
                    buf.append(c)
                elif c == ')':
                    depth = max(0, depth - 1)
                    buf.append(c)
                elif c == ',' and depth == 0:
                    args.append(''.join(buf).strip())
                    buf = []
                else:
                    buf.append(c)
            i += 1
        if buf:
            args.append(''.join(buf).strip())
        return [a for a in args if a != ""]

    @classmethod
    def _fix_and_or_functions(cls, s: str) -> str:
        pat = re.compile(r'\b(AND|OR)\s*\(', re.IGNORECASE)

        while True:
            spans = cls._find_string_spans(s)
            m = pat.search(s)
            found = False
            while m:
                # Skip if inside a quoted string
                if cls._inside_spans(m.start(), spans):
                    m = pat.search(s, m.end())
                    continue

                # Only treat as function if we're NOT in the infix pattern `) AND (`
                j = m.start() - 1
                while j >= 0 and s[j].isspace():
                    j -= 1
                prev = s[j] if j >= 0 else None
                if prev == ')':  # infix ... ) AND ( ...
                    m = pat.search(s, m.end())
                    continue

                # Balanced-extract the (...) after AND/OR
                op = m.group(1).upper()
                start = m.end()
                depth = 1
                i = start
                quote = None
                esc = False
                while i < len(s) and depth > 0:
                    ch = s[i]
                    if quote:
                        if esc:
                            esc = False
                        elif ch == "\\":
                            esc = True
                        elif ch == quote:
                            quote = None
                    else:
                        if ch in ("'", '"'):
                            quote = ch
                        elif ch == '(':
                            depth += 1
                        elif ch == ')':
                            depth -= 1
                    i += 1

                inner = s[start:i - 1]
                args = cls._split_top_level_args(inner)
                if len(args) <= 1:
                    m = pat.search(s, m.end())
                    continue

                replacement = "(" + f" {op} ".join(args) + ")"
                s = s[:m.start()] + replacement + s[i:]
                found = True
                break

            if not found:
                break

        return s

    @classmethod
    def normalize(cls, expr: str) -> str:
        expr = cls._replace_single_quoted(expr)
        expr = cls._fix_boolean_comparisons(expr)
        expr = cls._fix_and_or_functions(expr)
        return expr
