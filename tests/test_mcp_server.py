"""End-to-end STDIO JSON-RPC 2.0 tests for MAZELU Heat Exchange Thermal Engineering MCP Server."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "server.py"


def run_rpc_session(messages: list[dict]) -> list[dict]:
    stdin_payload = "\n".join(json.dumps(m) for m in messages) + "\n"
    proc = subprocess.run(
        [sys.executable, str(SERVER)],
        input=stdin_payload,
        text=True,
        capture_output=True,
        timeout=20,
        check=True,
    )
    return [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]


def test_initialize_and_tools_list() -> None:
    resps = run_rpc_session(
        [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "ping"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
        ]
    )
    assert len(resps) == 3
    assert resps[0]["result"]["serverInfo"]["name"] == "mazelu-thermal-engineering-mcp"
    assert resps[1]["result"] == {}
    tool_names = {t["name"] for t in resps[2]["result"]["tools"]}
    assert tool_names == {
        "lookup_five_standard_flange",
        "generate_flange_dxf",
        "audit_coil_quote_weight",
        "calc_flue_gas_acid_dew_point",
        "build_no_drawing_coil_rfq",
    }


def test_all_five_engineering_tools_end_to_end() -> None:
    calls = [
        {
            "jsonrpc": "2.0",
            "id": 10,
            "method": "tools/call",
            "params": {
                "name": "lookup_five_standard_flange",
                "arguments": {"dn_mm": 100, "od_mm": 215, "pcd_mm": 180, "bolt_count": 8, "hole_mm": 18},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 11,
            "method": "tools/call",
            "params": {
                "name": "generate_flange_dxf",
                "arguments": {"dn_mm": 100, "standard": "GOST"},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 12,
            "method": "tools/call",
            "params": {
                "name": "audit_coil_quote_weight",
                "arguments": {
                    "quote_a": {
                        "face_width_mm": 1500, "face_height_mm": 1000, "tube_rows": 4, "tube_pitch_mm": 50,
                        "tube_od_mm": 25, "tube_wall_mm": 2.0, "fin_od_mm": 57, "fin_pitch_mm": 3.2,
                        "fin_thickness_mm": 0.4, "tube_material": "316l", "fin_material": "316l",
                    },
                    "quote_b": {
                        "face_width_mm": 1500, "face_height_mm": 1000, "tube_rows": 3, "tube_pitch_mm": 50,
                        "tube_od_mm": 25, "tube_wall_mm": 1.2, "fin_od_mm": 57, "fin_pitch_mm": 4.2,
                        "fin_thickness_mm": 0.3, "tube_material": "304", "fin_material": "aluminum_fin",
                    },
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 13,
            "method": "tools/call",
            "params": {
                "name": "calc_flue_gas_acid_dew_point",
                "arguments": {"so3_ppmv": 10, "h2o_vol_pct": 8, "min_metal_wall_temp_c": 120},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 14,
            "method": "tools/call",
            "params": {
                "name": "build_no_drawing_coil_rfq",
                "arguments": {
                    "a_casing_length_mm": 1500,
                    "b_casing_height_mm": 1000,
                    "c_casing_depth_mm": 220,
                    "d_connection_center_mm": 820,
                    "tube_od_mm": 15.88,
                    "quantity": 1,
                },
            },
        },
    ]
    resps = run_rpc_session(calls)
    assert len(resps) == 5
    parsed = {r["id"]: json.loads(r["result"]["content"][0]["text"]) for r in resps}

    # 1. DN100 GOST exact match check
    top_flange = parsed[10]["matches"][0]
    assert "GOST" in top_flange["standard"]
    assert top_flange["fit_verdict"] == "EXACT_STANDARD_MATCH"
    assert top_flange["od_mm"] == 215

    # 2. DXF R12 geometry validation
    dxf = parsed[11]["dxf_content"]
    assert "AC1009" in dxf and "EOF" in dxf
    assert dxf.count("\nCIRCLE\n") == 1 + 2 + 8  # nominal bore + OD + PCD + 8 bolt holes

    # 3. Coil bare-core weight downgrade flag
    assert parsed[12]["delta_b_vs_a"]["audit_flag"] == "HIGH_RISK_SPEC_DOWNGRADE"
    assert parsed[12]["quote_a_physics"]["bare_core_total_mass_kg"] > 300

    # 4. Verhoff-Banchero acid dew-point calibration (~135.1 °C)
    assert 134.0 <= parsed[13]["sulfuric_acid_dew_point_c"] <= 136.5
    assert "09CRCUSB_ND_STEEL" in parsed[13]["corrosion_risk_verdict"]

    # 5. MOQ-1 RFQ text
    assert "MOQ 1" in parsed[14]["rfq_ready_text"]
    assert "sales@wxjnhr.com" in parsed[14]["rfq_ready_text"]


def test_server_manifest_and_dockerfile_mcp_registry_compliance() -> None:
    manifest = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    assert manifest["$schema"] == "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
    assert manifest["name"] == "io.github.ltt2003m-hash/thermal-engineering-mcp"
    assert 1 <= len(manifest["description"]) <= 100
    assert manifest["websiteUrl"] == "https://www.wxjnhr.com/en/"
    assert manifest["repository"]["source"] == "github"
    assert manifest["repository"]["url"] == "https://github.com/ltt2003m-hash/thermal-engineering-mcp"
    for forbidden_key in ("publisher", "runtime", "tools", "license", "homepage"):
        assert forbidden_key not in manifest
    oci_pkgs = [p for p in manifest.get("packages", []) if p.get("registryType") == "oci"]
    assert len(oci_pkgs) == 1
    assert oci_pkgs[0]["identifier"] == "ghcr.io/ltt2003m-hash/thermal-engineering-mcp:1.0.0"
    assert oci_pkgs[0]["transport"] == {"type": "stdio"}
    assert "version" not in oci_pkgs[0]

    dockerfile_text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert 'LABEL io.modelcontextprotocol.server.name="io.github.ltt2003m-hash/thermal-engineering-mcp"' in dockerfile_text
