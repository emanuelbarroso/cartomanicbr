"""Where Cartomanic keeps reference data (geometry, IBGE numbers, CSVs).

Two stores, never mixed:

- **bundled** (`data/bundled/`, inside the package -- so inside the install
  dir once frozen): the data shipped with this version. Read-only to the
  app. The installer overwrites it on every upgrade, which is fine,
  because nothing the user does is ever written there.
- **user** (`%LOCALAPPDATA%\\CartomanicBR\\data` on Windows): everything
  the app actually reads and writes. Survives upgrades and uninstalls.

`prepare_user_store` brings the user store up to date on first use in a
process:

1. **Migration.** Before 1.1.2 the app wrote downloads straight into the
   bundled store, at `data/geo_cache/`. 1.1.2 ships its data under a new
   folder name, so the installer no longer overwrites that old catalog; if
   it's still there and the user store doesn't exist yet, it is copied
   over (what the user downloaded under 1.1.x comes along).
2. **Seeding.** Every bundled snapshot not yet offered to this user store
   is copied in -- this is how a new version's new dataset reaches users
   who already have data -- unless that dataset's buffer is already full
   of the user's own snapshots. Each bundled id is offered once, ever
   (`SnapshotStore.seeded`), so a snapshot the user later replaced or
   deleted never comes back.

`CARTOMANIC_DATA_DIR` overrides the user store location -- tests point it at
a temp dir, and a maintainer refreshing the bundled data points it at
`src/cartomanic/data/bundled` (seeding is skipped when both are the same).
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Optional

from ..engine.snapshot_store import SnapshotStore

ENV_VAR = "CARTOMANIC_DATA_DIR"
APP_DIR_NAME = "CartomanicBR"

_DATA_DIR = Path(__file__).resolve().parent
BUNDLED_ROOT = _DATA_DIR / "bundled"
LEGACY_ROOT = _DATA_DIR / "geo_cache"  # pre-1.1.2: user data lived inside the install

_CATALOG = "catalog.duckdb"


def user_data_root() -> Path:
    override = os.environ.get(ENV_VAR)
    if override:
        return Path(override)
    base = os.environ.get("LOCALAPPDATA")
    if base:
        return Path(base) / APP_DIR_NAME / "data"
    return Path.home() / ".cartomanic" / "data"


def _same_dir(a: Path, b: Path) -> bool:
    try:
        return a.resolve() == b.resolve()
    except OSError:
        return False


def _migrate_legacy(user_root: Path, legacy_root: Path) -> bool:
    """Copy a pre-1.1.2 store to `user_root` (which must not exist yet).
    Copies to a sibling temp dir first and renames, so an interrupted copy
    never leaves a half-made user store that would then block migration."""
    legacy_catalog = legacy_root / _CATALOG
    if not legacy_catalog.exists():
        return False
    staging = user_root.with_name(user_root.name + ".migrating")
    if staging.exists():
        shutil.rmtree(staging)
    (staging / "files").mkdir(parents=True)
    shutil.copyfile(legacy_catalog, staging / _CATALOG)
    for row in SnapshotStore.read_catalog(legacy_root):
        src = legacy_root / "files" / f"{row[0]}.parquet"
        if src.exists():
            shutil.copyfile(src, staging / "files" / src.name)
    user_root.parent.mkdir(parents=True, exist_ok=True)
    staging.rename(user_root)

    # drop catalog rows whose parquet didn't exist in the legacy store
    store = SnapshotStore(user_root)
    for row in SnapshotStore.read_catalog(user_root):
        if not (user_root / "files" / f"{row[0]}.parquet").exists():
            store.delete(row[1], row[0])
    return True


def _seed_from_bundled(store: SnapshotStore, bundled_root: Path) -> int:
    seeded = store.seeded_ids()
    added = 0
    for row in SnapshotStore.read_catalog(bundled_root):
        snapshot_id, dataset = row[0], row[1]
        if snapshot_id in seeded:
            continue
        if not store.has(snapshot_id) and store.can_append(dataset):
            if (bundled_root / "files" / f"{snapshot_id}.parquet").exists():
                store.adopt(bundled_root, row)
                added += 1
        store.mark_seeded(snapshot_id)
    return added


def prepare_user_store(
    user_root: Path,
    bundled_root: Path = BUNDLED_ROOT,
    legacy_root: Optional[Path] = LEGACY_ROOT,
) -> SnapshotStore:
    """Migrate (once) + seed, then return the user store. See module doc."""
    user_root = Path(user_root)
    if _same_dir(user_root, bundled_root):
        return SnapshotStore(user_root)  # maintainer mode: editing bundled data itself
    if not (user_root / _CATALOG).exists() and legacy_root is not None \
            and not _same_dir(legacy_root, user_root):
        _migrate_legacy(user_root, Path(legacy_root))
    store = SnapshotStore(user_root)
    _seed_from_bundled(store, Path(bundled_root))
    return store


__all__ = [
    "ENV_VAR", "BUNDLED_ROOT", "LEGACY_ROOT",
    "user_data_root", "prepare_user_store",
]
