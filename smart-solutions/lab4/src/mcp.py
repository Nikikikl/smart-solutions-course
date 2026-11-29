"""One-session, read-only MCP Streamable HTTP endpoint for the local demo."""

import base64
from collections import deque
from hmac import compare_digest
import json
import secrets
from threading import Lock

from flask import jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge

from .record import strict_json, utc_text

VERSION = "2025-11-25"
CLOSED = "MCP ligipääs on suletud. Palu jaama kohalikul operaatoril avada uus link."
REFUSED = "Seda teed ei saa MCP kaudu lugeda. Kasuta juhises lubatud vaateid."
ROUTES = ("/health", "/api/cameras", "/lab4/status")


def tool(name, description, field=None, options=()):
    schema = {"type": "object", "properties": {}, "additionalProperties": False}
    if field:
        schema["properties"][field] = {"type": "string", "enum": list(options)}
        schema["required"] = [field]
    return {"name": name, "description": description, "inputSchema": schema,
            "annotations": {"readOnlyHint": True}}


TOOLS = [
    tool("guide", "Loe kasutusjuhist ja lubatud teid."),
    tool("status", "Loe jaama ja tänaste tsüklite olekut."),
    tool("look", "Vaata sünteetilist kaamerakaadrit.", "camera", ("table", "tool")),
    tool("api", "Loe üht lubatud vaadet.", "path", ROUTES),
]


def rpc_error(identifier, code, message, http=200):
    return jsonify(jsonrpc="2.0", id=identifier, error=dict(code=code, message=message)), http


def rpc_result(identifier, data):
    return jsonify(jsonrpc="2.0", id=identifier, result=data)


def content(value):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return dict(type="text", text=text)


class Mcp:
    def __init__(self, runner, receiver, cameras, camera_clock, clock):
        self.runner, self.receiver, self.cameras = runner, receiver, cameras
        self.camera_clock, self.clock = camera_clock, clock
        self.lock = Lock()
        self.token = self.sid = None
        self.started = self.last = 0
        self.initialized = False
        self.requests = deque()
        self.audit = deque(maxlen=1000)

    def open(self):
        with self.lock:
            self.token = secrets.token_urlsafe(32)
            self.sid = None
            self.initialized = False
            self.started = self.last = self.clock()
            self.requests.clear()
            return "/lab4/mcp/" + self.token

    def close(self):
        with self.lock:
            self.token = self.sid = None
        return None

    def log(self, name, args, reason=None):
        safe_name = name if name in {tool["name"] for tool in TOOLS} else "unknown"
        safe_args = {k: v for k, v in args.items()
                     if (k == "path" and v in ROUTES) or (k == "camera" and v in ("table", "tool"))}
        self.audit.append(dict(at=utc_text(), tool=safe_name, arguments=safe_args,
                               result="denied" if reason else "ok", reason=reason))

    def status(self, remaining=0):
        with self.runner.gateway.lock:
            snap = self.runner.snapshot()
        snap["simulation"].pop("trace")
        counts = self.receiver.summary() if self.receiver is not None else {
            "today": 0, "blocked": 0, "aborted": 0, "latest": None,
        }
        return dict(**snap, **counts, expires_in_s=max(0, int(remaining)))

    def _call(self, name, args, remaining):
        if name == "guide" and not args:
            return [content({"guide": "Küsi olekut või sünteetilist kaadrit. Kõik tööriistad on lugemiseks.",
                             "routes": ROUTES})]
        if name == "status" and not args:
            return [content(self.status(remaining))]
        if name == "api" and set(args) == {"path"} and args["path"] in ROUTES:
            if args["path"] == "/health":
                return [content(dict(mode="simulation", physical_execution_allowed=False))]
            if args["path"] == "/lab4/status":
                return [content(self.status(remaining))]
            return [content({name: {"available": self._frame(name) is not None, "synthetic": True}
                             for name in self.cameras})]
        if name == "look" and set(args) == {"camera"} and args["camera"] in ("table", "tool"):
            frame = self._frame(args["camera"])
            if frame is None:
                raise ValueError("Värsket sünteetilist kaadrit ei ole.")
            return [content("Sünteetiline testkaader. See ei näita päris klaasi."),
                    dict(type="image", data=base64.b64encode(frame.jpeg).decode(), mimeType="image/jpeg")]
        raise ValueError(REFUSED)

    def _frame(self, name):
        camera = self.cameras[name]
        frame = camera.get_frame(timeout=0) if camera.status()["available"] else None
        return frame if frame and 0 <= self.camera_clock() - frame.captured_monotonic <= 1 else None

    def serve(self, token):
        # The existing Station checks peer/Host independently in before_request.
        if request.headers.get("Origin") not in (None, request.host_url.rstrip("/")):
            return rpc_error(None, -32003, "Päringu päritolu pole lubatud.", 403)
        if request.query_string:
            return rpc_error(None, -32600, "Aadress ei tohi sisaldada päringuparameetreid.", 400)
        if request.method == "POST":
            try:
                msg = strict_json(request.get_data())
            except (ValueError, RequestEntityTooLarge):
                return rpc_error(None, -32700, "Vigane või liiga suur JSON.", 400)
            if (type(msg) is not dict or msg.get("jsonrpc") != "2.0" or type(msg.get("method")) is not str
                    or ("id" in msg and type(msg["id"]) not in (str, int))):
                return rpc_error(None, -32600, "Vigane JSON-RPC päring.", 400)
        else:
            msg = {}

        with self.lock:
            now = self.clock()
            remaining = min(self.started + 900, self.last + 300) - now
            request_id = msg.get("id")
            if self.token is None or not compare_digest(self.token.encode(), token.encode()) or remaining <= 0:
                self.log("unknown", {}, "closed")
                return rpc_error(request_id, -32001, CLOSED, 404 if self.sid and request.headers.get("Mcp-Session-Id") else 403)
            while self.requests and self.requests[0] <= now - 1:
                self.requests.popleft()
            if len(self.requests) >= 12:
                return rpc_error(request_id, -32029, "Liiga palju päringuid. Proovi hiljem.", 429)
            self.requests.append(now)
            self.last = now
            method, params = msg.get("method"), msg.get("params", {})
            if request.method == "GET":
                return rpc_error(None, -32601, "Jaam pakub JSON-vastuseid POST-meetodil.", 405)
            if request.method == "POST" and (not request.accept_mimetypes["application/json"]
                                             or not request.accept_mimetypes["text/event-stream"]):
                return rpc_error(request_id, -32600, "Accept peab lubama JSON-i ja SSE-d.", 406)
            if method == "initialize" and request_id is not None:
                if (type(params) is not dict or type(params.get("protocolVersion")) is not str
                        or type(params.get("capabilities")) is not dict
                        or type(params.get("clientInfo")) is not dict or self.sid is not None):
                    return rpc_error(request_id, -32602, "Algatamise väljad ei kehti.")
                self.sid = secrets.token_urlsafe(24)
                response = rpc_result(request_id, dict(protocolVersion=VERSION, capabilities={"tools": {}},
                                                       serverInfo=dict(name="lab4-simulation", version="1")))
                response.headers["Mcp-Session-Id"] = self.sid
                return response
            if self.sid is None or request.headers.get("Mcp-Session-Id") != self.sid:
                return rpc_error(request_id, -32002, "Algata MCP seanss uuesti.", 404)
            if request.headers.get("MCP-Protocol-Version") != VERSION:
                return rpc_error(request_id, -32600, "Kasuta kokkulepitud protokolliversiooni.", 400)
            if request.method == "DELETE":
                self.sid = None
                self.initialized = False
                return "", 204
            if method == "notifications/initialized" and "id" not in msg:
                self.initialized = True
                return "", 202
            if "id" not in msg:
                return "", 202
            if not self.initialized:
                return rpc_error(request_id, -32002, "Lõpeta MCP seansi algatamine.")
            if method == "ping":
                return rpc_result(request_id, {})
            if method == "tools/list":
                return rpc_result(request_id, {"tools": TOOLS})
            if method != "tools/call" or type(params) is not dict:
                return rpc_error(request_id, -32601, "MCP meetod pole lubatud.")
            name, args = params.get("name"), params.get("arguments", {})
            if type(name) is not str or name not in {tool["name"] for tool in TOOLS}:
                self.log("unknown", {}, "unknown_tool")
                return rpc_error(request_id, -32602, "Tundmatu tööriist.")
            if type(args) is not dict:
                self.log(name, {}, "invalid_arguments")
                return rpc_error(request_id, -32602, "Argumendid peavad olema objekt.")
            expires = min(self.started + 900 - now, 300)
            # Do not hold the access lock and gateway lock together. Rotation
            # after an admitted read takes effect for all subsequent calls.
        try:
            result = self._call(name, args, expires)
        except ValueError as error:
            with self.lock:
                self.log(name, args, "refused")
            return rpc_result(request_id, dict(content=[content(str(error))], isError=True))
        with self.lock:
            if (self.token != token or self.clock() >= min(self.started + 900, self.last + 300)):
                self.log(name, args, "closed")
                return rpc_error(request_id, -32001, CLOSED, 404)
            self.log(name, args)
        return rpc_result(request_id, dict(content=result, isError=False))
