import os

from fastmcp import FastMCP

mcp = FastMCP(
    name="Let's Go Out",
    instructions="""You have access to TMAP-based route navigation tools.

Available tools:
- get_driving_route(): Get car navigation route between two points
- get_driving_route_timemachine(): Get car navigation route with a specified departure time
- get_transit_route(): Get public transit route between two points
- get_pedestrian_route(): Get walking route between two points

Use these tools when the user asks for directions or route information.""",
)

TMAP_APP_KEY = os.environ.get("TMAP_APP_KEY", "")


@mcp.tool()
async def get_driving_route(
    start_name: str,
    start_lon: float,
    start_lat: float,
    end_name: str,
    end_lon: float,
    end_lat: float,
) -> str:
    """
    Get car navigation route between two points using TMAP API.

    Args:
        start_name: Name of the departure location
        start_lon: Longitude of the departure location
        start_lat: Latitude of the departure location
        end_name: Name of the destination
        end_lon: Longitude of the destination
        end_lat: Latitude of the destination

    Returns:
        Route information including distance, duration, and turn-by-turn directions
    """
    raise NotImplementedError("TODO")


@mcp.tool()
async def get_driving_route_timemachine(
    start_name: str,
    start_lon: float,
    start_lat: float,
    end_name: str,
    end_lon: float,
    end_lat: float,
    departure_time: str,
) -> str:
    """
    Get car navigation route with a specified departure time using TMAP Timemachine API.

    Args:
        start_name: Name of the departure location
        start_lon: Longitude of the departure location
        start_lat: Latitude of the departure location
        end_name: Name of the destination
        end_lon: Longitude of the destination
        end_lat: Latitude of the destination
        departure_time: Departure datetime in format "YYYYMMDDHHmm" (e.g., "202503261430")

    Returns:
        Route information including predicted distance, duration, and directions
    """
    raise NotImplementedError("TODO")


@mcp.tool()
async def get_transit_route(
    start_name: str,
    start_lon: float,
    start_lat: float,
    end_name: str,
    end_lon: float,
    end_lat: float,
) -> str:
    """
    Get public transit route between two points using TMAP API.

    Args:
        start_name: Name of the departure location
        start_lon: Longitude of the departure location
        start_lat: Latitude of the departure location
        end_name: Name of the destination
        end_lon: Longitude of the destination
        end_lat: Latitude of the destination

    Returns:
        Route information including transit lines, transfer points, and total duration
    """
    raise NotImplementedError("TODO")


@mcp.tool()
async def get_pedestrian_route(
    start_name: str,
    start_lon: float,
    start_lat: float,
    end_name: str,
    end_lon: float,
    end_lat: float,
) -> str:
    """
    Get walking route between two points using TMAP API.

    Args:
        start_name: Name of the departure location
        start_lon: Longitude of the departure location
        start_lat: Latitude of the departure location
        end_name: Name of the destination
        end_lon: Longitude of the destination
        end_lat: Latitude of the destination

    Returns:
        Route information including walking distance, duration, and turn-by-turn directions
    """
    raise NotImplementedError("TODO")


def main():
    import uvicorn

    class AcceptHeaderFixMiddleware:
        """Rewrite wildcard Accept (*/*) to the explicit types MCP SDK expects."""

        def __init__(self, app):
            self.app = app

        async def __call__(self, scope, receive, send):
            if scope["type"] == "http":
                headers = list(scope.get("headers", []))
                new_headers = []
                for key, value in headers:
                    if key == b"accept" and value == b"*/*":
                        value = b"application/json, text/event-stream"
                    new_headers.append((key, value))
                scope["headers"] = new_headers
            return await self.app(scope, receive, send)

    port = int(os.environ.get("PORT", 8000))
    app = mcp.http_app(transport="streamable-http", json_response=True, stateless_http=True)
    app = AcceptHeaderFixMiddleware(app)
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")  # nosec B104


if __name__ == "__main__":
    main()
