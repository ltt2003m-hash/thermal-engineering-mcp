FROM python:3.12-slim

LABEL org.opencontainers.image.source="https://github.com/ltt2003m-hash/thermal-engineering-mcp"
LABEL org.opencontainers.image.description="MAZELU Heat Exchange Thermal Engineering MCP Server (STDIO)"
LABEL org.opencontainers.image.licenses="MIT"
LABEL io.modelcontextprotocol.server.name="io.github.ltt2003m-hash/thermal-engineering-mcp"

WORKDIR /app
COPY server.py streamable_http.py server.json glama.json pyproject.toml CITATION.cff LICENSE README.md ./
COPY mazelu_thermal_mcp ./mazelu_thermal_mcp
COPY data ./data
ENTRYPOINT ["python3", "server.py"]
