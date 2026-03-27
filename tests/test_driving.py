"""Tests for get_driving_route tool — uses real TMAP API."""

import os
from pathlib import Path

import pytest

env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())

from lets_go_out.app import get_driving_route  # noqa: E402


@pytest.mark.skipif(not os.environ.get("TMAP_APP_KEY"), reason="TMAP_APP_KEY not set")
class TestDrivingRouteIntegration:
    async def test_seoul_to_pangyo(self):
        """서울요금소 → 서부산요금소 자동차 경로 기본 필드 반환 확인."""
        result = await get_driving_route(
            start_name="서울요금소",
            start_lon=127.10323758,
            start_lat=37.36520202,
            end_name="서부산요금소",
            end_lon=128.87264091,
            end_lat=35.17240084,
        )
        assert "소요시간" in result
        assert "거리" in result
        assert "요금" in result

    async def test_response_contains_numeric_values(self):
        """소요시간·거리 값이 숫자로 포함되어 있어야 한다."""
        result = await get_driving_route(
            start_name="서울시청",
            start_lon=126.97723,
            start_lat=37.56655,
            end_name="판교역",
            end_lon=127.11122,
            end_lat=37.39490,
        )
        # 숫자가 포함된 문자열이어야 함
        assert any(c.isdigit() for c in result)
