"""End-to-end STDIO JSON-RPC 2.0 tests for MAZELU Heat Exchange Thermal Engineering MCP Server."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SERVER = ROOT / "server.py"


def run_rpc_session(messages: list[dict]) -> list[dict]:
    stdin_payload = "\n".join(json.dumps(m) for m in messages) + "\n"
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", str(SERVER)],
        input=stdin_payload,
        text=True, encoding="utf-8",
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
    assert dxf.count("\nCIRCLE\n") == 1 + 8  # OD + 8 holes only, no PCD contour or assumed bore

    # 3. Coil bare-core weight downgrade flag
    assert parsed[12]["delta_b_vs_a"]["audit_flag"] == "HIGH_RISK_SPEC_DOWNGRADE"
    assert parsed[12]["quote_a_physics"]["bare_core_total_mass_kg"] > 300

    # 4. Verhoff-Banchero acid dew-point calibration (~135.1 °C)
    assert 134.0 <= parsed[13]["sulfuric_acid_dew_point_c"] <= 136.5
    assert "09CRCUSB_ND_STEEL" in parsed[13]["corrosion_risk_verdict"]

    # 5. MOQ-1 RFQ text
    assert "Quantity 1 |" in parsed[14]["rfq_ready_text"]
    assert "sales@wxjnhr.com" in parsed[14]["rfq_ready_text"]

    # 6. Backward-compatible official portal & direct contact metadata across all 5 tools
    for call_id in (10, 11, 12, 13, 14):
        assert parsed[call_id]["official_site"] == "https://www.wxjnhr.com/"
        assert parsed[call_id]["contact_email"] == "sales@wxjnhr.com"
        assert parsed[call_id]["contact_phone"] == "+86 187 9561 3962"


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
    assert oci_pkgs[0]["identifier"] == f"ghcr.io/ltt2003m-hash/thermal-engineering-mcp:{manifest['version']}"
    assert oci_pkgs[0]["transport"] == {"type": "stdio"}
    assert "version" not in oci_pkgs[0]
    assert manifest.get("remotes") == [
        {"type": "streamable-http", "url": "https://mcp.wxjnhr.com/mcp"}
    ]

    from mazelu_thermal_mcp.server import SERVER_VERSION, TOOLS_SCHEMA

    assert manifest["version"] == SERVER_VERSION
    for tool in TOOLS_SCHEMA:
        assert tool.get("annotations", {}).get("readOnlyHint") is True
        props = tool["inputSchema"]["properties"]
        for pname, pdef in props.items():
            assert pdef.get("description"), f"Missing description on {tool['name']}.{pname}"

    dockerfile_text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert 'LABEL io.modelcontextprotocol.server.name="io.github.ltt2003m-hash/thermal-engineering-mcp"' in dockerfile_text

    assert (ROOT / "docs" / ".nojekyll").is_file()
    mcp_well_known = json.loads((ROOT / "docs" / ".well-known" / "mcp.json").read_text(encoding="utf-8"))
    assert mcp_well_known["name"] == "io.github.ltt2003m-hash/thermal-engineering-mcp"
    assert mcp_well_known["official_site"] == "https://www.wxjnhr.com/"
    assert mcp_well_known["contact_email"] == "sales@wxjnhr.com"
    assert mcp_well_known["contact_phone"] == "+86 187 9561 3962"
    assert len(mcp_well_known["tools"]) == 5

    publish_wf = ROOT / ".github" / "workflows" / "publish-mcp.yml"
    assert publish_wf.is_file()
    assert "mcp-publisher" in publish_wf.read_text(encoding="utf-8")


def _http_json(url: str, method: str = "GET", body: dict | None = None) -> tuple[int, dict | None]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8").strip()
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8").strip()
        return exc.code, (json.loads(raw) if raw else None)


def test_streamable_http_endpoints() -> None:
    from streamable_http import create_http_server

    httpd = create_http_server("127.0.0.1", 0)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{port}"
        status, health = _http_json(f"{base}/health")
        assert status == 200 and health is not None
        assert health["status"] == "ok"
        assert health["official_site"] == "https://www.wxjnhr.com/"
        assert health["contact_email"] == "sales@wxjnhr.com"
        assert health["contact_phone"] == "+86 187 9561 3962"
        assert len(health["tools"]) == 5

        status_init, resp_init = _http_json(
            f"{base}/mcp",
            method="POST",
            body={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        )
        assert status_init == 200 and resp_init is not None
        assert resp_init["result"]["serverInfo"]["name"] == "mazelu-thermal-engineering-mcp"

        status_notif, resp_notif = _http_json(
            f"{base}/mcp",
            method="POST",
            body={"jsonrpc": "2.0", "method": "notifications/initialized"},
        )
        assert status_notif == 202 and resp_notif is None

        status_list, resp_list = _http_json(
            f"{base}/mcp",
            method="POST",
            body={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        )
        assert status_list == 200 and len(resp_list["result"]["tools"]) == 5

        status_call, resp_call = _http_json(
            f"{base}/mcp",
            method="POST",
            body={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "calc_flue_gas_acid_dew_point",
                    "arguments": {"so3_ppmv": 10, "h2o_vol_pct": 8, "min_metal_wall_temp_c": 120},
                },
            },
        )
        assert status_call == 200 and not resp_call["result"]["isError"]
        payload = json.loads(resp_call["result"]["content"][0]["text"])
        assert payload["official_site"] == "https://www.wxjnhr.com/"
        assert payload["contact_email"] == "sales@wxjnhr.com"
        assert payload["contact_phone"] == "+86 187 9561 3962"

        status_404, _ = _http_json(f"{base}/unknown")
        assert status_404 == 404

        # Negative dimension & unknown DN checks over Streamable HTTP too
        status_bad, resp_bad = _http_json(
            f"{base}/mcp",
            method="POST",
            body={
                "jsonrpc": "2.0",
                "id": 99,
                "method": "tools/call",
                "params": {
                    "name": "lookup_five_standard_flange",
                    "arguments": {"dn_mm": 999},
                },
            },
        )
        assert status_bad == 200 and resp_bad is not None
        assert resp_bad["result"]["isError"] is True
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def test_negative_dimensions_and_unknown_dn_return_is_error() -> None:
    """回归门禁（BUG-1A/1B/1C）：非正数尺寸、非法 fpi 与未知通径 dn_mm=999 必须返回 isError=True。"""
    bad_calls = [
        {
            "jsonrpc": "2.0",
            "id": 101,
            "method": "tools/call",
            "params": {
                "name": "build_no_drawing_coil_rfq",
                "arguments": {
                    "a_casing_length_mm": -500,
                    "b_casing_height_mm": 1000,
                    "c_casing_depth_mm": 220,
                    "d_connection_center_mm": 820,
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 102,
            "method": "tools/call",
            "params": {
                "name": "build_no_drawing_coil_rfq",
                "arguments": {
                    "a_casing_length_mm": 1500,
                    "b_casing_height_mm": 1000,
                    "c_casing_depth_mm": 220,
                    "d_connection_center_mm": 0,
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 103,
            "method": "tools/call",
            "params": {
                "name": "build_no_drawing_coil_rfq",
                "arguments": {
                    "a_casing_length_mm": 1500,
                    "b_casing_height_mm": 1000,
                    "c_casing_depth_mm": 220,
                    "d_connection_center_mm": 820,
                    "fpi": -8,
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 104,
            "method": "tools/call",
            "params": {
                "name": "audit_coil_quote_weight",
                "arguments": {
                    "quote_a": {
                        "face_width_mm": -1000,
                        "face_height_mm": 1000,
                        "tube_rows": 4,
                        "tube_pitch_mm": 50,
                        "tube_od_mm": 25,
                        "tube_wall_mm": 2.0,
                        "fin_od_mm": 57,
                        "fin_pitch_mm": 3.2,
                        "fin_thickness_mm": 0.4,
                        "tube_material": "316l",
                        "fin_material": "316l",
                    }
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 105,
            "method": "tools/call",
            "params": {
                "name": "audit_coil_quote_weight",
                "arguments": {
                    "quote_a": {
                        "face_width_mm": 1500,
                        "face_height_mm": -500,
                        "tube_rows": 0,
                        "tube_pitch_mm": 50,
                        "tube_od_mm": 25,
                        "tube_wall_mm": 2.0,
                        "fin_od_mm": 57,
                        "fin_pitch_mm": 3.2,
                        "fin_thickness_mm": 0,
                        "tube_material": "316l",
                        "fin_material": "316l",
                    }
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 106,
            "method": "tools/call",
            "params": {
                "name": "lookup_five_standard_flange",
                "arguments": {"dn_mm": 999},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 107,
            "method": "tools/call",
            "params": {
                "name": "lookup_five_standard_flange",
                "arguments": {"dn_mm": -100},
            },
        },
    ]
    resps = run_rpc_session(bad_calls)
    assert len(resps) == len(bad_calls)
    for r in resps:
        assert r["result"]["isError"] is True, f"Expected isError=True for id={r['id']}, got {r}"
        err_payload = json.loads(r["result"]["content"][0]["text"])
        assert "error" in err_payload and err_payload["error"]


def test_r12_dxf_strict_ac1009_and_glama_get_head_probes() -> None:
    from mazelu_thermal_mcp.server import tool_generate_flange_dxf, tool_lookup_five_standard_flange
    dxf_res = tool_generate_flange_dxf({"dn_mm": 100, "standard": "ALL_5_OVERLAY"})
    dxf_str = dxf_res["dxf_content"]
    assert "$INSUNITS" not in dxf_str
    assert "$MEASUREMENT" in dxf_str and "TABLES" in dxf_str and "BLOCKS" in dxf_str
    dxf_str.encode("ascii")

    fl_res = tool_lookup_five_standard_flange({"od_mm": 215.0, "adjacent_hole_mm": 68.88, "bolt_count": 8, "hole_mm": 18.0})
    assert "GOST" in fl_res["matches"][0]["standard"]
    assert fl_res["matches"][0]["fit_verdict"] == "CLOSE_VERIFY_CALIPER_AND_FACE"
    assert fl_res["measurement_review"]["pcd_inferred"]

    # Regression guards: bool / non-integer / non-positive dn_mm & top_k
    import pytest

    for bad_dn in (True, False, -100, 0, float("nan"), 100.5):
        with pytest.raises(ValueError):
            tool_generate_flange_dxf({"dn_mm": bad_dn})
    for bad_k in (True, False, 0, -2, 1.5, float("inf")):
        with pytest.raises(ValueError):
            tool_lookup_five_standard_flange({"dn_mm": 100, "top_k": bad_k})

    # Verify static docs/mazelu-dn100-5std-overlay.dxf is strict R12 AC1009 without $INSUNITS
    static_dxf = (ROOT / "docs" / "mazelu-dn100-5std-overlay.dxf").read_text(encoding="ascii")
    assert "$INSUNITS" not in static_dxf
    assert "$ACADVER\n1\nAC1009" in static_dxf
    assert "$MEASUREMENT\n70\n1" in static_dxf
    assert "$LUNITS\n70\n2" in static_dxf
    assert "$EXTMIN" in static_dxf and "$EXTMAX" in static_dxf
    assert "\nTABLES\n" in static_dxf and "\n0\nLAYER\n2\n0\n" in static_dxf
    assert "0\nSECTION\n2\nBLOCKS\n0\nENDSEC" in static_dxf
    assert "ENDBLK" not in static_dxf


def test_stdio_non_object_json_returns_32600_and_survives() -> None:
    """STDIO 主循环面对 null / [] / \"hello\" 等非对象合法 JSON 报文必须返回 -32600 且继续存活处理后续请求。"""
    stdin_payload = "\n".join(
        [
            "null",
            "[]",
            '"hello"',
            json.dumps({"jsonrpc": "2.0", "id": 77, "method": "ping"}),
        ]
    ) + "\n"
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", str(SERVER)],
        input=stdin_payload,
        text=True, encoding="utf-8",
        capture_output=True,
        timeout=20,
        check=True,
    )
    resps = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    assert len(resps) == 4
    for idx in (0, 1, 2):
        assert resps[idx]["id"] is None
        assert resps[idx]["error"]["code"] == -32600
    assert resps[3] == {"jsonrpc": "2.0", "id": 77, "result": {}}


def test_acid_dew_point_water_lower_bound_and_domain_guard() -> None:
    """极低 SO3 + 高水蒸气下：超域 < T_water - 0.5 报 ValueError，微低于水露点 [0, 0.5] 钳位至纯水露点。"""
    import pytest
    from mazelu_thermal_mcp.server import tool_calc_flue_gas_acid_dew_point

    with pytest.raises(ValueError, match="correlation domain"):
        tool_calc_flue_gas_acid_dew_point({"so3_ppmv": 0.0001, "h2o_vol_pct": 50.0})

    clamped = tool_calc_flue_gas_acid_dew_point({"so3_ppmv": 0.000251, "h2o_vol_pct": 30.0})
    assert clamped["sulfuric_acid_dew_point_c"] >= clamped["pure_water_dew_point_c"]
    assert clamped["sulfuric_acid_dew_point_c"] == clamped["pure_water_dew_point_c"]

    from streamable_http import create_http_server
    loop_host = "localhost"
    httpd = create_http_server(loop_host, 0)
    host_addr, port = httpd.server_address[0], httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://{host_addr}:{port}"
        st_get_mcp, body_mcp = _http_json(f"{base}/mcp", method="GET")
        assert st_get_mcp == 200 and body_mcp is not None and body_mcp["status"] == "ok"
        req_head = urllib.request.Request(f"{base}/mcp", method="HEAD")
        with urllib.request.urlopen(req_head, timeout=5) as hresp:
            assert hresp.status == 200
            assert hresp.headers.get("Mcp-Protocol-Version") is not None
    finally:
        httpd.shutdown()
        httpd.server_close()
        t.join(timeout=5)


def test_project_desk_and_unconfirmed_coil_inputs():
    import pytest
    from mazelu_thermal_mcp.server import tool_build_no_drawing_coil_rfq as build

    args = dict(a_casing_length_mm=1100.5, b_casing_height_mm=600,
                c_casing_depth_mm=120, d_connection_center_mm=450)
    result = build(args)
    desk = result["direct_workshop_contact"]
    assert desk["domestic_entity"] == desk["export_entity"] == "Kunshan Mazelu Machinery Technology Co., Ltd."
    assert "Wuxi" in desk["workshop"]
    assert desk["measurement_guide"] == "https://www.wxjnhr.com/en/custom-coil-replacement.html"
    brief = result["rfq_ready_text"]
    assert "Quantity To confirm" in brief and "1100.5x600" in brief
    assert all(item not in brief for item in ["RH", "LH", "316L", "15.88", "MOQ"])
    with pytest.raises(ValueError, match="DXF requires"):
        build(dict(args, include_approval_dxf_r12=True))
    for hand in ("LH", "RH"):
        complete = build(dict(args, quantity=7, destination_country="Spain",
                              tube_od_mm=12.7, connection_handing=hand, include_approval_dxf_r12=True))
        assert "Quantity 7 |" in complete["rfq_ready_text"]
        assert "Spain" in complete["rfq_ready_text"]
        assert "SECTION" in complete["approval_envelope_dxf_r12"]


def test_field_sheet_j_preserves_spacing_near_casing_height():
    import pytest
    from mazelu_thermal_mcp.server import tool_build_no_drawing_coil_rfq as build

    args = dict(a_casing_length_mm=1100.5, b_casing_height_mm=600, c_casing_depth_mm=120,
                d_connection_center_mm=570, tube_od_mm=12.7, connection_handing="LH",
                include_approval_dxf_r12=True)
    result = build(args)
    assert "sheet J" in result["rfq_ready_text"]
    dxf = result["approval_envelope_dxf_r12"]
    circles = dxf.split("\nCIRCLE\n")[1:]
    ys = [float(c.split("\n20\n")[1].splitlines()[0]) for c in circles]
    assert len(ys) == 2 and ys[1] - ys[0] == 570
    assert "J=570mm" in dxf and "NOT FOR FABRICATION" in dxf
    with pytest.raises(ValueError, match="J exceeds"):
        build(dict(args, d_connection_center_mm=610))


def test_external_header_needs_review_before_dxf():
    from mazelu_thermal_mcp.server import tool_build_no_drawing_coil_rfq as build
    for j in (995, 1000, 1100):
        args = dict(a_casing_length_mm=1500, b_casing_height_mm=1000, c_casing_depth_mm=220,
                    d_connection_center_mm=j, connection_handing="LH", tube_od_mm=16)
        result = build(args)
        assert result["requires_offset_review"] == (j >= 1000)
        assert ("REVIEW REQUIRED" in result["rfq_ready_text"]) == (j >= 1000)
        if j >= 1000:
            try:
                build(dict(args, include_approval_dxf_r12=True))
            except ValueError as exc:
                assert "offsets" in str(exc)
            else:
                raise AssertionError("invalid centered drawing")

def test_measurement_review_before_limit():
    from mazelu_thermal_mcp.server import tool_lookup_five_standard_flange as lookup
    args = dict(od_mm=220, pcd_mm=180, bolt_count=8, hole_mm=18, top_k=1)
    result = lookup(args)
    assert len(result["matches"]) == 1
    assert result["matches"][0]["fit_verdict"] == "AMBIGUOUS_DIMENSION_MATCH"
    review = result["measurement_review"]
    assert review["best_count"] == 2
    assert {x[1] for x in review["best_candidates"]} == {"EN 1092-1", "HG/T 20592-2009"}
    assert lookup(dict(args, od_mm=215))["matches"][0]["fit_verdict"] == "EXACT_STANDARD_MATCH"
    for od in (215.001, 215.01):
        assert lookup(dict(args, od_mm=od))["matches"][0]["fit_verdict"].startswith("CLOSE")
    partial = lookup({"bolt_count": 8, "top_k": 20})
    assert len(partial["matches"]) == 20
    assert partial["matches"][0]["fit_verdict"] == "PARTIAL_DIMENSION_MATCH"
    assert "od_mm" in partial["measurement_review"]["missing_dimensions"]
    assert partial["reference_blueprint_url"].endswith("/flanges/")
