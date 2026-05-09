"""
File Watcher for monitoring filesystem changes and incrementally indexing them.
"""
from __future__ import annotations

import logging
import threading
import time
from pathlib import Path
from queue import Empty, Queue
from typing import Any

try:
    from watchdog.events import (
        FileCreatedEvent,
        FileDeletedEvent,
        FileModifiedEvent,
        FileSystemEventHandler,
    )
    from watchdog.observers import Observer
except ImportError:
    Observer = None
    FileSystemEventHandler = object

log = logging.getLogger(__name__)


class DevSearchEventHandler(FileSystemEventHandler):
    """Handles watchdog events and queues them for processing."""

    def __init__(self, event_queue: Queue) -> None:
        self.event_queue = event_queue
        super().__init__()

    def on_modified(self, event):
        if not event.is_directory:
            self.event_queue.put(("modified", Path(event.src_path)))

    def on_created(self, event):
        if not event.is_directory:
            self.event_queue.put(("created", Path(event.src_path)))

    def on_deleted(self, event):
        if not event.is_directory:
            self.event_queue.put(("deleted", Path(event.src_path)))

    def on_moved(self, event):
        if not event.is_directory:
            self.event_queue.put(("deleted", Path(event.src_path)))
            self.event_queue.put(("created", Path(event.dest_path)))


class FileWatcher:
    """Monitors directories for changes and triggers incremental indexing."""

    def __init__(self, index_service: Any, config: Any) -> None:
        self._index_service = index_service
        self._config = config
        self._observer = Observer() if Observer else None
        self._event_queue: Queue = Queue()
        self._stop_event = threading.Event()
        self._worker_thread: threading.Thread | None = None
        self._is_running = False

    def watch(self, directories: list[Path]) -> None:
        """Start watching the given directories."""
        if not self._observer:
            log.error("watchdog is not installed. Watch mode is disabled.")
            return

        handler = DevSearchEventHandler(self._event_queue)

        for directory in directories:
            dir_path = directory.resolve()
            if dir_path.exists() and dir_path.is_dir():
                self._observer.schedule(
                    handler,
                    str(dir_path),
                    recursive=self._config.watch_mode.recursive
                )
                log.info("Started watching %s", dir_path)

        self._observer.start()
        self._is_running = True

        # Start the background worker to debounce and process events
        self._worker_thread = threading.Thread(target=self._process_events, daemon=True)
        self._worker_thread.start()

    def stop(self) -> None:
        """Stop watching."""
        if self._observer and self._is_running:
            self._observer.stop()
            self._observer.join()

        self._stop_event.set()
        if self._worker_thread:
            self._worker_thread.join()
        self._is_running = False
        log.info("Stopped watching directories.")

    def _process_events(self) -> None:
        """Background worker that debounces events and triggers incremental updates."""
        debounce_seconds = self._config.watch_mode.debounce_seconds
        pending_changes = set()

        while not self._stop_event.is_set():
            try:
                # Wait for at least one event
                event_type, path = self._event_queue.get(timeout=0.5)
                pending_changes.add(path)

                # Drain the queue to debounce rapid consecutive events
                while True:
                    try:
                        _, next_path = self._event_queue.get_nowait()
                        pending_changes.add(next_path)
                    except Empty:
                        break

                # Sleep briefly to debounce further rapid events
                time.sleep(debounce_seconds)

                # Drain any more events that arrived during sleep
                while True:
                    try:
                        _, next_path = self._event_queue.get_nowait()
                        pending_changes.add(next_path)
                    except Empty:
                        break

                # Trigger a fast incremental update based on the directory root.
                # In a highly optimized system, we would inject specific files.
                # However, the IncrementalUpdater in IndexService automatically diffs the tree quickly.
                # We can call build_index for the parent directory of the changed files.
                directories_to_update = {p.parent for p in pending_changes}
                for dir_path in directories_to_update:
                    log.info("Detected changes in %s. Triggering incremental index...", dir_path)
                    try:
                        self._index_service.build_index(dir_path)
                    except Exception as e:
                        log.error("Incremental index failed for %s: %s", dir_path, e)

                pending_changes.clear()

            except Empty:
                continue
            except Exception as e:
                log.debug("Event processing error: %s", e)
