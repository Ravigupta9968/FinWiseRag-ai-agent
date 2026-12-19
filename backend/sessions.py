# sessions.py
import os
import re
import shutil
import time

INDEX_ROOT = "indexes"
MAX_AGE = 24 * 3600  # delete indexes untouched for a day
_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def index_dir(session_id):
    """Folder for one browser session. Rejects anything that is not a UUID."""
    if not session_id or not _UUID.match(session_id):
        raise ValueError("Invalid session id.")
    return os.path.join(INDEX_ROOT, session_id)


def cleanup_old(root=INDEX_ROOT, max_age=MAX_AGE):
    if not os.path.isdir(root):
        return
    now = time.time()
    for name in os.listdir(root):
        path = os.path.join(root, name)
        if now - os.path.getmtime(path) > max_age:
            shutil.rmtree(path, ignore_errors=True)