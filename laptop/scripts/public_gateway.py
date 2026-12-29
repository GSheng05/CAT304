"""A front door for a temporary public address, in front of the normal local server.

    public_gateway.py check                       refuse if an easy password still works
    public_gateway.py serve https://NAME [recordings]

The server keeps accepting only its own local address. This program accepts only the one
public address, passes requests on, and blocks recordings unless they are turned on.
It listens on this computer only. The tunnel program is what connects it to the internet.
"""
import asyncio, os, re, sys, time
from collections import defaultdict, deque
from urllib.parse import urlsplit

import httpx
import websockets
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response, StreamingResponse
from starlette.routing import Route, WebSocketRoute
from starlette.websockets import WebSocketDisconnect

BODY = 64 * 1024  # the largest form is far smaller
PASS_ON = ("accept", "accept-language", "content-type", "cookie", "range", "sec-fetch-site", "if-none-match", "if-modified-since")
KEEP_OUT = ("connection", "keep-alive", "transfer-encoding", "server", "date")
# (method, path): tries and seconds for one visitor. A venue's Wi-Fi can look like one visitor.
LIMITS = {("POST", "/api/login"): (20, 60), ("POST", "/api/schools"): (5, 300), ("POST", "/api/invites/accept"): (10, 300)}
ANYTHING = (1200, 60)
SOCKETS = 60


def make_app(public, local, recordings=False):
    public_site, local_site = urlsplit(public), urlsplit(local)
    if public_site.scheme != "https" or not public_site.hostname or public_site.path or public_site.query:
        raise ValueError("Give an https address without a path")
    if local_site.scheme != "http" or local_site.hostname != "127.0.0.1":
        raise ValueError("The server must be on this computer")
    hits, open_sockets = defaultdict(deque), set()
    # A plain transport, not a client: a client keeps cookies, and would mix up visitors' sign-ins.
    server = httpx.AsyncHTTPTransport()
    wait = {"timeout": dict(connect=5, read=30, write=30, pool=30)}

    tailscale = public_site.hostname.endswith(".ts.net")

    def visitor(headers):
        # Only the header that this tunnel writes itself. A visitor could make up the other one.
        if tailscale:
            return headers.get("x-forwarded-for", "unknown").split(",")[-1].strip()
        return headers.get("cf-connecting-ip", "unknown")

    def too_many(who, what, limit):
        now, (most, seconds) = time.monotonic(), limit
        if len(hits) > 5000:  # forget visitors who left
            for key in [k for k, v in hits.items() if not v or v[-1] < now - 300]:
                del hits[key]
        times = hits[who, what]
        while times and times[0] <= now - seconds:
            times.popleft()
        if len(times) >= most:
            return True
        times.append(now)
        return False

    def refuse(status, text):
        return JSONResponse({"detail": text}, status, headers={"Cache-Control": "no-store"})

    async def forward(request: Request):
        headers, path = request.headers, request.url.path
        if headers.get("host") != public_site.netloc:
            return refuse(403, "Wrong address")
        if headers.get("origin", public) != public:
            return refuse(403, "Wrong origin")
        who = visitor(headers)
        limit = LIMITS.get((request.method, path.rstrip("/")))
        if too_many(who, "", ANYTHING) or (limit and too_many(who, path.rstrip("/"), limit)):
            return refuse(429, "Too many tries. Wait a few minutes.")
        if not recordings and "/audio" in path.lower():
            return refuse(403, "Recordings are blocked on the public link")
        body = b""
        async for part in request.stream():
            body += part
            if len(body) > BODY:
                return refuse(413, "Too large")
        send = {name: headers[name] for name in PASS_ON if name in headers}
        send.update({"host": local_site.netloc, "accept-encoding": "identity"})
        if "origin" in headers:
            send["origin"] = local
        target = request.scope["raw_path"].decode("ascii") + ("?" + request.url.query if request.url.query else "")
        if not target.startswith("/") or target.startswith("//"):
            return refuse(400, "Bad path")
        try:
            answer = await server.handle_async_request(httpx.Request(request.method, local + target, headers=send, content=body, extensions=wait))
        except httpx.HTTPError:
            return refuse(502, "The dashboard is not running")

        async def content():
            try:
                async for part in answer.aiter_raw():
                    yield part
            finally:
                await answer.aclose()
        response = StreamingResponse(content(), answer.status_code)
        response.raw_headers = []
        for name, value in answer.headers.multi_items():
            if name in KEEP_OUT:
                continue
            if name == "content-security-policy":
                value = value.replace("ws://" + local_site.netloc, "wss://" + public_site.netloc)
            elif name == "location":
                value = value.replace(local, public)
            elif name == "set-cookie" and "secure" not in value.lower():
                value += "; Secure"
            response.raw_headers.append((name.encode("latin-1"), value.encode("latin-1")))
        response.raw_headers.append((b"x-robots-tag", b"noindex, nofollow"))
        return response

    async def live(socket):
        headers = socket.headers
        if (headers.get("host") != public_site.netloc or headers.get("origin") != public
                or len(open_sockets) >= SOCKETS or too_many(visitor(headers), "/ws", (120, 60))):
            await socket.close(1008)
            return
        open_sockets.add(socket)
        try:
            async with websockets.connect(f"ws://{local_site.netloc}/ws", origin=local, proxy=None, open_timeout=5,
                                          additional_headers={"Cookie": headers.get("cookie", "")}) as feed:
                await socket.accept()

                async def outward():
                    async for message in feed:
                        await socket.send_text(message)

                async def inward():
                    while True:
                        message = await socket.receive_text()
                        if len(message) > 1024:
                            return
                        await feed.send(message)
                tasks = [asyncio.create_task(outward()), asyncio.create_task(inward())]
                _, waiting = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                for task in waiting:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
        except (OSError, TimeoutError, websockets.WebSocketException, WebSocketDisconnect):
            pass
        finally:
            open_sockets.discard(socket)
            try:
                await socket.close(1008)  # not signed in, signed out, or the server stopped
            except (RuntimeError, WebSocketDisconnect):
                pass  # already closed by the visitor

    methods = ["GET", "HEAD", "POST", "PUT", "DELETE"]
    return Starlette(routes=[WebSocketRoute("/ws", live), Route("/{path:path}", forward, methods=methods)])


def easy_passwords():
    """Usernames that still have a password anyone could guess."""
    import hmac
    import psycopg
    import keep_data
    sys.path.insert(1, os.getcwd())
    from classguard.secure import _derive
    env = keep_data.live()
    if not env:
        raise SystemExit("Start the dashboard first.")
    with psycopg.connect(env["CG_DSN"], options="-c default_transaction_read_only=on") as db:
        users = db.execute("SELECT username,salt,password_hash FROM cg_users WHERE status<>'disabled'").fetchall()
    found = []
    for name, salt, sealed in users:
        words = {"admin", "teacher", "operator", "principal", "password", name.lower(), re.sub(r"\d+$", "", name.lower())}
        guesses = {w + end for w in words for end in ("", "123", "1234", "12345678", "123456789012")}
        if any(hmac.compare_digest(bytes(sealed), _derive(guess, bytes(salt))) for guess in guesses):
            found.append(name)
    return found


if __name__ == "__main__":
    if sys.argv[1:2] == ["check"]:
        easy = easy_passwords()
        if easy:
            raise SystemExit("These accounts still have an easy password: " + ", ".join(easy) +
                             "\nChange them with tools\\change-account.bat, then try again.")
        print("Passwords checked.")
    else:
        import uvicorn
        web, port = os.environ.get("CG_WEB_PORT") or "48800", int(os.environ.get("CG_PUBLIC_PORT") or 48810)
        uvicorn.run(make_app(sys.argv[2], "http://127.0.0.1:" + web, "recordings" in sys.argv[3:]), host="127.0.0.1", port=port,
                    log_level="warning", access_log=False, proxy_headers=False, server_header=False)
