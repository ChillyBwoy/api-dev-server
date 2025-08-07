import logging
import os
from pathlib import Path

from httpx import AsyncClient

from fastapi import (
    FastAPI,
    Request as FastApiRequest,
    Response as FastApiResponse,
    HTTPException,
    status,
)
from fastapi.middleware.cors import CORSMiddleware

from dotenv import load_dotenv

from lib.mock import as_json_file, as_py_module, get_mock_file_path, call_mock

load_dotenv()

PROXY_TARGET = os.getenv("PROXY_TARGET")
PROXY_PORT = int(os.getenv("PROXY_PORT", "8000"))

DATA_DIR = Path(__file__).parent / "data"

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api-dev-server")


@app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy(full_path: str, request: FastApiRequest):
    if not full_path.startswith("api/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Not an API route"
        )

    # Forward to actual API
    client = AsyncClient()
    try:
        upstream_url = f"{PROXY_TARGET}/{full_path}"
        body = await request.body()
        headers = dict(request.headers)
        cookies = request.cookies

        proxy_response = await client.request(
            params=request.query_params,
            method=request.method,
            url=upstream_url,
            content=body,
            headers=headers,
            cookies=cookies,
        )

        mock_py_path = get_mock_file_path(request, DATA_DIR, "py")
        mock_json_path = get_mock_file_path(request, DATA_DIR, "json")

        if mock_py_path.is_file():
            return call_mock(as_py_module, request, proxy_response, mock_py_path)
        elif mock_json_path.is_file():
            return call_mock(as_json_file, request, proxy_response, mock_json_path)
        else:
            return FastApiResponse(
                content=proxy_response.content,
                status_code=proxy_response.status_code,
                headers=dict(proxy_response.headers),
            )
    finally:
        await client.aclose()
