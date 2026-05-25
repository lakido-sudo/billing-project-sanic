from typing import Any, TypeVar

from pydantic import BaseModel
from sanic import Request

from app.exceptions import APIError

T = TypeVar("T", bound=BaseModel)


def parse_body(request: Request, model: type[T]) -> T:
    if request.json is None:
        raise APIError("Request body is required", 400)
    if not isinstance(request.json, dict):
        raise APIError("Request body must be a JSON object", 400)
    return model(**request.json)


def dumps(model: BaseModel) -> dict[str, Any]:
    return model.model_dump(mode="json")
