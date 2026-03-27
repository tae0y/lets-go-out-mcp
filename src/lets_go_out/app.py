import os
import re

import httpx
from fastmcp import FastMCP

mcp = FastMCP(
    name="Let's Go Out",
    instructions="""You have access to TMAP-based route navigation tools.

IMPORTANT — always call geocode() first:
1. Call geocode() for each address to get coordinates (lon, lat).
2. If geocode() returns an error, report it to the user and stop.
3. Then call the appropriate route tool with the coordinates.

Available tools:
- geocode(): Convert a Korean address string to WGS84 coordinates
- get_driving_route(): Get car navigation route between two points
- get_driving_route_timemachine(): Get car navigation route with a specified departure time
- get_transit_route(): Get public transit route between two points
- get_pedestrian_route(): Get walking route between two points""",
)

TMAP_APP_KEY = os.environ.get("TMAP_APP_KEY", "")
TMAP_BASE_URL = "https://apis.openapi.sk.com"


# ---------------------------------------------------------------------------
# Address parsing helpers
# ---------------------------------------------------------------------------

# 시/도 → API에 넘길 단축 표기 (TMAP은 "서울특별시" 대신 "서울" 등을 사용)
_SIDO_NORMALIZE = {
    "서울특별시": "서울",
    "서울시": "서울",
    "서울": "서울",
    "부산광역시": "부산",
    "부산시": "부산",
    "부산": "부산",
    "대구광역시": "대구",
    "대구시": "대구",
    "대구": "대구",
    "인천광역시": "인천",
    "인천시": "인천",
    "인천": "인천",
    "광주광역시": "광주",
    "광주시": "광주",
    "광주": "광주",
    "대전광역시": "대전",
    "대전시": "대전",
    "대전": "대전",
    "울산광역시": "울산",
    "울산시": "울산",
    "울산": "울산",
    "세종특별자치시": "세종",
    "세종시": "세종",
    "세종": "세종",
    "경기도": "경기",
    "경기": "경기",
    "강원특별자치도": "강원",
    "강원도": "강원",
    "강원": "강원",
    "충청북도": "충북",
    "충북": "충북",
    "충청남도": "충남",
    "충남": "충남",
    "전라북도": "전북",
    "전북특별자치도": "전북",
    "전북": "전북",
    "전라남도": "전남",
    "전남": "전남",
    "경상북도": "경북",
    "경북": "경북",
    "경상남도": "경남",
    "경남": "경남",
    "제주특별자치도": "제주",
    "제주도": "제주",
    "제주": "제주",
}

_SIDO_PATTERN = re.compile(
    r"^(" + "|".join(re.escape(k) for k in sorted(_SIDO_NORMALIZE, key=len, reverse=True)) + r")\s*"
)

# 구/군/시(기초) 패턴
_GU_GUN_PATTERN = re.compile(r"^(\S+(?:특례시|광역시|시|군|구))\s*")

# 동/읍/면/로/길 패턴 (도로명 또는 동명)
_DONG_PATTERN = re.compile(r"^(\S+(?:읍|면|동|가|로|길))\s*")

# 번지 패턴 (숫자[-숫자])
_BUNJI_PATTERN = re.compile(r"^(\d+(?:-\d+)?)\s*")


def _parse_address(address: str) -> dict:
    """
    주소 문자열을 TMAP Geocoding API 파라미터로 분해한다.

    반환: {"city_do", "gu_gun", "dong", "bunji"} 또는 {"error": "..."}
    """
    addr = address.strip()

    # 1) 시/도
    m = _SIDO_PATTERN.match(addr)
    if not m:
        msg = (
            f"주소에서 시/도를 인식할 수 없습니다: '{address}'. "
            "'서울특별시 중구 을지로 65'처럼 시/도부터 입력해 주세요."
        )
        return {"error": msg}
    city_do = _SIDO_NORMALIZE[m.group(1)]
    addr = addr[m.end() :]

    # 2) 구/군 (세종시는 구/군 없음)
    gu_gun = ""
    if city_do != "세종":
        m = _GU_GUN_PATTERN.match(addr)
        if m:
            gu_gun = m.group(1)
            addr = addr[m.end() :]

    # 3) 동/읍/면/로/길
    m = _DONG_PATTERN.match(addr)
    if not m:
        return {"error": f"주소에서 동·읍·면·도로명을 인식할 수 없습니다: '{address}'."}
    dong = m.group(1)
    addr = addr[m.end() :]

    # 4) 번지 (옵션)
    bunji = ""
    m = _BUNJI_PATTERN.match(addr)
    if m:
        bunji = m.group(1)

    return {"city_do": city_do, "gu_gun": gu_gun, "dong": dong, "bunji": bunji}


@mcp.tool()
async def geocode(address: str) -> dict:
    """
    Convert a Korean address string to WGS84 longitude/latitude coordinates.

    Args:
        address: Full Korean address (e.g. "서울특별시 중구 을지로 65")

    Returns:
        {"lon": "126.985121", "lat": "37.56649"} on success,
        {"error": "..."} on failure.
    """
    parsed = _parse_address(address)
    if "error" in parsed:
        return parsed

    params = {
        "version": "1",
        "city_do": parsed["city_do"],
        "gu_gun": parsed["gu_gun"],
        "dong": parsed["dong"],
        "addressFlag": "F00",
        "coordType": "WGS84GEO",
    }
    if parsed["bunji"]:
        params["bunji"] = parsed["bunji"]

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{TMAP_BASE_URL}/tmap/geo/geocoding",
            params=params,
            headers={"Accept": "application/json", "appKey": TMAP_APP_KEY},
        )

    if resp.status_code != 200:
        return {"error": f"Geocoding API 오류 (HTTP {resp.status_code}): {resp.text[:200]}"}

    info = resp.json().get("coordinateInfo", {})

    # 도로명 주소 좌표 우선, 없으면 지번 좌표
    lon = info.get("newLon") or info.get("lon", "")
    lat = info.get("newLat") or info.get("lat", "")

    if not lon or not lat:
        return {"error": f"'{address}' 주소를 찾을 수 없습니다. 더 자세한 주소를 입력해 주세요."}

    return {"lon": lon, "lat": lat}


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
        Route information including distance, duration, and main road names
    """
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            f"{TMAP_BASE_URL}/tmap/routes",
            params={"version": "1"},
            json={
                "startX": start_lon,
                "startY": start_lat,
                "startName": start_name,
                "endX": end_lon,
                "endY": end_lat,
                "endName": end_name,
                "searchOption": 0,
                "totalValue": 2,
                "trafficInfo": "N",
                "mainRoadInfo": "Y",
            },
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "appKey": TMAP_APP_KEY,
            },
        )

    if resp.status_code != 200:
        return f"자동차 경로 API 오류 (HTTP {resp.status_code}): {resp.text[:200]}"

    features = resp.json().get("features", [])
    if not features:
        return "경로를 찾을 수 없습니다."

    props = features[0].get("properties", {})
    total_time_sec = props.get("totalTime", 0)
    total_dist_m = props.get("totalDistance", 0)
    total_fare = props.get("totalFare", 0)

    minutes = total_time_sec // 60
    km = total_dist_m / 1000

    # 주요 도로명 수집 (pointType=rs6)
    main_roads = [
        f["properties"]["name"]
        for f in features
        if f.get("properties", {}).get("pointType") == "rs6" and f["properties"].get("name")
    ]
    road_str = " → ".join(main_roads) if main_roads else "정보 없음"

    return (
        f"출발지: {start_name}\n"
        f"목적지: {end_name}\n"
        f"소요시간: {minutes}분\n"
        f"거리: {km:.1f}km\n"
        f"톨게이트 요금: {total_fare:,}원\n"
        f"주요 경로: {road_str}"
    )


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
    # departure_time format validation: YYYYMMDDHHmm (12 digits)
    if not (departure_time.isdigit() and len(departure_time) == 12):
        return f"출발 시각 형식 오류: '{departure_time}'. 'YYYYMMDDHHmm' 형식으로 입력해 주세요. 예) '202503261800'"

    # TMAP 자동차 경로 API에 gpsTime 파라미터로 출발 시각 전달
    # gpsTime 형식: YYYYMMDDhhmmss (14자리) — 초(ss)를 00으로 채움
    gps_time = departure_time + "00"

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            f"{TMAP_BASE_URL}/tmap/routes",
            params={"version": "1"},
            json={
                "startX": start_lon,
                "startY": start_lat,
                "startName": start_name,
                "endX": end_lon,
                "endY": end_lat,
                "endName": end_name,
                "searchOption": 0,
                "totalValue": 2,
                "trafficInfo": "N",
                "mainRoadInfo": "Y",
                "gpsTime": int(gps_time),
            },
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "appKey": TMAP_APP_KEY,
            },
        )

    if resp.status_code != 200:
        return f"자동차 경로(타임머신) API 오류 (HTTP {resp.status_code}): {resp.text[:200]}"

    features = resp.json().get("features", [])
    if not features:
        return "경로를 찾을 수 없습니다."

    props = features[0].get("properties", {})
    total_time_sec = props.get("totalTime", 0)
    total_dist_m = props.get("totalDistance", 0)
    total_fare = props.get("totalFare", 0)

    minutes = total_time_sec // 60
    km = total_dist_m / 1000

    main_roads = [
        f["properties"]["name"]
        for f in features
        if f.get("properties", {}).get("pointType") == "rs6" and f["properties"].get("name")
    ]
    road_str = " → ".join(main_roads) if main_roads else "정보 없음"

    # departure_time을 사람이 읽기 좋은 형태로 변환
    dt = departure_time  # YYYYMMDDHHmm
    dt_str = f"{dt[0:4]}-{dt[4:6]}-{dt[6:8]} {dt[8:10]}:{dt[10:12]}"

    return (
        f"출발지: {start_name}\n"
        f"목적지: {end_name}\n"
        f"출발 시각: {dt_str}\n"
        f"소요시간: {minutes}분\n"
        f"거리: {km:.1f}km\n"
        f"톨게이트 요금: {total_fare:,}원\n"
        f"주요 경로: {road_str}"
    )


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
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            f"{TMAP_BASE_URL}/transit/routes",
            json={
                "startX": str(start_lon),
                "startY": str(start_lat),
                "endX": str(end_lon),
                "endY": str(end_lat),
                "count": 3,
                "lang": 0,
            },
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "appKey": TMAP_APP_KEY,
            },
        )

    if resp.status_code != 200:
        return f"대중교통 경로 API 오류 (HTTP {resp.status_code}): {resp.text[:200]}"

    itineraries = resp.json().get("metaData", {}).get("plan", {}).get("itineraries", [])
    if not itineraries:
        return "대중교통 경로를 찾을 수 없습니다."

    _MODE_KR = {
        "WALK": "도보",
        "BUS": "버스",
        "SUBWAY": "지하철",
        "EXPRESS BUS": "고속버스",
        "TRAIN": "기차",
        "AIRPLANE": "항공",
        "FERRY": "해운",
    }

    lines = [f"출발지: {start_name}", f"목적지: {end_name}", ""]

    for idx, itin in enumerate(itineraries, 1):
        total_min = itin.get("totalTime", 0) // 60
        fare = itin.get("fare", {}).get("regular", {}).get("totalFare", 0)
        transfers = itin.get("transferCount", 0)

        lines.append(f"[경로 {idx}] 총 {total_min}분 | 요금 {fare:,}원 | 환승 {transfers}회")

        for leg in itin.get("legs", []):
            mode = leg.get("mode", "")
            mode_kr = _MODE_KR.get(mode, mode)
            sec = leg.get("sectionTime", 0)
            dist_m = leg.get("distance", 0)
            route = leg.get("route", "")
            start_stop = leg.get("start", {}).get("name", "")
            end_stop = leg.get("end", {}).get("name", "")

            if mode == "WALK":
                lines.append(f"  도보 {sec // 60}분 ({dist_m}m)")
            else:
                route_str = f" ({route})" if route else ""
                lines.append(f"  {mode_kr}{route_str}: {start_stop} → {end_stop} ({sec // 60}분)")

        lines.append("")

    return "\n".join(lines).rstrip()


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
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            f"{TMAP_BASE_URL}/tmap/routes/pedestrian",
            params={"version": "1"},
            json={
                "startX": str(start_lon),
                "startY": str(start_lat),
                "startName": start_name,
                "endX": str(end_lon),
                "endY": str(end_lat),
                "endName": end_name,
                "searchOption": "0",
            },
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "appKey": TMAP_APP_KEY,
            },
        )

    if resp.status_code != 200:
        return f"도보 경로 API 오류 (HTTP {resp.status_code}): {resp.text[:200]}"

    features = resp.json().get("features", [])
    if not features:
        return "도보 경로를 찾을 수 없습니다."

    props = features[0].get("properties", {})
    total_time_sec = props.get("totalTime", 0)
    total_dist_m = props.get("totalDistance", 0)

    minutes = total_time_sec // 60
    km = total_dist_m / 1000

    # 주요 안내 지점 수집 (pointType=N인 일반 안내점, description 있는 것)
    directions = [
        f["properties"]["description"]
        for f in features
        if f.get("geometry", {}).get("type") == "Point" and f.get("properties", {}).get("description")
    ]

    lines = [
        f"출발지: {start_name}",
        f"목적지: {end_name}",
        f"소요시간: {minutes}분",
        f"거리: {km:.2f}km ({total_dist_m}m)",
    ]
    if directions:
        lines.append("경로 안내:")
        for d in directions[:10]:  # 최대 10개
            lines.append(f"  • {d}")

    return "\n".join(lines)


def main():
    import sys

    if "--stdio" in sys.argv:
        mcp.run(transport="stdio")
        return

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
    app = mcp.http_app(path="/", transport="streamable-http", json_response=True, stateless_http=True)
    app = AcceptHeaderFixMiddleware(app)
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")  # nosec B104


if __name__ == "__main__":
    main()
