"""Backward-compatible root entrypoint forwarding to mazelu_thermal_mcp.server."""

from mazelu_thermal_mcp.server import *  # noqa: F401, F403
from mazelu_thermal_mcp.server import main

if __name__ == "__main__":
    main()
