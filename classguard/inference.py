"""One bounded, restartable local inference process. No ordinary audio on disk."""
import multiprocessing as mp
from threading import Lock


def _serve(conn, factory):
    try:
        run = factory()
        conn.send(("ready", getattr(run, "backend", None)))
        while True:
            args = conn.recv()
            try:
                conn.send(("result", run(*args)))
            except Exception as exc:
                # Never send transcripts or exception messages containing inputs.
                conn.send(("error", type(exc).__name__))
    except (EOFError, BrokenPipeError):
        pass
    except Exception as exc:
        try:
            conn.send(("error", type(exc).__name__))
        except (EOFError, OSError):
            pass
    finally:
        conn.close()


class InferenceError(RuntimeError):
    """A failed, timed-out or unavailable model, never a negative prediction."""


class IsolatedInference:
    def __init__(self, factory, *, timeout=8., startup_timeout=90., restart_timeout=12.):
        self.factory = factory
        self.timeout, self.startup_timeout = timeout, startup_timeout
        self.restart_timeout = restart_timeout
        self.process = self.conn = None
        self._backend = None
        self.lock = Lock()

    @property
    def backend(self):
        """Report a ready, live worker only; health readers do not block."""
        process = self.process
        try:
            return self._backend if process is not None and process.is_alive() else None
        except ValueError:  # process closed concurrently by the inference caller
            return None

    def _receive(self, timeout, expected):
        if not self.conn.poll(timeout):
            raise InferenceError("Local inference deadline exceeded")
        kind, value = self.conn.recv()
        if kind != expected:
            raise InferenceError(f"Local inference failed ({value})")
        return value

    def _start(self, timeout):
        self._close()
        ctx = mp.get_context("spawn")
        parent, child = ctx.Pipe()
        self.conn = parent
        self.process = ctx.Process(target=_serve, args=(child, self.factory), daemon=True)
        try:
            self.process.start()
            self._backend = self._receive(timeout, "ready")
        finally:
            child.close()

    def warm(self):
        with self.lock:
            try:
                self._start(self.startup_timeout)
            except Exception as exc:
                self._close()
                if isinstance(exc, InferenceError):
                    raise
                raise InferenceError(f"Local model startup failed ({type(exc).__name__})") from None

    def __call__(self, *args):
        with self.lock:
            try:
                if self.process is None or not self.process.is_alive():
                    self._start(self.restart_timeout)
                self.conn.send(args)
                return self._receive(self.timeout, "result")
            except Exception as exc:
                self._close()
                if isinstance(exc, InferenceError):
                    raise
                raise InferenceError(f"Local inference failed ({type(exc).__name__})") from None

    def _close(self):
        self._backend = None
        if self.conn:
            self.conn.close()
            self.conn = None
        if self.process:
            if self.process.pid is not None:
                self.process.join(.3)
                if self.process.is_alive():
                    self.process.terminate()
                    self.process.join(1)
                if self.process.is_alive():
                    self.process.kill()
                self.process.join(1)
            self.process.close()
            self.process = None

    def close(self):
        with self.lock:
            self._close()
