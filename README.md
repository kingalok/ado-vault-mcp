# Azure DevOps MCP Server (ado-vault-mcp)

Minimal, single-file MCP server that exposes Azure DevOps pipeline tools over HTTP using FastAPI. The server currently provides:

- List failed pipeline runs from the last N days.
- Fetch logs for a specific pipeline run.

## Features

- MCP-compatible tool endpoints via `/mcp`
- Simple FastAPI health endpoint
- Async Azure DevOps API calls with timeouts and error handling

## Screenshot

![Azure DevOps MCP Screenshot](docs/screenshot.svg)

## Requirements

- Python 3.10+
- Azure DevOps Personal Access Token (PAT) with permissions to read pipeline runs and logs

## Setup

1. Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install fastapi uvicorn aiohttp python-dotenv mcp langgraph
```

2. Configure environment variables:

```bash
cp .env.example .env
```

Edit `.env`:

```ini
ADO_ORG=yourorg
ADO_PAT=your-personal-access-token
ADO_PROJECT=your-default-project
```

## Running the server

```bash
source .venv/bin/activate
python /Users/Alok_Sharma/Documents/myrepo/ado-vault-mcp/ado_mcp.py
```

The server runs at `http://127.0.0.1:8000` with:

- MCP endpoint: `/mcp`
- Health endpoint: `/`

## MCP tools

The following tools are registered:

- `list_failed_pipelines(days_back: int = 7) -> str`
- `get_pipeline_logs(run_id: str) -> str`

## Testing

This repo includes minimal offline unit tests using Python’s built-in `unittest`.

```bash
source .venv/bin/activate
python -m unittest discover -s /Users/Alok_Sharma/Documents/myrepo/ado-vault-mcp/tests
```

## Notes

- The `create_ado_agent` helper is intentionally not implemented. Wire in your own LLM and `create_react_agent` if you want to enable it.
- For larger organizations, you may want to add pagination support for runs and logs.
