"""Every test session gets its own user data store (a temp dir, seeded
from the bundled data) -- tests must never read or write the real
%LOCALAPPDATA%\\CartomanicBR store."""
import os

import pytest

from cartomanic.data import user_store


@pytest.fixture(scope="session", autouse=True)
def _isolated_user_data_dir(tmp_path_factory):
    previous = os.environ.get(user_store.ENV_VAR)
    os.environ[user_store.ENV_VAR] = str(tmp_path_factory.mktemp("user_data") / "data")
    yield
    if previous is None:
        os.environ.pop(user_store.ENV_VAR, None)
    else:
        os.environ[user_store.ENV_VAR] = previous


@pytest.fixture(scope="session")
def root():
    """One hidden Tk root for every dialog test. Creating and destroying a
    `tk.Tk()` per test made Tcl intermittently fail to re-read its own
    init scripts on Windows ("couldn't read file .../auto.tcl"), randomly
    skipping GUI tests. Each test still destroys the dialogs it opens."""
    import tkinter as tk

    try:
        r = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk indisponível: {exc}")
    r.withdraw()
    yield r
    r.destroy()
