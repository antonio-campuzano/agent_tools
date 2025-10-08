import re
from typing import Optional

class BackendContextMergeService:
    @staticmethod
    def _extract_all_blocks(text: str, tag: str) -> list[str]:
        return [m.group(1) for m in re.finditer(rf"<{tag}>(.*?)</{tag}>", text, flags=re.DOTALL)]

    @staticmethod
    def _extract_lines(block: str) -> list[str]:
        return [line.strip() for line in block.splitlines() if line.strip().startswith("- ")]

    @staticmethod
    def _parse_names(lines: list[str]) -> set[str]:
        names = set()
        for line in lines:
            m = re.match(r"-\s*([A-Z0-9_]+)\s*:", line, flags=re.IGNORECASE)
            if m:
                names.add(m.group(1).upper())
        return names

    @classmethod
    def _merge_block(cls, existing_text: str, new_text: str, tag: str) -> Optional[str]:
        existing_blocks = cls._extract_all_blocks(existing_text, tag)
        new_blocks = cls._extract_all_blocks(new_text, tag)
        if not new_blocks:
            return None

        existing_lines: list[str] = []
        for b in existing_blocks:
            existing_lines.extend(cls._extract_lines(b))

        new_lines: list[str] = []
        for b in new_blocks:
            new_lines.extend(cls._extract_lines(b))

        existing_names = cls._parse_names(existing_lines)

        delta_lines = []
        for line in new_lines:
            m = re.match(r"-\s*([A-Z0-9_]+)\s*:", line, flags=re.IGNORECASE)
            if not m:
                continue
            name = m.group(1).upper()
            if name not in existing_names:
                existing_names.add(name)
                delta_lines.append(line)

        merged_lines = existing_lines + delta_lines
        merged_tag = f"<{tag}>\n" + "\n".join(merged_lines) + f"\n</{tag}>"

        # Remove all existing tags of this type (including empty ones)
        result = re.sub(rf"<{tag}>.*?</{tag}>", "", existing_text, flags=re.DOTALL)

        # Insert merged tag before </BACKEND_CONTEXT>
        if "<BACKEND_CONTEXT>" in result:
            return re.sub(r"</BACKEND_CONTEXT>", f"{merged_tag}\n</BACKEND_CONTEXT>", result, count=1)
        else:
            # If BACKEND_CONTEXT doesn't exist
            return result.rstrip() + f"\n<BACKEND_CONTEXT>\n{merged_tag}\n</BACKEND_CONTEXT>"

    @classmethod
    def merge_backend_context(cls, prompt: str, new_context: str) -> str:
        updated = prompt
        if "<FUNCTIONS_SUMMARY>" in new_context:
            updated = cls._merge_block(updated, new_context, "FUNCTIONS_SUMMARY") or updated
        if "<ATTRIBUTES_SUMMARY>" in new_context:
            updated = cls._merge_block(updated, new_context, "ATTRIBUTES_SUMMARY") or updated
        return updated
