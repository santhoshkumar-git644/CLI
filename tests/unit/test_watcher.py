import time
from unittest.mock import MagicMock

from core.watcher.file_watcher import FileWatcher


class DummyConfig:
    class watch_mode:
        debounce_seconds = 0.1
        recursive = True

def test_file_watcher_debounce(tmp_path):
    index_service = MagicMock()
    watcher = FileWatcher(index_service, DummyConfig())

    # Manually start the worker thread to test debounce logic without watchdog observers
    import threading
    watcher._stop_event = threading.Event()
    watcher._worker_thread = threading.Thread(target=watcher._process_events)
    watcher._worker_thread.start()

    # Put multiple events
    p1 = tmp_path / "file1.py"
    p2 = tmp_path / "file2.py"
    watcher._event_queue.put(("modified", p1))
    watcher._event_queue.put(("created", p2))
    watcher._event_queue.put(("deleted", p1))

    # Wait for debounce
    time.sleep(0.3)

    # Stop watcher
    watcher.stop()

    # Should only trigger build_index once for the parent dir (tmp_path)
    index_service.build_index.assert_called_once_with(tmp_path)
