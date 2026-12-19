"""User data store: migration from the pre-1.1.2 location and seeding
from the bundled data. Builds small fake stores -- no real geometry."""
from datetime import datetime, timedelta

import pandas as pd

from cartomanic.data import user_store
from cartomanic.data.user_store import prepare_user_store
from cartomanic.engine.snapshot_store import MAX_SNAPSHOTS, SnapshotStore


def _store_with(root, **datasets):
    """`datasets`: name -> number of snapshots to append."""
    store = SnapshotStore(root)
    for name, n in datasets.items():
        for i in range(n):
            store.append(name, pd.DataFrame({"v": [i]}), params=f"{name}#{i}")
    return store


def _ids(store, dataset):
    return [s.id for s in store.list(dataset)]


def test_fresh_user_store_gets_every_bundled_snapshot(tmp_path):
    bundled = _store_with(tmp_path / "bundled", municipios=1, ibge=1)
    user = prepare_user_store(tmp_path / "user", tmp_path / "bundled", legacy_root=None)
    assert _ids(user, "municipios") == _ids(bundled, "municipios")
    assert _ids(user, "ibge") == _ids(bundled, "ibge")
    assert user.latest("ibge")["v"].tolist() == [0]


def test_seeding_keeps_original_timestamp_so_user_downloads_stay_latest(tmp_path):
    bundled = _store_with(tmp_path / "bundled", municipios=1)
    user = _store_with(tmp_path / "user", municipios=0)
    user.append("municipios", pd.DataFrame({"v": [99]}))  # the user's own, fetched now
    prepare_user_store(tmp_path / "user", tmp_path / "bundled", legacy_root=None)
    assert len(user.list("municipios")) == 2
    assert user.latest("municipios")["v"].tolist() == [99]
    assert user.list("municipios")[0].id == _ids(bundled, "municipios")[0]


def test_seeding_is_once_per_snapshot_even_after_the_user_deletes_it(tmp_path):
    bundled = _store_with(tmp_path / "bundled", municipios=1)
    user = prepare_user_store(tmp_path / "user", tmp_path / "bundled", legacy_root=None)
    bundled_id = _ids(bundled, "municipios")[0]
    user.delete("municipios", bundled_id)
    prepare_user_store(tmp_path / "user", tmp_path / "bundled", legacy_root=None)
    assert user.count("municipios") == 0


def test_replaced_snapshot_is_not_overwritten_by_a_later_prepare(tmp_path):
    bundled = _store_with(tmp_path / "bundled", municipios=1)
    user = prepare_user_store(tmp_path / "user", tmp_path / "bundled", legacy_root=None)
    bundled_id = _ids(bundled, "municipios")[0]
    user.replace("municipios", bundled_id, pd.DataFrame({"v": [42]}))
    prepare_user_store(tmp_path / "user", tmp_path / "bundled", legacy_root=None)
    assert user.latest("municipios")["v"].tolist() == [42]


def test_new_bundled_dataset_reaches_an_existing_user_store(tmp_path):
    """The upgrade case: 1.1.x users already had data; a new version ships a new dataset."""
    bundled = _store_with(tmp_path / "bundled", municipios=1)
    prepare_user_store(tmp_path / "user", tmp_path / "bundled", legacy_root=None)
    bundled.append("ibge_novo", pd.DataFrame({"v": [7]}))  # next version's new data
    user = prepare_user_store(tmp_path / "user", tmp_path / "bundled", legacy_root=None)
    assert user.latest("ibge_novo")["v"].tolist() == [7]


def test_full_user_buffer_is_left_alone(tmp_path):
    _store_with(tmp_path / "bundled", municipios=1)
    user = _store_with(tmp_path / "user", municipios=MAX_SNAPSHOTS)
    own = _ids(user, "municipios")
    prepare_user_store(tmp_path / "user", tmp_path / "bundled", legacy_root=None)
    assert _ids(user, "municipios") == own


def test_legacy_store_is_migrated_with_the_users_downloads(tmp_path):
    """Pre-1.1.2 install: the catalog inside the install dir holds the
    shipped snapshot plus whatever the user downloaded/imported."""
    legacy = _store_with(tmp_path / "legacy", municipios=1)
    legacy.append("meu_csv", pd.DataFrame({"v": [5]}), params="imported from meu.csv")
    shipped_id = _ids(legacy, "municipios")[0]
    # the new version bundles the same shipped snapshot (same id) under the new path
    bundled = SnapshotStore(tmp_path / "bundled")
    bundled.adopt(tmp_path / "legacy", SnapshotStore.read_catalog(tmp_path / "legacy")[0])

    user = prepare_user_store(tmp_path / "user", tmp_path / "bundled", tmp_path / "legacy")
    assert user.latest("meu_csv")["v"].tolist() == [5]
    assert _ids(user, "municipios") == [shipped_id]  # not duplicated by seeding
    assert not (tmp_path / "user.migrating").exists()


def test_legacy_rows_without_their_parquet_are_dropped(tmp_path):
    legacy = _store_with(tmp_path / "legacy", a=1, b=1)
    lost = _ids(legacy, "b")[0]
    (tmp_path / "legacy" / "files" / f"{lost}.parquet").unlink()
    user = prepare_user_store(tmp_path / "user", tmp_path / "nothing", tmp_path / "legacy")
    assert user.count("a") == 1
    assert user.count("b") == 0


def test_legacy_is_ignored_once_the_user_store_exists(tmp_path):
    _store_with(tmp_path / "user", a=1)
    _store_with(tmp_path / "legacy", other=1)
    user = prepare_user_store(tmp_path / "user", tmp_path / "nothing", tmp_path / "legacy")
    assert user.count("other") == 0


def test_maintainer_mode_does_not_seed_bundled_into_itself(tmp_path):
    bundled = _store_with(tmp_path / "bundled", municipios=1)
    store = prepare_user_store(tmp_path / "bundled", tmp_path / "bundled", legacy_root=None)
    assert store.count("municipios") == 1
    assert bundled.seeded_ids() == set()


def test_user_data_root_honours_env_then_localappdata(monkeypatch, tmp_path):
    monkeypatch.setenv(user_store.ENV_VAR, str(tmp_path / "x"))
    assert user_store.user_data_root() == tmp_path / "x"
    monkeypatch.delenv(user_store.ENV_VAR)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "lad"))
    assert user_store.user_data_root() == tmp_path / "lad" / "CartomanicBR" / "data"


def test_default_store_is_outside_the_package(tmp_path):
    from cartomanic.data import geo_source
    store = geo_source.default_store()
    assert user_store.BUNDLED_ROOT not in store.root.resolve().parents
    assert store.root.resolve() != user_store.BUNDLED_ROOT.resolve()
    assert geo_source.load_municipios() is not None  # seeded from the bundled data
