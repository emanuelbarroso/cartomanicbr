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

