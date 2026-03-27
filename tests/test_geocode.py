"""Tests for geocode tool — uses real TMAP Geocoding API."""

import os

# Load .env manually for test runs
from pathlib import Path

import pytest

env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())

from lets_go_out.app import geocode  # noqa: E402


@pytest.mark.skipif(not os.environ.get("TMAP_APP_KEY"), reason="TMAP_APP_KEY not set")
class TestGeocodeIntegration:
    async def test_well_known_address(self):
        """서울시청 주소 → 좌표 변환 정확도 확인."""
        result = await geocode("서울특별시 중구 태평로1가 31")
        assert "lon" in result
        assert "lat" in result
        lon = float(result["lon"])
        lat = float(result["lat"])
        # 서울시청 좌표 범위 (WGS84)
        assert 126.97 < lon < 126.98
        assert 37.56 < lat < 37.58

    async def test_road_name_address(self):
        """도로명 주소 변환."""
        result = await geocode("서울특별시 중구 을지로 65")
        assert "lon" in result
        assert "lat" in result
        assert float(result["lon"]) != 0
        assert float(result["lat"]) != 0

    async def test_unknown_address_returns_error(self):
        """존재하지 않는 주소는 오류 문자열 반환."""
        result = await geocode("존재하지않는시 없는구 모르는동 999999")
        assert "error" in result

    async def test_missing_gu_gun_returns_error(self):
        """구/군 없이 동만 입력하면 오류 반환."""
        result = await geocode("을지로")
        assert "error" in result
