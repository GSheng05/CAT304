"""Local web server for the teacher dashboard. Listens on this computer only."""
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

LOCAL = {"127.0.0.1", "localhost"}
DIST = Path(__file__).resolve().parents[1] / "dashboard" / "dist"


class Feed:
    """Passes messages from the worker threads to every open dashboard."""

    def __init__(self):
        self.loop, self.clients = None, set()

    def publish(self, message):
        if self.loop is not None and not self.loop.is_closed():
            self.loop.call_soon_threadsafe(self._send, message)

    def _send(self, message):
        for client in self.clients:
            if client.full():  # a stuck tab loses old level updates, not new ones
                client.get_nowait()
            client.put_nowait(message)


def create_app(store, feed, status, dist=DIST):
    @asynccontextmanager
    async def lifespan(app):
        feed.loop = asyncio.get_running_loop()

        async def expire():
            while True:
                await asyncio.to_thread(store.purge)
                await asyncio.sleep(3600)
        task = asyncio.create_task(expire())
        yield
        task.cancel()

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        origin = request.headers.get("origin")
        site = request.headers.get("sec-fetch-site", "same-origin")
        if (urlsplit("//" + request.headers.get("host", "")).hostname not in LOCAL
                or (origin and urlsplit(origin).hostname not in LOCAL)
                or (request.url.path.startswith("/api/") and site not in ("same-origin", "none"))):
            return Response("Open the dashboard on the ClassGuard computer.", status_code=403)
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        # Identify only the loopback simulation without minting a staff identity.
        if request.url.path == "/api/me" and response.status_code == 404:
            response.headers["X-ClassGuard-Mode"] = "laptop"
        return response

    def found(action, *args):
        try:
            return action(*args)
        except (KeyError, FileNotFoundError) as exc:
            raise HTTPException(404, "Note not found") from exc
        except ValueError as exc:
            raise HTTPException(422, "Unknown review outcome") from exc

    @app.get("/api/notes")
    def notes():
        return {"notes": store.recent(), "status": status}

    @app.put("/api/notes/{note_id}/review/{outcome}")
    def review(note_id: int, outcome: str):
        return found(store.review, note_id, outcome)

    @app.delete("/api/notes/{note_id}", status_code=204)
    def delete(note_id: int):
        found(store.delete, note_id)

    @app.get("/api/notes/{note_id}/audio")
    def audio(note_id: int):
        return Response(found(store.audio, note_id), media_type="audio/wav")

    @app.websocket("/ws")
    async def live(socket: WebSocket):
        # Browsers always send Origin, so other websites cannot read the feed.
        origin = socket.headers.get("origin")
        if (not origin or urlsplit(origin).hostname not in LOCAL
                or urlsplit("//" + socket.headers.get("host", "")).hostname not in LOCAL):
            await socket.close(1008)
            return
        await socket.accept()
        messages = asyncio.Queue(maxsize=200)
        feed.clients.add(messages)

        async def send():
            while True:
                await socket.send_json(await messages.get())
        sender = asyncio.create_task(send())
        try:
            while True:
                await socket.receive_text()
        except WebSocketDisconnect:
            pass
        finally:
            sender.cancel()
            feed.clients.discard(messages)

    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True))
    else:
        @app.get("/")
        def missing():
            return HTMLResponse("<p>Build the dashboard first: <code>npm --prefix dashboard ci</code>, "
                                "then <code>npm --prefix dashboard run build</code>.</p>")
    return app
