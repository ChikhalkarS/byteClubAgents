from __future__ import annotations

import json
from typing import Type, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class StructuredOutputError(ValueError):
    """Raised when model output cannot be parsed into required JSON schema."""


def _extract_json_block(text: str) -> str:
    text = text.strip()
    if text.startswith("{") or text.startswith("["):
        return text

    start_obj = text.find("{")
    end_obj = text.rfind("}")
    if start_obj != -1 and end_obj != -1 and end_obj > start_obj:
        return text[start_obj : end_obj + 1]

    start_arr = text.find("[")
    end_arr = text.rfind("]")
    if start_arr != -1 and end_arr != -1 and end_arr > start_arr:
        return text[start_arr : end_arr + 1]

    raise StructuredOutputError("No JSON object or array found in model output.")


def parse_structured_output(model_cls: Type[T], raw_text: str) -> T:
    try:
        return model_cls.model_validate_json(raw_text)
    except ValidationError:
        pass

    json_block = _extract_json_block(raw_text)
    try:
        data = json.loads(json_block)
    except json.JSONDecodeError as exc:
        raise StructuredOutputError(f"Invalid JSON from model: {exc}") from exc

    try:
        return model_cls.model_validate(data)
    except ValidationError as exc:
        raise StructuredOutputError(
            f"JSON shape mismatch for {model_cls.__name__}: {exc}"
        ) from exc
