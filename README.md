Dead stupid simple proxy server for development purposes. It is not meant to be used in production, but it can be useful for testing and debugging.

## Requirements

- Python
- [uv](https://github.com/astral-sh/uv)

## Usage

1. Clone the repository.
2. `$ uv sync`
3. Add settings to the `.env` file (see `.env.example` for reference).
4. `$ make run`
5. Point your frontend to `http://localhost:3000` (or the port you specified in the `.env` file).
6. The proxy will forward requests to the target server specified in the `.env` file.
7. If there is no mock data for a request, it will be forwarded to the target server.
