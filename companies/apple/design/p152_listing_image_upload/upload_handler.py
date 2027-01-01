"""In-memory model of the upload handler in p152. Standard library only.

It stores the images of one batch on several threads and reports each image's status.
Threads are created by hand, because the interviewer ruled out a ready-made pool."""
from __future__ import annotations

import hashlib
import threading
from collections.abc import Callable
from dataclasses import dataclass, field

PENDING, STORING, STORED, FAILED = "PENDING", "STORING", "STORED", "FAILED"
MAX_IMAGES = 20
MAX_BYTES = 10_000_000


class UploadRejected(ValueError):
    """The request is refused as a whole, and nothing is stored."""


@dataclass
class _Image:
    image_id: str
    filename: str
    data: bytes
    status: str = PENDING
    error: str | None = None


@dataclass
class _Session:
    session_id: str
    images: dict[str, _Image]
    unfinished: int
    version: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock)
    done: threading.Event = field(default_factory=threading.Event)
    send: Callable[[dict], None] | None = None


def image_type(data: bytes) -> str | None:
    """Return "jpeg" or "png" according to the first bytes of the file, or None for anything else."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    return None


class UploadHandler:
    """Accept batches of images, store them in parallel and report the status of every image."""

    def __init__(self, store: Callable[[str, bytes], None], threads_per_batch: int = 4) -> None:
        """`store(image_id, data)` saves one image and raises an exception when it cannot."""
        if threads_per_batch < 1:
            raise ValueError("threads_per_batch must be at least 1")
        self._store = store
        self._threads_per_batch = threads_per_batch
        self._lock = threading.Lock()
        self._sessions: dict[str, _Session] = {}
        self._by_key: dict[tuple[str, str], tuple[str, str]] = {}

    def submit(self, user_id: str, key: str, files: list[tuple[str, bytes]]) -> tuple[str, list[str]]:
        """Return (session id, image ids in request order) without waiting for the storage work.

        The same user and key return the first answer again and store nothing new. They raise
        UploadRejected when the files differ. UploadRejected is also raised for an empty batch,
        more than MAX_IMAGES files, an empty or too large file, and a file that is not JPEG or PNG."""
        if not 1 <= len(files) <= MAX_IMAGES:
            raise UploadRejected(f"a batch holds 1 to {MAX_IMAGES} images")
        digest = hashlib.sha256()
        for name, data in files:
            if not 1 <= len(data) <= MAX_BYTES:
                raise UploadRejected(f"{name}: the size must be 1 to {MAX_BYTES} bytes")
            if image_type(data) is None:
                raise UploadRejected(f"{name}: only JPEG and PNG are accepted")
            for part in (name.encode(), data):
                digest.update(len(part).to_bytes(8, "big") + part)
        fingerprint = digest.hexdigest()
        with self._lock:
            known = self._by_key.get((user_id, key))
            if known is not None:
                if known[1] != fingerprint:
                    raise UploadRejected("this key was used with different files")
                return known[0], list(self._sessions[known[0]].images)
            session_id = f"s{len(self._sessions) + 1}"
            images = [_Image(f"{session_id}-i{n}", name, data) for n, (name, data) in enumerate(files, 1)]
            session = _Session(session_id, {im.image_id: im for im in images}, len(images))
            self._sessions[session_id] = session
            self._by_key[(user_id, key)] = (session_id, fingerprint)
        self._start(session, images)
        return session_id, [im.image_id for im in images]

    def connect(self, session_id: str, send: Callable[[dict], None]) -> None:
        """Send one SNAPSHOT event with the current state, and then every later event in order.

        `send` must return quickly, for example by adding the event to a queue. It must not call
        this handler. A new connection replaces the old one."""
        session = self._sessions[session_id]
        with session.lock:
            session.send = send
            self._emit(session, {"type": "SNAPSHOT", **self._summary(session)})

    def disconnect(self, session_id: str) -> None:
        """Stop sending events for this session. The storage work continues."""
        session = self._sessions[session_id]
        with session.lock:
            session.send = None

    def state(self, session_id: str) -> dict:
        """Return the status of every image, the counts and whether the batch is complete."""
        session = self._sessions[session_id]
        with session.lock:
            return self._summary(session)

    def retry(self, session_id: str, image_id: str) -> bool:
        """Store one FAILED image again and return True. Return False for any other status.

        The handler keeps the bytes of a failed image, so the caller does not send them again."""
        session = self._sessions[session_id]
        with session.lock:
            image = session.images[image_id]
            if image.status != FAILED:
                return False
            image.status, image.error = PENDING, None
            session.unfinished += 1
            session.done.clear()
            session.version += 1
            self._emit(session, self._event(image))
        self._start(session, [image])
        return True

    def wait(self, session_id: str, timeout: float | None = None) -> bool:
        """Return True when no image is unfinished, or False when the timeout ends first."""
        return self._sessions[session_id].done.wait(timeout)

    # Everything below is private.

    def _start(self, session: _Session, images: list[_Image]) -> None:
        todo = iter(images)
        todo_lock = threading.Lock()

        def work() -> None:
            while True:
                with todo_lock:
                    image = next(todo, None)
                if image is None:
                    return
                self._save(session, image)

        for n in range(min(self._threads_per_batch, len(images))):
            try:
                threading.Thread(target=work, name=f"upload-{session.session_id}-{n}", daemon=True).start()
            except RuntimeError:                      # the machine cannot start another thread
                if n == 0:
                    for image in images:
                        self._change(session, image, FAILED, "no_thread")
                return                                # the threads that did start take all the work

    def _save(self, session: _Session, image: _Image) -> None:
        self._change(session, image, STORING)
        try:
            self._store(image.image_id, image.data)   # slow, so no lock is held here
        except Exception as exc:
            self._change(session, image, FAILED, str(exc) or type(exc).__name__)
        else:
            self._change(session, image, STORED)

    def _change(self, session: _Session, image: _Image, status: str, error: str | None = None) -> None:
        # One lock covers the record and the event, so no client sees an old status after a new one.
        with session.lock:
            image.status, image.error = status, error
            session.version += 1
            self._emit(session, self._event(image))
            if status in (STORED, FAILED):
                if status == STORED:
                    image.data = b""                  # the store owns the bytes now
                session.unfinished -= 1
                if session.unfinished == 0:
                    self._emit(session, {"type": "COMPLETE", **self._counts(session)})
                    session.done.set()

    def _emit(self, session: _Session, event: dict) -> None:
        if session.send is None:
            return
        try:
            session.send({**event, "version": session.version})
        except Exception:
            session.send = None                       # a broken client must not stop the storage work

    @staticmethod
    def _event(image: _Image) -> dict:
        event = {"type": "IMAGE", "image_id": image.image_id, "status": image.status}
        return event if image.error is None else {**event, "error": image.error}

    @staticmethod
    def _counts(session: _Session) -> dict:
        statuses = [im.status for im in session.images.values()]
        return {"stored": statuses.count(STORED), "failed": statuses.count(FAILED)}

    def _summary(self, session: _Session) -> dict:
        return {"images": {im.image_id: im.status for im in session.images.values()},
                **self._counts(session), "complete": session.unfinished == 0}
