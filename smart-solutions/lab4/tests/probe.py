"""Minimal MCP protocol client used by the local acceptance scenario."""

import json

from lab4.src.mcp import VERSION


def probe_mcp(app, *, forbidden=True):
    browser, agent = app.test_client(), app.test_client()
    credentials = ("operator", app.extensions["lab4_probe_credentials"]["operator"])
    cameras = app.extensions["camera_registry"].sources
    assert all(camera.get_frame(timeout=2) for camera in cameras.values())
    control = browser.get("/api/control", auth=credentials).json
    access = browser.post("/lab4/workflow/mcp-open", auth=credentials,
                          headers={"X-Lab3-Request": "1"},
                          json={"ticket": control["ticket"], "job": None, "value": None})
    assert access.status_code == 200
    path = access.json["path"]
    headers = {"Accept": "application/json, text/event-stream"}
    calls = 0

    def rpc(method, params=None, notification=False):
        nonlocal calls
        calls += 1
        request = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            request["params"] = params
        if not notification:
            request["id"] = calls
        return agent.post(path, json=request, headers=headers)

    init = rpc("initialize", {"protocolVersion": VERSION, "capabilities": {},
                             "clientInfo": {"name": "lab4-local-probe", "version": "1"}})
    assert init.json["result"]["protocolVersion"] == VERSION
    headers.update({"MCP-Protocol-Version": VERSION, "Mcp-Session-Id": init.headers["Mcp-Session-Id"]})
    assert rpc("notifications/initialized", notification=True).status_code == 202
    assert set(t["name"] for t in rpc("tools/list").json["result"]["tools"]) == {"guide", "status", "look", "api"}

    def run(name, arguments=None):
        return rpc("tools/call", {"name": name, "arguments": arguments or {}}).json["result"]

    assert "routes" in json.loads(run("guide")["content"][0]["text"])
    status = json.loads(run("status")["content"][0]["text"])
    assert status["physical_execution_allowed"] is False and status["mode"] == "simulation"
    picture = run("look", {"camera": "table"})["content"]
    assert "Sünteetiline" in picture[0]["text"] and picture[1]["mimeType"] == "image/jpeg"
    assert run("look", {"camera": "tool"})["content"][1]["mimeType"] == "image/jpeg"
    assert not run("api", {"path": "/health"})["isError"]
    if forbidden:
        assert run("api", {"path": "/api/control"})["isError"]
        assert run("api", {"path": "https://example.invalid/"})["isError"]
        error = rpc("tools/call", {"name": "play", "arguments": {}}).json["error"]
        assert isinstance(error["message"], str)
    control = browser.get("/api/control", auth=credentials).json
    assert browser.post("/lab4/workflow/mcp-close", auth=credentials,
                        headers={"X-Lab3-Request": "1"},
                        json={"ticket": control["ticket"], "job": None, "value": None}).status_code == 200
    denied = rpc("tools/list")
    assert denied.status_code in (403, 404) and "suletud" in denied.json["error"]["message"]
    return dict(client="test_mcp_protocol", tool_calls=8 if forbidden else 5, rpc_messages=calls,
                today=status["today"], blocked=status["blocked"], aborted=status["aborted"],
                latest_received=status["latest"]["received_at"] if status["latest"] else None,
                synthetic_glass_present=bool(status["simulation"]["holders"][status["simulation"]["source"]]))
