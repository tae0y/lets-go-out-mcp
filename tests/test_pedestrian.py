"""Tests for get_pedestrian_route tool — uses real TMAP API."""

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

from lets_go_out.app import get_pedestrian_route  # noqa: E402


@pytest.mark.skipif(not os.environ.get("TMAP_APP_KEY"), reason="TMAP_APP_KEY not set")
class TestPedestrianRouteIntegration:
    async def test_short_walk(self):
        """가까운 두 지점 도보 경로 기본 필드 확인."""
        result = await get_pedestrian_route(
            start_name="신촌역",
            start_lon=126.936928,
            start_lat=37.555162,
            end_name="홍대입구역",
            end_lon=126.923735,
            end_lat=37.557151,
        )
        assert "소요시간" in result or ("분" in result and "m" in result)
        assert "거리" in result or "m" in result
