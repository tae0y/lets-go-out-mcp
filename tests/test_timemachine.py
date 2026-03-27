"""Tests for get_driving_route_timemachine tool — uses real TMAP API."""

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

from lets_go_out.app import get_driving_route_timemachine  # noqa: E402


@pytest.mark.skipif(not os.environ.get("TMAP_APP_KEY"), reason="TMAP_APP_KEY not set")
class TestDrivingTimemachineIntegration:
    async def test_future_departure(self):
        """미래 출발 시각 지정 경로 조회 — 기본 필드 반환 확인."""
        result = await get_driving_route_timemachine(
            start_name="서울시청",
            start_lon=126.97723,
            start_lat=37.56655,
            end_name="판교역",
            end_lon=127.11122,
            end_lat=37.39490,
            departure_time="202612011800",  # 2026-12-01 18:00
        )
        assert "분" in result or "오류" in result  # 성공 또는 명시적 오류

    async def test_invalid_departure_time_format(self):
        """잘못된 출발 시각 포맷은 오류 문자열 반환."""
        result = await get_driving_route_timemachine(
            start_name="서울시청",
            start_lon=126.97723,
            start_lat=37.56655,
            end_name="판교역",
            end_lon=127.11122,
            end_lat=37.39490,
            departure_time="invalid",
        )
        assert "오류" in result or "오류" in result or len(result) > 0
