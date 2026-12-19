"""Fetching and loading municipality/state geometry.

Downloads go through `geobr` and land in a `SnapshotStore` (Cartomanic's
standard pattern for anything fetched from the internet -- see
`cartomanic.engine.snapshot_store`). Rendering code never talks to geobr
directly; it asks this module for "whatever the latest snapshot says".

geobr finds its files through the GitHub API, which allows only 60
anonymous requests per hour per IP (and geobr's metadata cache lives in a
per-process temp dir, so every app run asks again). When that lookup fails,
the same file is downloaded straight from the geobr data release -- plain
release downloads aren't rate limited -- and filtered the way geobr would.
"""
from __future__ import annotations

import tempfile
import threading
import urllib.request
from pathlib import Path
from typing import Callable, Optional, Set

import geopandas as gpd

from ..engine.snapshot_store import SnapshotStore
from . import user_store

MUNICIPIOS_DATASET = "municipios"
ESTADOS_DATASET = "estados"

# IBGE's Malha Municipal year the map uses. 2025 is the first with Boa
# Esperança do Norte (MT, 5101837), installed after the 2022 census.
GEOMETRY_YEAR = 2025

_GEOBR_DATA_RELEASE_FALLBACK = "v2.0.0"
_GEOBR_ASSET_URL = "https://github.com/ipea/geobr_prep_data/releases/download/{release}/{name}"
# IBGE "áreas operacionais" (Lagoa Mirim / Lagoa dos Patos, RS): water
# bodies with placeholder município codes; geobr drops them by default
_AREAS_OPERACIONAIS = (4300001, 4300002)
_TIMEOUT_S = 300

_prepared: Set[Path] = set()
_prepare_lock = threading.Lock()


def default_store() -> SnapshotStore:
    """The user's data store (see `cartomanic.data.user_store`): outside
    the install dir, so upgrades never touch it. Migrated/seeded from the
    bundled data the first time it's used in this process."""
    root = user_store.user_data_root()
    with _prepare_lock:
        if root not in _prepared:
            store = user_store.prepare_user_store(root)
            _prepared.add(root)
            return store
    return SnapshotStore(root)


def _geobr_release() -> str:
    try:
        from geobr.utils import GEOBR_DATA_RELEASE
        return GEOBR_DATA_RELEASE
    except Exception:  # noqa: BLE001 - layout differs across geobr versions
        return _GEOBR_DATA_RELEASE_FALLBACK


def asset_url(geography: str, year: int, simplified: bool) -> str:
    suffix = "_simplified" if simplified else ""
    return _GEOBR_ASSET_URL.format(release=_geobr_release(), name=f"{geography}_{year}{suffix}.parquet")


def _download_asset(geography: str, year: int, simplified: bool) -> gpd.GeoDataFrame:
    url = asset_url(geography, year, simplified)
    req = urllib.request.Request(url, headers={"User-Agent": "cartomanic"})
    with tempfile.TemporaryDirectory(prefix="cartomanic_geo_") as tmp:
        path = Path(tmp) / "data.parquet"
        with urllib.request.urlopen(req, timeout=_TIMEOUT_S) as resp, open(path, "wb") as out:
            while chunk := resp.read(1 << 20):
                out.write(chunk)
        return gpd.read_parquet(path)


def drop_areas_operacionais(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    keep = ~gdf["code_muni"].astype("int64").isin(_AREAS_OPERACIONAIS)
    return gdf[keep].reset_index(drop=True)


def _with_fallback(via_geobr: Callable[[], gpd.GeoDataFrame], geography: str, year: int,
                   simplified: bool) -> gpd.GeoDataFrame:
    try:
        return via_geobr()
    except OSError as geobr_exc:  # ConnectionError (rate limit) and requests' errors
        try:
            return _download_asset(geography, year, simplified)
        except OSError as exc:
            raise ConnectionError(
                f"não foi possível baixar a malha de {year} (geobr: {geobr_exc}; "
                f"download direto: {exc}). Verifique a conexão com a internet."
            ) from exc


def fetch_municipios(year: int = GEOMETRY_YEAR, *, simplified: bool = True) -> gpd.GeoDataFrame:
    """Every Brazilian município (no áreas operacionais) in one
    GeoDataFrame, from geobr/IBGE. This is a network call -- the GUI runs
    it off the main thread (see `ObtainDataDialog`)."""
    def via_geobr() -> gpd.GeoDataFrame:
        import geobr
        return geobr.read_municipality(code_muni="all", year=year, simplified=simplified)

    gdf = _with_fallback(via_geobr, "municipalities", year, simplified)
    return drop_areas_operacionais(gdf)


def fetch_estados(year: int = GEOMETRY_YEAR, *, simplified: bool = True) -> gpd.GeoDataFrame:
    def via_geobr() -> gpd.GeoDataFrame:
        import geobr
        return geobr.read_state(year=year, simplified=simplified)

    return _with_fallback(via_geobr, "states", year, simplified)


def load_municipios(store: Optional[SnapshotStore] = None) -> Optional[gpd.GeoDataFrame]:
    """The latest saved municipios snapshot, or None if nothing was ever
    obtained yet."""
    store = store or default_store()
    return store.latest(MUNICIPIOS_DATASET)


def load_estados(store: Optional[SnapshotStore] = None) -> Optional[gpd.GeoDataFrame]:
    store = store or default_store()
    return store.latest(ESTADOS_DATASET)


def load_municipios_for_state(state_abbr: str, store: Optional[SnapshotStore] = None) -> Optional[gpd.GeoDataFrame]:
    gdf = load_municipios(store)
    if gdf is None or "abbrev_state" not in gdf.columns:
        return None
    return gdf[gdf["abbrev_state"] == state_abbr]


__all__ = [
    "MUNICIPIOS_DATASET",
    "ESTADOS_DATASET",
    "GEOMETRY_YEAR",
    "default_store",
    "fetch_municipios",
    "fetch_estados",
    "load_municipios",
    "load_estados",
    "load_municipios_for_state",
]
