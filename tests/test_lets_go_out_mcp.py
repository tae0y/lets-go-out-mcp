import sys
from unittest.mock import MagicMock

import pytest


class MockFastMCP:
    def __init__(self, **kwargs):
        pass

    def tool(self):
        def decorator(func):
            return func

        return decorator

    def http_app(self, **kwargs):
        pass


sys.modules["fastmcp"] = MagicMock()
sys.modules["fastmcp"].FastMCP = MockFastMCP

from lets_go_out.app import (  # noqa: E402
    get_driving_route,
    get_driving_route_timemachine,
    get_pedestrian_route,
    get_transit_route,
)


class TestStubTools:
    @pytest.mark.asyncio
    async def test_get_driving_route_not_implemented(self):
        with pytest.raises(NotImplementedError):
            await get_driving_route(
                start_name="서울역",
                start_lon=126.9726,
                start_lat=37.5546,
                end_name="강남역",
                end_lon=127.0276,
                end_lat=37.4979,
            )

    @pytest.mark.asyncio
    async def test_get_driving_route_timemachine_not_implemented(self):
        with pytest.raises(NotImplementedError):
            await get_driving_route_timemachine(
                start_name="서울역",
                start_lon=126.9726,
                start_lat=37.5546,
                end_name="강남역",
                end_lon=127.0276,
                end_lat=37.4979,
                departure_time="202503261430",
            )

    @pytest.mark.asyncio
    async def test_get_transit_route_not_implemented(self):
        with pytest.raises(NotImplementedError):
            await get_transit_route(
                start_name="서울역",
                start_lon=126.9726,
                start_lat=37.5546,
                end_name="강남역",
                end_lon=127.0276,
                end_lat=37.4979,
            )

    @pytest.mark.asyncio
    async def test_get_pedestrian_route_not_implemented(self):
        with pytest.raises(NotImplementedError):
            await get_pedestrian_route(
                start_name="서울역",
                start_lon=126.9726,
                start_lat=37.5546,
                end_name="강남역",
                end_lon=127.0276,
                end_lat=37.4979,
            )
