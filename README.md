# lets-go-out-mcp

An MCP server for route navigation using TMAP API — driving, transit, and pedestrian directions available from Claude.ai via natural language.

## Supported Tools

- [ ] `get_driving_route` — 자동차 경로 안내 (출발지, 목적지)
- [ ] `get_driving_route_timemachine` — 타임머신 자동차 경로 안내 (출발 일시 지정)
- [ ] `get_transit_route` — 대중교통 경로 안내
- [ ] `get_pedestrian_route` — 보행자 경로 안내

## Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- A [TMAP API key](https://developers.tmap.co.kr/) (`TMAP_APP_KEY`)
- An MCP-compatible client (Claude.ai, Continue.dev, etc.)

## Quick Start

1. Clone this repository locally.

    ```bash
    git clone [REPOSITORY_URL]
    cd lets-go-out-mcp
    ```

1. Copy `.env.example` to `.env` and fill in your TMAP API key.

    ```bash
    cp .env.example .env
    # edit .env and set TMAP_APP_KEY
    ```

1. Install dependencies.

    ```bash
    uv sync
    ```

1. Run the server.

    ```bash
    uv run lets-go-out-mcp
    ```

The server starts on `http://0.0.0.0:8000/mcp` using the Streamable HTTP transport.

## Connect with Clients

| Client | Transport | Guide |
|--------|-----------|-------|
| Claude (web) | HTTP | [docs/setup-cloudflare.md](docs/setup-cloudflare.md) |

## License

Mozilla Public License 2.0. See [LICENSE](LICENSE) for full text.
