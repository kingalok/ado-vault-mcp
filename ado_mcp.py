# ado_mcp.py - Single file Azure DevOps MCP server
import os
import base64
import aiohttp
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from fastapi import FastAPI
from mcp.server.fastmcp import FastMCP

load_dotenv()

# Azure DevOps config from .env
ADO_ORG = os.getenv("ADO_ORG", "yourorg")
ADO_PAT = os.getenv("ADO_PAT", "")
ADO_PROJECT = os.getenv("ADO_PROJECT", "yourproject")

class ADOTools:
    """Azure DevOps MCP Tools"""
    
    async def list_failed_pipelines(self, days_back: int = 7) -> str:
        """List failed pipeline runs from last N days"""
        url = f"https://dev.azure.com/{ADO_ORG}/{ADO_PROJECT}/_apis/pipelines/runs"
        min_time = (datetime.now(timezone.utc) - timedelta(days=days_back)).isoformat(timespec="seconds")
        params = {
            "api-version": "7.1",
            "$top": "50",
            "resultFilter": "failed",
            "minTime": min_time
        }

        if not ADO_PAT:
            return "ADO_PAT is not set. Please configure your Azure DevOps PAT in .env."

        basic_token = base64.b64encode(f":{ADO_PAT}".encode("utf-8")).decode("utf-8")
        headers = {"Authorization": f"Basic {basic_token}"}
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, params=params, headers=headers) as resp:
                if resp.status != 200:
                    body = await resp.text()
                    return f"Failed to list runs (HTTP {resp.status}): {body[:2000]}"
                data = await resp.json()
                runs = data.get("value", [])
                return f"Found {len(runs)} failed runs:\n" + "\n".join([
                    f"- {r.get('name', 'unknown')} (ID: {r.get('id', 'unknown')}, {str(r.get('finishedOn', 'unknown'))[:19]})"
                    for r in runs
                ])
    
    async def get_pipeline_logs(self, run_id: str) -> str:
        """Fetch logs for specific pipeline run"""
        url = f"https://dev.azure.com/{ADO_ORG}/{ADO_PROJECT}/_apis/pipelines/runs/{run_id}/logs"

        if not ADO_PAT:
            return "ADO_PAT is not set. Please configure your Azure DevOps PAT in .env."

        basic_token = base64.b64encode(f":{ADO_PAT}".encode("utf-8")).decode("utf-8")
        headers = {"Authorization": f"Basic {basic_token}"}
        
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, headers=headers, params={"api-version": "7.1"}) as resp:
                if resp.status != 200:
                    body = await resp.text()
                    return f"Failed to fetch logs (HTTP {resp.status}): {body[:2000]}"
                data = await resp.json()
                logs = data.get("value", [])
                if logs:
                    log_url = logs[0].get("url")  # First log
                    if not log_url:
                        return f"First log missing url for run {run_id}"
                    async with session.get(log_url, headers=headers) as log_resp:
                        if log_resp.status != 200:
                            body = await log_resp.text()
                            return f"Failed to download log (HTTP {log_resp.status}): {body[:2000]}"
                        log_content = await log_resp.text()
                        return f"First log ({len(log_content)} chars):\n{log_content[:2000]}..."
                return f"No logs found for run {run_id}"

# Initialize MCP server
mcp = FastMCP("Azure DevOps MCP Server")

# Register tools
ado_tools = ADOTools()
mcp.add_tool(ado_tools.list_failed_pipelines)
mcp.add_tool(ado_tools.get_pipeline_logs)

# LangGraph agent (optional - can just use tools directly)
def create_ado_agent():
    raise NotImplementedError("Provide an LLM and import create_react_agent to enable this helper.")

# FastAPI app for MCP endpoint
app = FastAPI()
app.mount("/mcp", mcp.streamable_http_app())


@app.get("/")
async def root():
    return {"status": "ok", "mcp_endpoint": "/mcp"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
