from datetime import datetime
from functools import wraps
import json
from pathlib import Path
from typing import Any, AsyncIterator
from contextlib import asynccontextmanager
import uuid

from openai import AsyncOpenAI
from pydantic_ai.providers import Provider
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.models.wrapper import WrapperModel
from pydantic_ai.messages import ModelRequest, UserPromptPart
from pydantic_ai.models import ModelSettings, ModelRequestParameters
from pydantic_ai import ModelHTTPError, ModelResponse, RequestUsage, RunContext, TextPart, ToolCallPart

class SITProvider(Provider[AsyncOpenAI]):
    def __init__(self, *, base_url: str, api_key: str, no_think: bool = False):
        self._client = AsyncOpenAI(base_url=base_url, api_key=api_key)
        self._base_url = base_url
        self.no_think = no_think
        
    @property
    def name(self) -> str: return "sit"

    @property
    def base_url(self) -> str: return self._base_url

    @property
    def client(self) -> AsyncOpenAI: return self._client

class LastUserSuffix(WrapperModel):
    """Wrap a model and append a suffix to the last user message.

    Fix: previous implementation of request_stream returned an async generator
    without the @asynccontextmanager decorator, leading to: 
      'async_generator' object does not support the asynchronous context manager protocol
    when upstream executed `async with model.request_stream(...)`.
    """

    def __init__(self, wrapped, suffix: str | None = None):
        super().__init__(wrapped)
        self._suffix = suffix

    def _add_suffix(self, messages: list) -> list:
        if not self._suffix:
            return messages
        msgs = list(messages)
        # walk backwards to find last user prompt part
        for i in range(len(msgs) - 1, -1, -1):
            m = msgs[i]
            if isinstance(m, ModelRequest):
                parts = list(m.parts)
                for j in range(len(parts) - 1, -1, -1):
                    p = parts[j]
                    if isinstance(p, UserPromptPart) and isinstance(p.content, str):
                        parts[j] = UserPromptPart(content=p.content.rstrip() + (" " + self._suffix))
                        msgs[i] = ModelRequest(parts=parts, instructions=getattr(m, "instructions", None))
                        return msgs
        return msgs

    async def request(self, messages, *args, **kwargs):
        return await self.wrapped.request(self._add_suffix(messages), *args, **kwargs)

    @asynccontextmanager
    async def request_stream(self, messages, *args, **kwargs):
        # Delegate to wrapped model's context manager after modifying messages
        async with self.wrapped.request_stream(self._add_suffix(messages), *args, **kwargs) as stream:
            yield stream
from pydantic_ai.models.openai import OpenAIChatModel

class SITChatModel(OpenAIChatModel):
    def __init__(self, *args, log_dir="chat_completions", **kwargs):
        super().__init__(*args, **kwargs)
        self._log_dir = Path(log_dir)
        self._log_dir.mkdir(parents=True, exist_ok=True)

    async def _completions_create(self, messages, stream, model_settings, model_request_parameters):
        # Map messages to OpenAI payload
        mapped_messages = await self._map_messages(messages)

        payload = {"model": self.model_name, "messages": mapped_messages}
        if model_request_parameters and getattr(model_request_parameters, "tool_defs", None):
            payload["tools"] = [
                self._map_tool_definition(r)
                for r in model_request_parameters.tool_defs.values()
            ]
            payload["tool_choice"] = "required"

        guid = getattr(model_request_parameters, "guid", "no-guid")

        try:
            resp = await self.client.chat.completions.create(**payload)
        except Exception as e:
            raise ModelHTTPError(status_code=500, model_name=self.model_name, body=str(e)) from e

        return resp

    from contextlib import asynccontextmanager

    from contextlib import asynccontextmanager
    from pydantic_ai.models import ModelResponse
    from pydantic_ai.messages import TextPart, ToolCallPart
    from pydantic_ai.usage import RequestUsage
    from pydantic_ai import ModelHTTPError



    def dump_request(payload: dict, resp: Any = None):
        ts = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
        uid = uuid.uuid4().hex[:8]
        LOG_DIR = Path("llm_requests")
        LOG_DIR.mkdir(exist_ok=True)
        fname = LOG_DIR / f"req_{ts}_{uid}.json"

        dump = {"timestamp": ts, "payload": payload}

        if resp is not None:
            try:
                if hasattr(resp, "model_dump"):
                    safe_resp = resp.model_dump()
                elif hasattr(resp, "to_dict"):
                    safe_resp = resp.to_dict()
                elif hasattr(resp, "json"):  # openai-python style
                    safe_resp = json.loads(resp.json())
                else:
                    safe_resp = str(resp)
                dump["response"] = safe_resp
                usage = safe_resp.get("usage", {})
                dump["usage"] = {
                    "prompt_tokens": usage.get("prompt_tokens"),
                    "completion_tokens": usage.get("completion_tokens"),
                    "total_tokens": usage.get("total_tokens"),
                }
            except Exception as e:
                dump["response_error"] = str(e)

        fname.write_text(json.dumps(dump, indent=2, default=str))
        return fname

  
    @asynccontextmanager
    async def request_stream(self, messages, model_settings, model_request_parameters, run_context):
        mapped_messages = await self._map_messages(messages)

        payload = {"model": self.model_name, "messages": mapped_messages}
        if model_request_parameters and getattr(model_request_parameters, "tool_defs", None):
            payload["tools"] = [
                self._map_tool_definition(r)
                for r in model_request_parameters.tool_defs.values()
            ]
            payload["tool_choice"] = "required"

        guid = getattr(model_request_parameters, "guid", "no-guid")

        # --- llamada normal (sin stream=True) ---
        self.dump_request(payload)
        try:
            completion = await self.client.chat.completions.create(**payload)
        except Exception as e:
            raise ModelHTTPError(status_code=500, model_name=self.model_name, body=str(e)) from e

        # ---------- helpers robustos ----------
        def _coerce(obj, attr, default=None):
            if obj is None:
                return default
            if hasattr(obj, attr):
                return getattr(obj, attr)
            if isinstance(obj, dict):
                return obj.get(attr, default)
            return default

        def _safe_int(x, default=0):
            try:
                return int(x)
            except Exception:
                return default

        def _parse_args(arguments):
            if arguments is None:
                return {}
            if isinstance(arguments, dict):
                return arguments
            if isinstance(arguments, str):
                try:
                    import json
                    return json.loads(arguments)
                except Exception:
                    return {"_raw": arguments}
            return {"_raw": str(arguments)}

        # ---------- mapper ChatCompletion → ModelResponse ----------
        def _map_to_model_response(cc) -> ModelResponse:
            choices = _coerce(cc, "choices", []) or []
            choice0 = choices[0] if choices else None
            message = _coerce(choice0, "message", None)

            parts = []

            # Texto (también soporta lista multimodal tipeada por 'text')
            content = _coerce(message, "content", None)
            if isinstance(content, list):
                txt = "".join(str(_coerce(c, "text", "")) for c in content) or ""
                parts.append(TextPart(content=txt))
            else:
                parts.append(TextPart(content=str(content or "")))

            # Tool calls (OpenAI moderno)
            tool_calls = _coerce(message, "tool_calls", None) or []
            for tc in tool_calls:
                fn = _coerce(tc, "function", None)
                name = _coerce(fn, "name", None)
                args = _parse_args(_coerce(fn, "arguments", None))
                if name:
                    parts.append(ToolCallPart(tool_name=name, args=args))

            # Legacy function_call (solo si no hubo tool_calls)
            if not tool_calls:
                fc = _coerce(message, "function_call", None)
                if fc:
                    name = _coerce(fc, "name", None)
                    args = _parse_args(_coerce(fc, "arguments", None))
                    if name:
                        parts.append(ToolCallPart(tool_name=name, args=args))

            # Usage → RequestUsage (solo números en details)
            usage = _coerce(cc, "usage", None) or {}
            prompt_toks = _safe_int(_coerce(usage, "prompt_tokens", 0))
            completion_toks = _safe_int(_coerce(usage, "completion_tokens", 0))
            total_toks_raw = _coerce(usage, "total_tokens", None)
            total_toks = _safe_int(total_toks_raw, prompt_toks + completion_toks)

            req_usage = RequestUsage(
                input_tokens=prompt_toks,
                output_tokens=completion_toks,
                cache_write_tokens=0,
                cache_read_tokens=0,
                input_audio_tokens=0,
                cache_audio_read_tokens=0,
                # ⚠️ SOLO ints aquí; nada de dicts/None
                details={
                    "total_tokens": total_toks,
                    "prompt_tokens": prompt_toks,
                    "completion_tokens": completion_toks,
                },
            )

            model_name = _coerce(cc, "model", self.model_name) or self.model_name
            return ModelResponse(model_name=model_name, parts=parts, usage=req_usage)

        model_response = _map_to_model_response(completion)

        # ---------- fake stream compatible ----------
        class _FakeStreamedResponse:
            __slots__ = ("_resp",)
            def __init__(self, resp: ModelResponse):
                self._resp = resp
            def get(self):
                return self._resp
            def __aiter__(self):
                return self
            async def __anext__(self):
                raise StopAsyncIteration

        try:
            yield _FakeStreamedResponse(model_response)
        finally:
            print("Stream closed")