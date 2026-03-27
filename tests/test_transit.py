"""Tests for get_transit_route tool — uses real TMAP API."""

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

from lets_go_out.app import get_transit_route  # noqa: E402


@pytest.mark.skipif(not os.environ.get("TMAP_APP_KEY"), reason="TMAP_APP_KEY not set")
class TestTransitRouteIntegration:
    async def test_sinchon_to_wangsimni(self):
        """신촌역 → 상왕십리역 대중교통 경로 (API 예제 케이스)."""
        result = await get_transit_route(
            start_name="신촌역",
            start_lon=126.936928,
            start_lat=37.555162,
            end_name="상왕십리역",
            end_lon=127.029281,
            end_lat=37.564436,
        )
        assert "총" in result and "분" in result  # 소요시간
        assert "요금" in result
        assert "환승" in result

    async def test_response_contains_route_segments(self):
        """구간 정보(도보·지하철·버스 등)가 포함되어야 한다."""
        result = await get_transit_route(
            start_name="합정역",
            start_lon=126.914668,
            start_lat=37.549876,
            end_name="강남역",
            end_lon=127.027621,
            end_lat=37.497952,
        )
        assert any(keyword in result for keyword in ["도보", "지하철", "버스", "WALK", "SUBWAY", "BUS"])
