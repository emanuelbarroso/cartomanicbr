"""Geometry download: geobr first, straight geobr-release download when
geobr's GitHub API lookup fails (60 anonymous requests/hour per IP)."""
import sys
import types

import geopandas as gpd
import pytest
from shapely.geometry import Point

from cartomanic.data import geo_source


def _gdf(codes):
    return gpd.GeoDataFrame(
        {"code_muni": [float(c) for c in codes], "geometry": [Point(i, i) for i in range(len(codes))]},
        crs="EPSG:4674",
    )


@pytest.fixture
def fake_geobr(monkeypatch):
    mod = types.SimpleNamespace(calls=[])
    monkeypatch.setitem(sys.modules, "geobr", mod)
    return mod


def test_uses_geobr_and_drops_areas_operacionais(fake_geobr, monkeypatch):
    def read_municipality(**kw):
        fake_geobr.calls.append(kw)
        return _gdf([5101837, 4300001, 4300002, 2800308])
    fake_geobr.read_municipality = read_municipality
    monkeypatch.setattr(geo_source, "_download_asset", lambda *a: pytest.fail("no fallback expected"))

    out = geo_source.fetch_municipios()
    assert fake_geobr.calls[0]["year"] == geo_source.GEOMETRY_YEAR == 2025
    assert sorted(out["code_muni"].astype(int)) == [2800308, 5101837]


def test_falls_back_to_release_download_when_geobr_lookup_fails(fake_geobr, monkeypatch):
    def rate_limited(**kw):
        raise ConnectionError("Failed to download v2 metadata. Check your internet connection.")
    fake_geobr.read_municipality = fake_geobr.read_state = rate_limited
    seen = []

    def download(geography, year, simplified):
        seen.append((geography, year, simplified))
        return _gdf([4300001, 5101837])
    monkeypatch.setattr(geo_source, "_download_asset", download)

    assert list(geo_source.fetch_municipios()["code_muni"].astype(int)) == [5101837]
    geo_source.fetch_estados()
    assert seen == [("municipalities", 2025, True), ("states", 2025, True)]


def test_both_paths_failing_raises_one_clear_error(fake_geobr, monkeypatch):
    def rate_limited(**kw):
        raise ConnectionError("rate limit")
    fake_geobr.read_municipality = rate_limited

    def offline(*a):
        raise OSError("sem rede")
    monkeypatch.setattr(geo_source, "_download_asset", offline)

    with pytest.raises(ConnectionError, match="malha de 2025.*Verifique a conexão"):
        geo_source.fetch_municipios()


def test_asset_url_matches_geobr_release_naming():
    url = geo_source.asset_url("municipalities", 2025, True)
    assert url.startswith("https://github.com/ipea/geobr_prep_data/releases/download/v")
    assert url.endswith("/municipalities_2025_simplified.parquet")
    assert geo_source.asset_url("states", 2025, False).endswith("/states_2025.parquet")
