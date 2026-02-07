import sys
import types
import unittest
from datetime import datetime, timezone


class FakeResponse:
    def __init__(self, status, json_data=None, text_data=""):
        self.status = status
        self._json_data = json_data
        self._text_data = text_data

    async def json(self):
        return self._json_data

    async def text(self):
        return self._text_data

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


class FakeSession:
    def __init__(self, routes):
        self._routes = routes
        self.last_params = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    def get(self, url, params=None, headers=None):
        self.last_params = params
        response = self._routes.get(url)
        if response is None:
            return FakeResponse(404, text_data="not found")
        return response


class FakeAiohttpModule(types.SimpleNamespace):
    def __init__(self):
        super().__init__()
        self._routes = {}
        self.last_session = None

    class ClientTimeout:
        def __init__(self, total=None):
            self.total = total

    def ClientSession(self, timeout=None):
        self.last_session = FakeSession(self._routes)
        return self.last_session


def install_fake_aiohttp():
    fake = FakeAiohttpModule()
    sys.modules["aiohttp"] = fake
    return fake


class ADOToolsTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.fake_aiohttp = install_fake_aiohttp()
        import importlib
        if "ado_mcp" in sys.modules:
            self.ado_mcp = importlib.reload(sys.modules["ado_mcp"])
        else:
            self.ado_mcp = importlib.import_module("ado_mcp")
        self.ado_mcp.ADO_PAT = "pat"
        self.tools = self.ado_mcp.ADOTools()

    async def test_list_failed_pipelines_uses_days_back(self):
        url = f"https://dev.azure.com/{self.ado_mcp.ADO_ORG}/{self.ado_mcp.ADO_PROJECT}/_apis/pipelines/runs"
        self.fake_aiohttp._routes[url] = FakeResponse(
            200,
            json_data={"value": [{"id": 1, "name": "pipe", "finishedOn": "2026-02-01T01:02:03Z"}]},
        )
        out = await self.tools.list_failed_pipelines(days_back=3)
        self.assertIn("Found 1 failed runs", out)
        min_time = self.fake_aiohttp.last_session.last_params.get("minTime")
        parsed = datetime.fromisoformat(min_time)
        self.assertLessEqual((datetime.now(timezone.utc) - parsed).days, 4)

    async def test_list_failed_pipelines_handles_missing_fields(self):
        url = f"https://dev.azure.com/{self.ado_mcp.ADO_ORG}/{self.ado_mcp.ADO_PROJECT}/_apis/pipelines/runs"
        self.fake_aiohttp._routes[url] = FakeResponse(200, json_data={"value": [{"id": 1}]})
        out = await self.tools.list_failed_pipelines()
        self.assertIn("unknown", out)

    async def test_get_pipeline_logs_success(self):
        logs_url = f"https://dev.azure.com/{self.ado_mcp.ADO_ORG}/{self.ado_mcp.ADO_PROJECT}/_apis/pipelines/runs/123/logs"
        log_blob = "log text"
        self.fake_aiohttp._routes[logs_url] = FakeResponse(
            200, json_data={"value": [{"url": "https://example.com/log"}]}
        )
        self.fake_aiohttp._routes["https://example.com/log"] = FakeResponse(200, text_data=log_blob)
        out = await self.tools.get_pipeline_logs("123")
        self.assertIn("First log", out)
        self.assertIn("log text", out)

    async def test_error_handling_non_200(self):
        url = f"https://dev.azure.com/{self.ado_mcp.ADO_ORG}/{self.ado_mcp.ADO_PROJECT}/_apis/pipelines/runs"
        self.fake_aiohttp._routes[url] = FakeResponse(401, text_data="unauthorized")
        out = await self.tools.list_failed_pipelines()
        self.assertIn("HTTP 401", out)


if __name__ == "__main__":
    unittest.main()
