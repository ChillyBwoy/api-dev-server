from typing import Any
import re
import json
import logging
import string
import secrets
import sys
import importlib.util
from httpx import Response as HttpxResponse, Headers
from fastapi import Request as FastApiRequest, Response as FastApiResponse
from fastapi.responses import JSONResponse
from pathlib import Path
from collections.abc import Callable

logger = logging.getLogger("api-dev-server")


type MockFunc = Callable[[FastApiRequest, HttpxResponse, Path], tuple[Any, Headers]]


def normalize_path_for_mock(path: str) -> Path:
    # Replace numeric segments with [id]
    parts = list(filter(None, path.split("/")))
    normalized_parts = [
        "[id]" if re.fullmatch(r"\d+", part) else part for part in parts
    ]
    return Path(*normalized_parts)


def get_mock_file_path(request: FastApiRequest, base_dir: Path, ext: str) -> Path:
    method = request.method.lower()
    normalized = normalize_path_for_mock(request.url.path.lstrip("/"))
    return base_dir / normalized / f"{method}.{ext}"


def generate_module_name():
    alphabet = string.ascii_uppercase + string.ascii_lowercase + string.digits
    symbol = "".join([secrets.choice(alphabet) for _ in range(32)])
    return f"proxy_{symbol}"


def as_json_file(request: FastApiRequest, response: HttpxResponse, path: Path):
    with path.open("r", encoding="utf-8") as f:
        content = json.load(f)
        headers = response.headers
        del headers["content-length"]  # force update content-length

        logger.info(f"Mock {request.method}{request.url.path}")

        return content, headers


def as_py_module(_request: FastApiRequest, response: HttpxResponse, path: Path):
    module_name = generate_module_name()
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None:
        raise TypeError("Invalid module spec")
    if spec.loader is None:
        raise TypeError("Invalid module spec.loader")

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)

    headers = response.headers
    del headers["content-length"]  # force update content-length

    content = module.dispatch()
    return content, headers


def call_mock(
    func: MockFunc,
    request: FastApiRequest,
    response: HttpxResponse,
    path: Path,
):
    try:
        content, headers = func(request, response, path)
        return JSONResponse(content=content, headers=headers)
    except json.JSONDecodeError:
        return FastApiResponse("Invalid JSON in mock file", status_code=500)
