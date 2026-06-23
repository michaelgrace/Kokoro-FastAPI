from collections import deque
from threading import Thread, Event
from typing import Callable, Optional
import time
import logging

logger = logging.getLogger(__name__)
if not logger.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter('%(asctime)s %(levelname)s [%(name)s] %(message)s'))
    logger.addHandler(_h)
logger.setLevel(logging.INFO)

class InMemoryQueue:
    def __init__(self, delay_seconds: float = 1.0):
        self.q = deque()
        self.delay = delay_seconds
        self._stop = Event()
        self._worker: Optional[Thread] = None
        self._handler: Optional[Callable[[dict], None]] = None

    def start(self, handler: Callable[[dict], None]):
        self._handler = handler
        if self._worker is None:
            self._worker = Thread(target=self._loop, daemon=True)
            self._worker.start()
            logger.info("InMemoryQueue worker thread started with delay=%s", self.delay)

    def enqueue(self, item: dict):
        self.q.append(item)
        logger.info("Enqueued item: %s (queue length=%d)", item, len(self.q))

    def stop(self):
        self._stop.set()
        if self._worker and self._worker.is_alive():
            self._worker.join(timeout=2)

    def _loop(self):
        while not self._stop.is_set():
            if not self.q:
                time.sleep(0.1)
                continue
            item = self.q.popleft()
            if self._handler:
                try:
                    self._handler(item)
                except Exception as e:  # noqa
                    logger.exception("Handler raised for item %s: %s", item, e)
            time.sleep(self.delay)
