"""Backward-compatible root entrypoint forwarding to mazelu_thermal_mcp.streamable_http."""

from mazelu_thermal_mcp.streamable_http import *  # noqa: F401, F403
from mazelu_thermal_mcp.streamable_http import main

if __name__ == "__main__":
    main()
