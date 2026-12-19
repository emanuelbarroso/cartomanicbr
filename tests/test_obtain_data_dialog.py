"""The download target (dataset + append/replace) is fixed when the
download starts: changing the form while it runs must not send the result
elsewhere. Real Tk dialog on a temp store; no network (fake fetchers)."""
import threading
import time
import tkinter as tk

import pandas as pd
import pytest

from cartomanic.engine.snapshot_store import SnapshotStore
from cartomanic.gui import obtain_data_dialog as odd


def _pump_until(root, cond, timeout=10.0):
    end = time.monotonic() + timeout
    while not cond():
        if time.monotonic() > end:
            raise AssertionError("timeout")
        root.update()
        time.sleep(0.02)


def test_switching_dataset_mid_download_still_saves_to_the_original(root, tmp_path, monkeypatch):
    release = threading.Event()

    def slow_fetch():
        release.wait(5)
        return pd.DataFrame({"x": [1, 2, 3]})

    datasets = [
        odd._Dataset("ds_a", "A", slow_fetch),
        odd._Dataset("ds_b", "B", lambda: pd.DataFrame({"y": [9]})),
    ]
    monkeypatch.setattr(odd, "_INTERNET_DATASETS", datasets)
    store = SnapshotStore(tmp_path / "store")
    done = []
    dialog = odd.ObtainFromInternetDialog(root, store=store, on_downloaded=done.append)
    try:
        dialog.dataset_var.set("A")
        dialog.refresh_buffer_state()
        dialog._start()
        assert str(dialog.dataset_combo.cget("state")) == "disabled"

        dialog.dataset_var.set("B")  # what a user could do if the combo weren't locked
        release.set()
        _pump_until(root, lambda: done)

        assert done == ["ds_a"]
        assert store.count("ds_a") == 1
        assert store.count("ds_b") == 0
        assert list(store.latest("ds_a").columns) == ["x"]
        assert str(dialog.dataset_combo.cget("state")) == "readonly"
    finally:
        release.set()
        dialog.destroy()


def test_older_censuses_are_an_internet_source():
    from cartomanic.data import ibge_source
    ids = [d.id for d in odd._INTERNET_DATASETS]
    assert ibge_source.CENSOS_ANTERIORES_DATASET in ids
