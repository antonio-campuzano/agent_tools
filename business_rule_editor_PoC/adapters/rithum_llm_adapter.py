from datetime import datetime
import logging
import os
import uuid
import requests
import json
import re
from json.decoder import JSONDecodeError
from typing import Type
from pydantic import BaseModel, ValidationError

from business_rule_editor_PoC.adapters.llm_adapter import ILlmAdapter

logger = logging.getLogger(__name__)

class RithumLlmApiAdapter(ILlmAdapter):
    def __init__(self, api_token: str,
                 base_url_completions: str = "https://genai-api.sit.rithum.com/openai/v1/chat/completions"):
        self.base_url_completions = base_url_completions
        self.headers = {
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        }

    def normalize_messages(self, messages) -> list[dict]:
        norm_messages = []
        for m in messages:
            # Collect all parts text into one string
            content = " ".join(str(p.text) for p in m.parts if hasattr(p, "text"))

            n_message = {
                "role": str(m.role).lower(),
                "content": content.strip()
            }
            norm_messages.append(n_message)
        return norm_messages
    
    def dump_request_body(self,body,folder):
        """
        Writes the full request body to a uniquely named JSON file.
        Handles large dumps without overwriting.
        """
        if not isinstance(folder, (str, bytes, os.PathLike)):
            raise TypeError("folder must be a string path, not a dict or other type")

        os.makedirs(folder, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        uid = str(uuid.uuid4())[:8]
        filename = f"request_{timestamp}_{uid}.json"
        path = os.path.join(folder, filename)

        with open(path, "w", encoding="utf-8") as f:
            json.dump(body, f, indent=2, ensure_ascii=False)

        print(f"[DEBUG] Request body written to {path}")
        return path

    def _serialize_response(self, resp: requests.Response, parse_json: bool = False) -> dict:
        """Return a JSON-serializable dictionary for a requests.Response.

        By default (parse_json=False) this does NOT attempt to parse JSON, so we
        can inspect raw text when debugging malformed JSON issues.
        """
        if not isinstance(resp, requests.Response):
            raise TypeError("_serialize_response expects a requests.Response instance")

        redacted_headers = {}
        for k, v in resp.headers.items():
            if k.lower() in {"authorization", "proxy-authorization"}:
                redacted_headers[k] = "<redacted>"
            else:
                redacted_headers[k] = v

        payload = {
            "status_code": resp.status_code,
            "ok": resp.ok,
            "reason": resp.reason,
            "url": resp.url,
            "headers": redacted_headers,
            "elapsed_seconds": resp.elapsed.total_seconds() if resp.elapsed else None,
            "text": resp.text,
            "attempted_json_parse": parse_json,
        }

        if parse_json:
            try:
                payload["json"] = resp.json()
            except Exception as e:
                payload["json_parse_error"] = repr(e)
        return payload

    def dump_plain_text(self, text: str, folder: str, prefix: str = "response_raw", extension: str = ".txt") -> str:
        """Dump raw (unescaped) text to a plain file for easier manual inspection."""
        os.makedirs(folder, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        uid = str(uuid.uuid4())[:8]
        filename = f"{prefix}_{timestamp}_{uid}{extension}"
        path = os.path.join(folder, filename)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        print(f"[DEBUG] Plain text response written to {path}")
        return path
        
    def complete(self, messages: list, response_model: Type[BaseModel]) -> BaseModel:
        norm_messages = self.normalize_messages(messages)

        # Append /no_think to the last user message
        if norm_messages and norm_messages[-1]["role"] == "user":
            last_content = norm_messages[-1]["content"] or ""
            norm_messages[-1]["content"] = last_content.rstrip() + " /no_think"

        body = {
            "model": "qwen3-8b",
            "messages": norm_messages,
            "max_tokens": 600,
            "temperature": 0.7,
            "top_p": 0.9
        }

        self.dump_request_body(body,"C:\\Users\\antonio.campuzano\\OneDrive - Rithum\\Desktop\\LLM\\business_rule_editor_PoC\\adapters\\request_dumps")

        resp = requests.post(self.base_url_completions, headers=self.headers, json=body)
        if resp.status_code != 200:
            logger.error("Request failed. Status: %s, Response: %s", resp.status_code, resp.text)
            raise Exception(f"Error {resp.status_code}: {resp.text}")

        # Serialize the Response object before dumping so it's JSON serializable
        response_dump_folder = "C:\\Users\\antonio.campuzano\\OneDrive - Rithum\\Desktop\\LLM\\business_rule_editor_PoC\\adapters\\response_dumps"
        # Dump WITHOUT parsing JSON to help hunt malformed JSON errors
        self.dump_request_body(
            self._serialize_response(resp, parse_json=False),
            response_dump_folder
        )

        # Attempt JSON parse in a protected block so we can capture the raw body if it fails
        try:
            data = resp.json()
        except JSONDecodeError as e:
            # Dump raw text separately for inspection
            raw_path = self.dump_plain_text(resp.text, response_dump_folder, prefix="response_raw_body")
            logger.error("Failed to parse JSON response: %s (raw dumped to %s)", e, raw_path)
            raise

        # Proceed only if JSON parsed
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")

        # Extract <think> blocks
        think_blocks = re.findall(r"<think>(.*?)</think>", content, flags=re.DOTALL)
        if think_blocks:
            print("Think blocks found:")
            for block in think_blocks:
                print(block.strip())

        # Remove <think> blocks from the final content
        cleaned = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()

        # Try to parse as JSON with pydantic
        try:
            return response_model.model_validate_json(cleaned)
        except ValidationError:
            data = json.loads(cleaned)
            return response_model.model_validate(data)
