# test_sessions.py
import os
import time

import pytest

from sessions import cleanup_old, index_dir

GOOD = "123e4567-e89b-42d3-a456-426614174000"


def test_valid_id_gives_folder():
    assert index_dir(GOOD).endswith(GOOD)


@pytest.mark.parametrize("bad", [None, "", "../etc/passwd", "abc", GOOD + "/x", GOOD.upper()])
def test_bad_ids_are_rejected(bad):
    with pytest.raises(ValueError):
        index_dir(bad)


def test_cleanup_removes_only_old_folders(tmp_path):
    old, new = tmp_path / "old", tmp_path / "new"
    old.mkdir(); new.mkdir()
    past = time.time() - 3 * 24 * 3600
    os.utime(old, (past, past))
    cleanup_old(str(tmp_path))
    assert not old.exists() and new.exists()