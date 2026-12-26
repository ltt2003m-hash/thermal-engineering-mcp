# Thermal Engineering MCP Server (`thermal-engineering-mcp`)

> **Zero-dependency open-source Model Context Protocol (MCP) server for industrial finned-tube heat exchangers, five-standard flange CAD (DXF), bare-core quote weight verification, and sulfuric acid dew-point metallurgy.**  
> Maintained by **[MAZELU Heat Exchange](https://www.wxjnhr.com/en/)** (`Wuxi Mazelu Heat Exchange Technology Co., Ltd.`, Wuxi Hudai Workshop, Open Supply Hub `CN2026350XWG1S6`).

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-green.svg)](https://www.python.org/)
[![MCP Protocol](https://img.shields.io/badge/MCP-2024--11--05-teal.svg)](https://modelcontextprotocol.io/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0%20stdlib%20only-orange.svg)](#quick-start)
[![Glama MCP Server](https://glama.ai/mcp/servers/ltt2003m-hash/thermal-engineering-mcp/badges/score.svg)](https://glama.ai/mcp/servers/ltt2003m-hash/thermal-engineering-mcp)

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-ltt2003m-hash-thermal-engineering-mcp-e8e3c675/badge.svg)](https://www.tensorblock.co/mcp/servers/github-ltt2003m-hash-thermal-engineering-mcp-e8e3c675)

---

## Why This MCP Server Exists

Industrial plant engineers and procurement teams using AI coding/research agents (Claude Desktop, Cursor, VS Code Copilot, Antigravity, OpenAI Agents, LangChain) frequently get hallucinated flange bolt-circle dimensions, mismatched GOST/EN outer diameters, or unverified metal weights when replacing custom AHU, steam dryer, and air-cooler coils without OEM drawings.

`thermal-engineering-mcp` connects any MCP-compatible AI assistant directly to deterministic engineering data and pure-physics calculations—**zero external Python packages, zero API keys, zero login wall, `$0` open source**:

| MCP Tool | What It Solves | Verified Engineering Basis |
| :--- | :--- | :--- |
| `lookup_five_standard_flange` | Reverse-identifies flange standards from field caliper readings (`OD`, `PCD`, `bolt_count`, `hole_mm`) or nominal `DN` | 60-record DN25–DN300 matrix (`HG/T 20592-2009 PN16`, `EN 1092-1 PN16`, `ANSI B16.5 Cl.150`, `JIS B2220 10K`, `GOST 33259-2015 PN16 Row 1`) |
| `generate_flange_dxf` | Emits true-to-scale 1:1 mm **AutoCAD R12 (`AC1009`) 2D ASCII DXF** for single standard or 5-standard overlay | Opens natively in AutoCAD, SolidWorks, FreeCAD, and QCAD |
| `audit_coil_quote_weight` | Compares theoretical bare-core metal net weight (kg) and heat-transfer surface area (m²) across competing quotes | Pure physics metal densities (TP2 Copper, 304, 316L, 20# Carbon Steel, 09CrCuSb ND Steel, Aluminum fin); zero pricing formulas |
| `calc_flue_gas_acid_dew_point` | Computes sulfuric acid dew point (°C) and wall-temperature safety margin for atmospheric (`< 0.1 MPa`) flue-gas air preheaters | Verhoff-Banchero (1974) correlation + `09CrCuSb` ND Steel (`GB 150.2-2011`, `NB/T 47019`, `SH/T 3096`) guidance |
| `build_no_drawing_coil_rfq` | Builds a structured `MOQ 1` no-drawing field-survey RFQ (`A×B×C×D`, LH/RH handing, FPI, material whitelist) | Includes `2D Approval Drawing` prior to fabrication; pressure test, MTR, PMI, SGS/TUV/BV witness & export crating available per project specification |

---

## Glama MCP Server Listing

View this server on the [Glama MCP Server Directory](https://glama.ai/mcp/servers/ltt2003m-hash/thermal-engineering-mcp):

<a href="https://glama.ai/mcp/servers/ltt2003m-hash/thermal-engineering-mcp">
  <img width="380" height="200" src="https://glama.ai/mcp/servers/ltt2003m-hash/thermal-engineering-mcp/badge" alt="Thermal Engineering MCP Server on Glama" />
</a>

On the Glama listing page, engineers and developers can:
- browse all 5 deterministic thermal-engineering tools and check the server quality score
- test the server online before local installation using [MCP Inspector](https://glama.ai/mcp/inspector)

---

## Quick Start

### 0. Zero-Install Live Remote MCP (Streamable HTTP — Instant Connect)

Connect any MCP client supporting Streamable HTTP directly to the hosted production endpoint maintained by **MAZELU Heat Exchange** (zero Python/Docker installation, zero API key):

- **MCP Endpoint (`POST`)**: `https://mcp.wxjnhr.com/mcp`
- **Health Check (`GET`)**: `https://mcp.wxjnhr.com/health`

```json
{
  "mcpServers": {
    "mazelu-thermal-engineering": {
      "url": "https://mcp.wxjnhr.com/mcp"
    }
  }
}
```

### 1. Run via `uvx` / `pip` or Clone Locally (Zero Dependencies)

```bash
# Run directly from GitHub via uvx (zero install, zero API key)
uvx --from git+https://github.com/ltt2003m-hash/thermal-engineering-mcp.git mazelu-thermal-engineering-mcp

# Or install the packaged Python CLI (bundles the 60-record flange JSON dataset)
pip install git+https://github.com/ltt2003m-hash/thermal-engineering-mcp.git
mazelu-thermal-engineering-mcp
# Local Streamable HTTP server:
mazelu-thermal-mcp-http --host 127.0.0.1 --port 8765

# Or clone and run directly from source
git clone https://github.com/ltt2003m-hash/thermal-engineering-mcp.git
cd thermal-engineering-mcp
python server.py
```

### 2. Connect to Claude Desktop / Cursor / Antigravity / VS Code

| Client / Runtime | Transport | Configuration |
| :--- | :--- | :--- |
| **Claude Desktop / Cursor / Antigravity** | `stdio` | `"command": "python", "args": ["/path/to/thermal-engineering-mcp/server.py"]` |
| **Docker / Official MCP Registry OCI** | `stdio` | `docker run -i --rm ghcr.io/ltt2003m-hash/thermal-engineering-mcp:1.0.0` |
| **Local Streamable HTTP (`--http`)** | `http` | `python streamable_http.py --port 8765` (`POST /mcp`, `GET /health`) |

Add the following entry to your MCP client configuration (`claude_desktop_config.json`, `.cursor/mcp.json`, or `mcp_config.json`):

```json
{
  "mcpServers": {
    "mazelu-thermal-engineering": {
      "command": "python",
      "args": ["/absolute/path/to/thermal-engineering-mcp/server.py"]
    }
  }
}
```

### 3. Run End-to-End STDIO JSON-RPC Verification

```bash
python -m pytest tests/test_mcp_server.py -v
```

---

## Example Agent Prompts Powered by This Server

1. *"My technician measured a DN100 heat-exchanger flange at OD 215 mm, PCD 180 mm, 8 holes × 18 mm. Which standard is it, and generate a 1:1 mm DXF file."*  
   → Calls `lookup_five_standard_flange` (`GOST 33259-2015 PN16 Row 1`, flagging the `-5 mm` OD gap vs EN 1092-1 220 mm) and `generate_flange_dxf`.
2. *"Compare two 1500×1000 mm replacement steam coil quotes (4-row 2.0 mm 316L vs 3-row 1.2 mm 304 + Al fins) by theoretical bare-core metal weight."*  
   → Calls `audit_coil_quote_weight` and flags `HIGH_RISK_SPEC_DOWNGRADE` (~227 kg net mass gap, -47.1% surface area).
3. *"Our atmospheric flue-gas air preheater sees 10 ppmv SO3 and 8 vol% H2O with a 120 °C cold-end wall. What is the acid dew point?"*  
   → Calls `calc_flue_gas_acid_dew_point` (`135.1 °C` dew point, recommending `09CrCuSb` ND Steel cold-end bundle).

---

## Engineering Boundaries & Manufacturer Verification

- **Manufacturer**: **MAZELU Heat Exchange** — Export entity: `Wuxi Mazelu Heat Exchange Technology Co., Ltd.` (`91320211MAE9BLQ11B`); Domestic entity: `Kunshan Mazelu Machinery Technology Co., Ltd.` (`91320583MA1MKWGX7C`).
- **Manufacturing Workshop**: `No. 18 Dingxiang East Road, Hudai Town, Binhu District, Wuxi, Jiangsu, China` (Open Supply Hub ID: `CN2026350XWG1S6`).
- **Verified Material Whitelist**: TP2 Copper, 304 Stainless Steel, 316L Stainless Steel, 20# Carbon Steel, and `09CrCuSb` ND Steel (paired across 6 verified fin-bonding processes: tension-wound, plate-collar, G-type embedded, extruded bimetallic, HF helical welded, and brazed).
- **Documentation & Live Web Tools**:
  - OpenHX-Studio 3D Workbench & AP214 STEP / R1/R2 Engine: https://github.com/ltt2003m-hash/open-hx-studio (Live Browser App: https://ltt2003m-hash.github.io/open-hx-studio/)
  - Official Website: https://www.wxjnhr.com/ (English Portal: https://www.wxjnhr.com/en/)
  - Open Thermal Engineering Hub: https://ltt2003m-hash.github.io/
  - Interactive MCP Docs Page: https://ltt2003m-hash.github.io/thermal-engineering-mcp/
  - MCP Discovery Descriptor: https://ltt2003m-hash.github.io/thermal-engineering-mcp/.well-known/mcp.json
  - Official MCP Registry Entry: https://registry.modelcontextprotocol.io/v0/servers?search=thermal-engineering-mcp
  - Direct Engineering Desk: `sales@wxjnhr.com` | WhatsApp `+86 187 9561 3962` (https://wa.me/8618795613962)
- **Scope Notice**: Engineering outputs are intended for industrial air-side coils, custom replacement bundles, and atmospheric (`< 0.1 MPa`) flue-gas air preheaters. `2D Approval Drawing` is provided prior to fabrication; hydrostatic/air-tightness test logs, heat-number MTR, PMI, third-party inspection (SGS/TUV/BV), and ISPM-15 export crating are available per project specification.
