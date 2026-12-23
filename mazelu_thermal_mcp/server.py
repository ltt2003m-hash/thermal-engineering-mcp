"""MAZELU Heat Exchange — Open-Source Thermal Engineering MCP Server (STDIO JSON-RPC 2.0).

Zero external dependencies (Python 3.9+ stdlib only).
Provides five deterministic industrial heat-exchanger engineering tools for AI agents
(Claude Desktop, Cursor, VS Code, Antigravity, LangChain, OpenAI Agents):
  1. lookup_five_standard_flange  — 60-record DN25–DN300 HG/EN/ANSI/JIS/GOST caliper matcher
  2. generate_flange_dxf          — True-to-scale AutoCAD R12 (AC1009) 2D DXF blueprint generator
  3. audit_coil_quote_weight      — Pure physical bare-core metal weight & surface-area auditor
  4. calc_flue_gas_acid_dew_point — Verhoff-Banchero sulfuric acid dew-point & 09CrCuSb ND steel check
  5. build_no_drawing_coil_rfq    — Structured MOQ-1 no-drawing field-survey coil RFQ builder

Maintained by MAZELU Heat Exchange (Wuxi Mazelu Heat Exchange Technology Co., Ltd.)
Workshop: No. 18 Dingxiang East Road, Hudai Town, Binhu District, Wuxi, Jiangsu, China
Official Site: https://www.wxjnhr.com/en/ | Email: sales@wxjnhr.com | WhatsApp: +86 187 9561 3962
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

SERVER_NAME = "mazelu-thermal-engineering-mcp"
SERVER_VERSION = "1.0.3"
PROTOCOL_VERSION = "2024-11-05"

BRAND_EN = "MAZELU Heat Exchange"
OFFICIAL_PORTAL_ROOT = "https://www.wxjnhr.com/"
OFFICIAL_SITE = "https://www.wxjnhr.com/en/"
CONTACT_EMAIL = "sales@wxjnhr.com"
CONTACT_PHONE = "+86 187 9561 3962"
WORKSHOP_ADDR = "No. 18 Dingxiang East Road, Hudai Town, Binhu District, Wuxi, Jiangsu, China"
OS_HUB_ID = "CN2026350XWG1S6"


def _contact_metadata() -> Dict[str, str]:
    """返回统一向后兼容的品牌官网与工程直联附加字段。"""
    return {
        "official_site": OFFICIAL_PORTAL_ROOT,
        "contact_email": CONTACT_EMAIL,
        "contact_phone": CONTACT_PHONE,
    }


def _parse_positive_number(val: Any, field_name: str) -> float:
    """严格校验输入字段为有限正数 (> 0)，拒绝布尔值、空值、NaN/Inf 与非正数。"""
    if val is None or val == "" or isinstance(val, bool):
        raise ValueError(f"{field_name} is required and must be a finite number > 0 (got {val!r}).")
    try:
        num = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a valid number > 0 (got {val!r}).") from exc
    if not math.isfinite(num) or num <= 0.0:
        raise ValueError(f"{field_name} must be a finite number > 0 (got {val!r}).")
    return num

# 严格白名单五种工业常用金属密度（kg/m^3）与工程上限温度参考（°C）
WHITELIST_MATERIALS: Dict[str, Dict[str, Any]] = {
    "copper": {
        "label": "TP2 Red Copper (紫铜)",
        "density_kg_m3": 8960.0,
        "k_w_mk": 390.0,
        "notes": "High thermal conductivity for clean-air HVAC chilled-water/DX coils and steam coils within copper limits.",
    },
    "304": {
        "label": "304 Stainless Steel (304不锈钢)",
        "density_kg_m3": 7930.0,
        "k_w_mk": 16.2,
        "notes": "General corrosion-resistant steam and hot-water coils; avoid coastal high-chloride or sulfuric acid dew-point condensation.",
    },
    "316l": {
        "label": "316L Stainless Steel (316L不锈钢)",
        "density_kg_m3": 7980.0,
        "k_w_mk": 16.3,
        "notes": "Preferred for coastal salt-mist AHU coils, food/pharma washdown, and chloride-bearing cooling water.",
    },
    "20_carbon_steel": {
        "label": "20# Carbon Steel Seamless (20#碳钢无缝管)",
        "density_kg_m3": 7850.0,
        "k_w_mk": 50.0,
        "notes": "Standard industrial dry steam air heaters and high-temperature air coolers (typically with aluminum or steel fins).",
    },
    "09crcusb_nd": {
        "label": "09CrCuSb ND Steel (09CrCuSb耐硫酸露点钢)",
        "density_kg_m3": 7850.0,
        "k_w_mk": 46.0,
        "notes": "Atmospheric (<0.1 MPa) sulfur-bearing flue-gas air preheater cold-end replacement bundles (GB 150.2-2011 / NB/T 47019 / SH/T 3096 raw tube standards).",
    },
    "aluminum_fin": {
        "label": "Aluminum Fin Strip (铝翅片)",
        "density_kg_m3": 2700.0,
        "k_w_mk": 205.0,
        "notes": "Fin strip material paired with copper, carbon steel, or stainless steel base tubes (wound, plate-collar, or extruded bimetallic).",
    },
}

DATA_FILE = Path(__file__).resolve().parent / "data" / "global_flange_dimensions_dn25_dn300_5std.json"


def load_flange_records() -> List[Dict[str, Any]]:
    """加载精校后的 60 组 DN25–DN300 五国法兰尺寸基线数据。"""
    payload = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    if isinstance(payload, dict) and "records" in payload:
        return payload["records"]
    if isinstance(payload, list):
        return payload
    raise ValueError("Unexpected flange JSON schema")


def tool_lookup_five_standard_flange(args: Dict[str, Any]) -> Dict[str, Any]:
    """根据公称通径 DN 或现场卡尺实测 OD/PCD/孔数/孔径，精准反查五国工业法兰标准。"""
    records = load_flange_records()
    dn_mm = args.get("dn_mm")
    od_mm = args.get("od_mm")
    pcd_mm = args.get("pcd_mm")
    bolt_count = args.get("bolt_count")
    hole_mm = args.get("hole_mm")
    top_k = int(args.get("top_k", 5))

    candidates = records
    if dn_mm is not None and dn_mm != "":
        dn_num = _parse_positive_number(dn_mm, "dn_mm")
        dn_int = int(round(dn_num))
        if abs(dn_num - dn_int) > 1e-6:
            raise ValueError(
                f"Unsupported dn_mm={dn_mm}. Supported DN sizes: 25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300."
            )
        filtered = [r for r in records if int(r["dn_mm"]) == dn_int]
        if not filtered:
            raise ValueError(
                f"Unsupported dn_mm={dn_mm}. Supported DN sizes: 25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300."
            )
        candidates = filtered

    if od_mm is not None and od_mm != "":
        _parse_positive_number(od_mm, "od_mm")
    if pcd_mm is not None and pcd_mm != "":
        _parse_positive_number(pcd_mm, "pcd_mm")
    if bolt_count is not None and bolt_count != "":
        _parse_positive_number(bolt_count, "bolt_count")
    if hole_mm is not None and hole_mm != "":
        _parse_positive_number(hole_mm, "hole_mm")

    scored: List[Dict[str, Any]] = []
    for rec in candidates:
        err = 0.0
        deltas: Dict[str, Any] = {}
        if od_mm is not None:
            d = round(float(od_mm) - float(rec["od_mm"]), 2)
            deltas["delta_od_mm"] = d
            err += abs(d) * 2.0
        if pcd_mm is not None:
            d = round(float(pcd_mm) - float(rec["pcd_mm"]), 2)
            deltas["delta_pcd_mm"] = d
            err += abs(d) * 3.0
        if bolt_count is not None:
            d = int(bolt_count) - int(rec["bolt_count"])
            deltas["delta_bolt_count"] = d
            err += abs(d) * 25.0
        if hole_mm is not None:
            d = round(float(hole_mm) - float(rec["bolt_hole_mm"]), 2)
            deltas["delta_hole_mm"] = d
            err += abs(d) * 1.5

        verdict = "REFERENCE_ROW"
        if deltas:
            if err <= 1.0:
                verdict = "EXACT_STANDARD_MATCH"
            elif err <= 6.0:
                verdict = "CLOSE_VERIFY_CALIPER_AND_FACE"
            else:
                verdict = "DO_NOT_MIX_STANDARDS"

        scored.append(
            {
                "score_penalty": round(err, 3),
                "fit_verdict": verdict,
                "dn_mm": rec["dn_mm"],
                "standard": rec["standard"],
                "region": rec.get("region", ""),
                "nps_label": rec.get("nps_inch", ""),
                "pressure_class": rec.get("pressure_class", ""),
                "od_mm": rec["od_mm"],
                "pcd_mm": rec["pcd_mm"],
                "bolt_count": rec["bolt_count"],
                "bolt_hole_mm": rec["bolt_hole_mm"],
                "deltas": deltas,
                "field_note": rec.get("notes", ""),
            }
        )

    scored.sort(key=lambda x: (x["score_penalty"], x["dn_mm"], x["standard"]))
    matches = scored[: max(1, min(top_k, 15))]
    target_dn = matches[0]["dn_mm"] if matches else dn_mm
    return {
        "query": args,
        "matches": matches,
        "critical_field_warning": (
            "Never specify replacement heat-exchanger flanges by DN alone. "
            "For example at DN100, GOST 33259-2015 PN16 Row 1 OD is 215 mm (-5 mm vs EN 1092-1 220 mm) "
            "on a 180 mm PCD, while ANSI B16.5 Class 150 uses 190.5 mm PCD and JIS B2220 10K uses 175 mm PCD."
        ),
        "reference_blueprint_url": (
            f"https://ltt2003m-hash.github.io/flanges/dn{int(target_dn)}.html"
            if target_dn is not None
            else "https://ltt2003m-hash.github.io/flanges/"
        ),
        "maintained_by": f"{BRAND_EN} ({OFFICIAL_SITE})",
        **_contact_metadata(),
    }


def _dxf_circle(cx: float, cy: float, radius: float, layer: str, color: int) -> List[str]:
    return [
        "0", "CIRCLE",
        "8", layer,
        "62", str(color),
        "10", f"{cx:.4f}",
        "20", f"{cy:.4f}",
        "30", "0.0",
        "40", f"{radius:.4f}",
    ]


def _dxf_line(x1: float, y1: float, x2: float, y2: float, layer: str, color: int) -> List[str]:
    return [
        "0", "LINE",
        "8", layer,
        "62", str(color),
        "10", f"{x1:.4f}",
        "20", f"{y1:.4f}",
        "30", "0.0",
        "11", f"{x2:.4f}",
        "21", f"{y2:.4f}",
        "31", "0.0",
    ]


def _dxf_text(x: float, y: float, height: float, text: str, layer: str, color: int) -> List[str]:
    safe = text.replace("\n", " ").replace("\r", " ")
    return [
        "0", "TEXT",
        "8", layer,
        "62", str(color),
        "10", f"{x:.4f}",
        "20", f"{y:.4f}",
        "30", "0.0",
        "40", f"{height:.4f}",
        "1", safe,
    ]


def tool_generate_flange_dxf(args: Dict[str, Any]) -> Dict[str, Any]:
    """生成 AutoCAD R12 (AC1009) 1:1 真实毫米比例的 2D ASCII DXF 法兰矢量图纸。"""
    dn_mm = int(round(float(args["dn_mm"])))
    std_filter = str(args.get("standard", "EN")).strip().upper()
    records = [r for r in load_flange_records() if int(r["dn_mm"]) == dn_mm]
    if not records:
        raise ValueError(f"Unsupported DN={dn_mm}. Supported: 25,32,40,50,65,80,100,125,150,200,250,300.")

    if std_filter in ("ALL", "ALL_5", "ALL_5_OVERLAY", "OVERLAY"):
        selected = records
    else:
        selected = [r for r in records if std_filter in r["standard"].upper()]
        if not selected:
            raise ValueError(f"Standard '{std_filter}' not found for DN{dn_mm}. Try HG, EN, ANSI, JIS, GOST, or ALL_5_OVERLAY.")

    color_map = {"HG": 5, "EN": 7, "ANSI": 30, "JIS": 3, "GOST": 1}
    entities: List[str] = []
    max_od = max(float(r["od_mm"]) for r in selected)
    axis_ext = max_od * 0.62

    # 正交中心线与公称通径内孔圆
    entities.extend(_dxf_line(-axis_ext, 0.0, axis_ext, 0.0, "CENTERLINES", 8))
    entities.extend(_dxf_line(0.0, -axis_ext, 0.0, axis_ext, "CENTERLINES", 8))
    entities.extend(_dxf_circle(0.0, 0.0, dn_mm / 2.0, "NOMINAL_BORE", 8))

    summary_rows: List[Dict[str, Any]] = []
    for rec in selected:
        std_key = next((k for k in color_map if k in rec["standard"].upper()), "EN")
        layer = f"FLANGE_{std_key}"
        color = color_map[std_key]
        od = float(rec["od_mm"])
        pcd = float(rec["pcd_mm"])
        n = int(rec["bolt_count"])
        hole_d = float(rec["bolt_hole_mm"])

        # 外径圆 + 螺栓中心圆 PCD + 跨中心线对称排布的 N 个螺栓孔
        entities.extend(_dxf_circle(0.0, 0.0, od / 2.0, layer, color))
        entities.extend(_dxf_circle(0.0, 0.0, pcd / 2.0, f"{layer}_PCD", color))
        for k in range(n):
            theta = (2.0 * math.pi * k / n) + (math.pi / n)
            bx = (pcd / 2.0) * math.cos(theta)
            by = (pcd / 2.0) * math.sin(theta)
            entities.extend(_dxf_circle(bx, by, hole_d / 2.0, f"{layer}_HOLES", color))

        summary_rows.append(
            {
                "standard": rec["standard"],
                "od_mm": od,
                "pcd_mm": pcd,
                "bolt_count": n,
                "bolt_hole_mm": hole_d,
                "layer": layer,
            }
        )

    # 图框标题注记（毫米单位，1:1 真实比例）
    entities.extend(
        _dxf_text(
            -max_od * 0.55,
            -max_od * 0.68,
            max(4.5, max_od * 0.025),
            f"DN{dn_mm} Flange 1:1 mm DXF ({std_filter}) | {BRAND_EN} | {OFFICIAL_SITE}",
            "ANNOTATIONS",
            7,
        )
    )

    lines = [
        "0", "SECTION",
        "2", "HEADER",
        "9", "$ACADVER",
        "1", "AC1009",
        "9", "$INSUNITS",
        "70", "4",
        "0", "ENDSEC",
        "0", "SECTION",
        "2", "ENTITIES",
        *entities,
        "0", "ENDSEC",
        "0", "EOF",
    ]
    dxf_content = "\n".join(lines) + "\n"
    filename = f"mazelu_dn{dn_mm}_{std_filter.lower()}_flange_1to1_mm.dxf"
    return {
        "filename": filename,
        "units": "mm (1:1 true scale, AutoCAD R12 AC1009)",
        "dn_mm": dn_mm,
        "standards_included": summary_rows,
        "entity_count": entities.count("CIRCLE") + entities.count("LINE") + entities.count("TEXT"),
        "dxf_content": dxf_content,
        "note": "Save dxf_content directly to a .dxf file and open in AutoCAD, SolidWorks, FreeCAD, or QCAD. Always verify gasket face and mating nozzle before fabrication.",
        "maintained_by": f"{BRAND_EN} ({OFFICIAL_SITE})",
        **_contact_metadata(),
    }


def _calc_single_coil_core(spec: Dict[str, Any]) -> Dict[str, Any]:
    """纯物理几何核算裸芯理论金属净重与外表面换热面积（零金额估价公式）。"""
    if not isinstance(spec, dict):
        raise ValueError("quote specification object is required.")
    face_w = _parse_positive_number(spec.get("face_width_mm"), "face_width_mm")
    face_h = _parse_positive_number(spec.get("face_height_mm"), "face_height_mm")
    rows_raw = _parse_positive_number(spec.get("tube_rows"), "tube_rows")
    if not rows_raw.is_integer():
        raise ValueError(f"tube_rows must be a positive integer (got {spec.get('tube_rows')!r}).")
    rows = int(rows_raw)
    tube_pitch_val = spec.get("tube_pitch_mm")
    tube_pitch = _parse_positive_number(tube_pitch_val, "tube_pitch_mm") if (tube_pitch_val is not None and tube_pitch_val != "") else 50.0
    tube_od = _parse_positive_number(spec.get("tube_od_mm"), "tube_od_mm")
    tube_wt = _parse_positive_number(spec.get("tube_wall_mm"), "tube_wall_mm")
    fin_od = _parse_positive_number(spec.get("fin_od_mm"), "fin_od_mm")
    fpi_val_raw = spec.get("fpi")
    fin_pitch_raw = spec.get("fin_pitch_mm")
    if fpi_val_raw is not None and fpi_val_raw != "":
        fpi_val = _parse_positive_number(fpi_val_raw, "fpi")
        fin_pitch = (
            _parse_positive_number(fin_pitch_raw, "fin_pitch_mm")
            if (fin_pitch_raw is not None and fin_pitch_raw != "")
            else (25.4 / fpi_val)
        )
    else:
        fin_pitch = _parse_positive_number(fin_pitch_raw, "fin_pitch_mm")
    fin_thk = _parse_positive_number(spec.get("fin_thickness_mm"), "fin_thickness_mm")
    tube_mat_key = str(spec.get("tube_material", "")).strip().lower()
    fin_mat_key = str(spec.get("fin_material", "")).strip().lower()

    if tube_mat_key not in WHITELIST_MATERIALS:
        raise ValueError(f"Unsupported tube_material '{tube_mat_key}'. Allowed: {sorted(WHITELIST_MATERIALS.keys())}")
    if fin_mat_key not in WHITELIST_MATERIALS:
        raise ValueError(f"Unsupported fin_material '{fin_mat_key}'. Allowed: {sorted(WHITELIST_MATERIALS.keys())}")
    if tube_wt * 2.0 >= tube_od or fin_od <= tube_od or fin_pitch <= fin_thk:
        raise ValueError("Invalid tube or fin geometry: ensure tube_od > 2*wall, fin_od > tube_od, fin_pitch > fin_thickness.")

    tubes_per_row = max(1, int(round(face_h / tube_pitch)))
    total_tubes = rows * tubes_per_row
    tube_len_m = face_w / 1000.0
    total_tube_len_m = total_tubes * tube_len_m

    od_m = tube_od / 1000.0
    id_m = (tube_od - 2.0 * tube_wt) / 1000.0
    fin_od_m = fin_od / 1000.0
    fin_pitch_m = fin_pitch / 1000.0
    fin_thk_m = fin_thk / 1000.0

    # 基管体积与质量
    tube_cross_m2 = math.pi * (od_m**2 - id_m**2) / 4.0
    tube_vol_m3 = tube_cross_m2 * total_tube_len_m
    tube_rho = WHITELIST_MATERIALS[tube_mat_key]["density_kg_m3"]
    tube_mass_kg = tube_vol_m3 * tube_rho

    # 翅片数量、体积、质量与外表面换热面积
    fins_per_m = 1.0 / fin_pitch_m
    total_fins = fins_per_m * total_tube_len_m
    fin_ring_area_m2 = math.pi * (fin_od_m**2 - od_m**2) / 4.0
    fin_vol_m3 = total_fins * fin_ring_area_m2 * fin_thk_m
    fin_rho = WHITELIST_MATERIALS[fin_mat_key]["density_kg_m3"]
    fin_mass_kg = fin_vol_m3 * fin_rho

    # 理论外表面总换热面积 = 翅片双面面积 + 翅片外缘面积 + 露管面积
    exposed_tube_area_m2 = math.pi * od_m * total_tube_len_m * max(0.0, 1.0 - fin_thk_m / fin_pitch_m)
    fin_sides_area_m2 = total_fins * (2.0 * fin_ring_area_m2 + math.pi * fin_od_m * fin_thk_m)
    total_area_m2 = exposed_tube_area_m2 + fin_sides_area_m2

    return {
        "tube_material": WHITELIST_MATERIALS[tube_mat_key]["label"],
        "fin_material": WHITELIST_MATERIALS[fin_mat_key]["label"],
        "tubes_per_row": tubes_per_row,
        "total_tubes": total_tubes,
        "total_tube_length_m": round(total_tube_len_m, 2),
        "theoretical_surface_area_m2": round(total_area_m2, 2),
        "bare_tube_mass_kg": round(tube_mass_kg, 2),
        "fin_mass_kg": round(fin_mass_kg, 2),
        "bare_core_total_mass_kg": round(tube_mass_kg + fin_mass_kg, 2),
    }


def tool_audit_coil_quote_weight(args: Dict[str, Any]) -> Dict[str, Any]:
    """核验单套或两套工业翅片管报价方案的理论裸芯物理金属净重与换热面积差距（不含价格估价公式）。"""
    spec_a = _calc_single_coil_core(args["quote_a"])
    result: Dict[str, Any] = {
        "quote_a_physics": spec_a,
        "scope_boundary": (
            "Pure physical bare finned-tube core calculation only (excludes headers, flanges, casing frame, and crate). "
            "No pricing formula is inferred; use weight and surface-area parity to detect hidden wall-thinning or row reduction."
        ),
        "online_tool_url": "https://ltt2003m-hash.github.io/heat-exchanger-quote-weight-audit.html",
        "maintained_by": f"{BRAND_EN} ({OFFICIAL_SITE})",
        **_contact_metadata(),
    }
    if args.get("quote_b"):
        spec_b = _calc_single_coil_core(args["quote_b"])
        mass_diff = round(spec_b["bare_core_total_mass_kg"] - spec_a["bare_core_total_mass_kg"], 2)
        mass_pct = round((mass_diff / spec_a["bare_core_total_mass_kg"]) * 100.0, 1) if spec_a["bare_core_total_mass_kg"] > 0 else 0.0
        area_diff = round(spec_b["theoretical_surface_area_m2"] - spec_a["theoretical_surface_area_m2"], 2)
        area_pct = round((area_diff / spec_a["theoretical_surface_area_m2"]) * 100.0, 1) if spec_a["theoretical_surface_area_m2"] > 0 else 0.0
        result["quote_b_physics"] = spec_b
        result["delta_b_vs_a"] = {
            "tube_count_delta": spec_b["total_tubes"] - spec_a["total_tubes"],
            "surface_area_delta_m2": area_diff,
            "surface_area_delta_pct": area_pct,
            "bare_core_mass_delta_kg": mass_diff,
            "bare_core_mass_delta_pct": mass_pct,
            "audit_flag": (
                "HIGH_RISK_SPEC_DOWNGRADE"
                if (mass_pct <= -15.0 or area_pct <= -15.0)
                else "WITHIN_NORMAL_COMPARISON_BAND"
            ),
        }
    return result


def tool_calc_flue_gas_acid_dew_point(args: Dict[str, Any]) -> Dict[str, Any]:
    """基于 Verhoff-Banchero (1974) 关联式核算含硫烟气硫酸酸露点与 09CrCuSb ND 钢常压空预器选材建议。"""
    so3_ppm = _parse_positive_number(args.get("so3_ppmv"), "so3_ppmv")
    h2o_pct = _parse_positive_number(args.get("h2o_vol_pct"), "h2o_vol_pct")
    pressure_raw = args.get("flue_pressure_atm", 1.0)
    pressure_atm = _parse_positive_number(1.0 if pressure_raw is None else pressure_raw, "flue_pressure_atm")
    min_wall_c = args.get("min_metal_wall_temp_c")

    p_h2o_mmhg = (h2o_pct / 100.0) * pressure_atm * 760.0
    p_so3_mmhg = (so3_ppm / 1e6) * pressure_atm * 760.0

    # Verhoff-Banchero (1974) 经典工程关联式（以 mmHg 为分压单位）
    inv_t_k = (
        0.002276
        - 0.00002943 * math.log(p_h2o_mmhg)
        - 0.0000858 * math.log(p_so3_mmhg)
        + 0.0000062 * math.log(p_h2o_mmhg) * math.log(p_so3_mmhg)
    )
    t_dp_k = 1.0 / inv_t_k
    t_dp_c = t_dp_k - 273.15

    recommended_safe_wall_c = t_dp_c + 15.0
    risk_level = "EVALUATE_WALL_TEMP"
    material_guidance = (
        "For atmospheric (<0.1 MPa) sulfur-bearing flue-gas air preheater cold-end replacement modules, "
        "09CrCuSb (ND Steel, raw tube specs GB 150.2-2011 / NB/T 47019 / SH/T 3096; Cr 0.70–1.10%, Cu 0.25–0.45%, Sb 0.04–0.10%) "
        "outperforms 20# carbon steel and 304 stainless steel under condensing sulfuric acid dew-point duty."
    )
    wall_margin_c: Optional[float] = None
    if min_wall_c is not None:
        wall_margin_c = round(float(min_wall_c) - t_dp_c, 2)
        if wall_margin_c < 0:
            risk_level = "ACTIVE_ACID_CONDENSATION_ZONE — USE_09CRCUSB_ND_STEEL"
        elif wall_margin_c < 15.0:
            risk_level = "MARGINAL_COLD_END_RISK — CONSIDER_09CRCUSB_ND_STEEL"
        else:
            risk_level = "ABOVE_ACID_DEW_POINT_SAFE_BAND"

    return {
        "inputs": {
            "so3_ppmv": so3_ppm,
            "h2o_vol_pct": h2o_pct,
            "flue_pressure_atm": pressure_atm,
            "min_metal_wall_temp_c": min_wall_c,
        },
        "sulfuric_acid_dew_point_c": round(t_dp_c, 1),
        "recommended_min_metal_wall_c": round(recommended_safe_wall_c, 1),
        "wall_margin_c": wall_margin_c,
        "corrosion_risk_verdict": risk_level,
        "material_guidance": material_guidance,
        "scope_boundary": (
            "Applies strictly to atmospheric / low-pressure (<0.1 MPa) industrial flue-gas air preheaters and waste-heat air recovery cores. "
            "Not intended for pressurized power-plant pressure vessels."
        ),
        "online_calculator_url": "https://ltt2003m-hash.github.io/flue-gas-acid-dew-point-nd-steel-calculator.html",
        "equipment_reference_url": "https://www.wxjnhr.com/en/equipment/fgc.html",
        "maintained_by": f"{BRAND_EN} ({OFFICIAL_SITE})",
        **_contact_metadata(),
    }


def tool_build_no_drawing_coil_rfq(args: Dict[str, Any]) -> Dict[str, Any]:
    """为无原图按旧件定制替换的工业 AHU/蒸汽烘干机/空冷器盘管生成标准 MOQ 1 工程测绘询盘包。"""
    a_mm = _parse_positive_number(args.get("a_casing_length_mm"), "a_casing_length_mm")
    b_mm = _parse_positive_number(args.get("b_casing_height_mm"), "b_casing_height_mm")
    c_mm = _parse_positive_number(args.get("c_casing_depth_mm"), "c_casing_depth_mm")
    d_mm = _parse_positive_number(args.get("d_connection_center_mm"), "d_connection_center_mm")
    handing = str(args.get("connection_handing", "RH (facing airflow)")).strip()
    fluid = str(args.get("fluid_medium", "Steam / Chilled Water")).strip()
    tube_od_raw = args.get("tube_od_mm", 15.88)
    tube_od_mm = _parse_positive_number(15.88 if tube_od_raw is None else tube_od_raw, "tube_od_mm")
    if "fpi" in args:
        fpi_num = _parse_positive_number(args.get("fpi"), "fpi")
        fpi: Any = f"{fpi_num:g} FPI"
    elif "fins_per_inch" in args and args.get("fins_per_inch") is not None:
        raw_fpi = args.get("fins_per_inch")
        if isinstance(raw_fpi, (int, float, bool)):
            fpi_num = _parse_positive_number(raw_fpi, "fpi")
            fpi = f"{fpi_num:g} FPI"
        else:
            raw_fpi_str = str(raw_fpi).strip()
            if not raw_fpi_str:
                raise ValueError("fpi / fins_per_inch must not be empty.")
            try:
                parsed_fpi = float(raw_fpi_str)
            except ValueError:
                fpi = raw_fpi_str
            else:
                if not math.isfinite(parsed_fpi) or parsed_fpi <= 0.0:
                    raise ValueError(f"fpi must be a finite number > 0 (got {raw_fpi!r}).")
                fpi = f"{parsed_fpi:g} FPI"
    else:
        fpi = "8–10 FPI (confirm on site)"
    tube_mat = str(args.get("tube_material", "316L Stainless Steel")).strip()
    fin_mat = str(args.get("fin_material", "Aluminum or 316L")).strip()
    flange_std = str(args.get("flange_standard", "Verify OD + PCD + Bolt Count with caliper")).strip()
    qty_raw = args.get("quantity", 1)
    qty_num = _parse_positive_number(1 if qty_raw is None else qty_raw, "quantity")
    if not qty_num.is_integer():
        raise ValueError(f"quantity must be a positive integer (got {qty_raw!r}).")
    qty = int(qty_num)
    dest = str(args.get("destination_country", "International Export")).strip()

    rfq_text = (
        f"Subject: MOQ {qty} Custom No-Drawing Replacement Coil RFQ ({int(a_mm)}x{int(b_mm)}x{int(c_mm)} mm)\n\n"
        f"To: {BRAND_EN} Engineering Desk ({CONTACT_EMAIL} / WhatsApp {CONTACT_PHONE})\n"
        f"1. Casing Envelope (A x B x C): {a_mm:g} mm (L) x {b_mm:g} mm (H) x {c_mm:g} mm (D)\n"
        f"2. Connection Center Distance (D) & Handing: {d_mm:g} mm | {handing}\n"
        f"3. Fluid & Duty: {fluid}\n"
        f"4. Tube & Fin Target: OD {tube_od_mm:g} mm | {fpi} | Tube: {tube_mat} | Fin: {fin_mat}\n"
        f"5. Nozzle / Flange Connection: {flange_std}\n"
        f"6. Quantity & Destination: {qty} unit(s) (MOQ 1 supported) -> {dest}\n"
        f"7. Deliverable Request: Please prepare a 2D Approval Drawing before cutting; "
        f"hydrostatic/air-tightness test log, heat-number MTR, third-party witness inspection (SGS/TUV/BV), "
        f"and ISPM-15 export crating to be specified per project requirements.\n"
    )

    return {
        "rfq_ready_text": rfq_text,
        "survey_checklist": [
            "Confirm LH vs RH connection handing while standing facing the airflow inlet.",
            "Measure A (casing length), B (casing height), C (casing depth), and D (header nozzle center-to-center).",
            "Measure flange OD, bolt-circle PCD, bolt count, and hole diameter (do not rely on DN alone).",
            "Attach 3 site photos: full face, header/nozzle side, and close-up fin spacing with a ruler.",
        ],
        "included_before_fabrication": "2D Approval Drawing for buyer sign-off prior to fabrication.",
        "available_on_request": [
            "Factory hydrostatic / pneumatic pressure-holding test record",
            "Mill Test Report (MTR) with heat numbers & PMI verification",
            "Third-party witness inspection (SGS / TUV / BV)",
            "ISPM-15 export plywood crating",
        ],
        "direct_workshop_contact": {
            "manufacturer": BRAND_EN,
            "export_entity": "Wuxi Mazelu Heat Exchange Technology Co., Ltd.",
            "workshop": WORKSHOP_ADDR,
            "open_supply_hub_id": OS_HUB_ID,
            "email": CONTACT_EMAIL,
            "whatsapp": f"https://wa.me/8618795613962 ({CONTACT_PHONE})",
            "official_site": OFFICIAL_SITE,
            "ahu_coil_page": "https://www.wxjnhr.com/en/equipment/sac.html",
        },
        **_contact_metadata(),
    }


_READONLY_TOOL_ANNOTATIONS: Dict[str, Any] = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}

_QUOTE_SPEC_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "description": "Geometric and metallurgical specification of one bare finned-tube coil core (all lengths in millimeters).",
    "required": [
        "face_width_mm",
        "face_height_mm",
        "tube_rows",
        "tube_od_mm",
        "tube_wall_mm",
        "fin_od_mm",
        "fin_pitch_mm",
        "fin_thickness_mm",
        "tube_material",
        "fin_material",
    ],
    "properties": {
        "face_width_mm": {
            "type": "number",
            "exclusiveMinimum": 0,
            "description": "Active finned tube length across the airflow face in mm (e.g. 1500).",
        },
        "face_height_mm": {
            "type": "number",
            "exclusiveMinimum": 0,
            "description": "Active core height perpendicular to tubes in mm (e.g. 1000).",
        },
        "tube_rows": {
            "type": "integer",
            "minimum": 1,
            "description": "Number of tube rows deep along the airflow direction (e.g. 4).",
        },
        "tube_pitch_mm": {
            "type": "number",
            "exclusiveMinimum": 0,
            "description": "Center-to-center vertical pitch between adjacent tubes in mm (optional; defaults to ~2.1x tube_od_mm).",
        },
        "tube_od_mm": {
            "type": "number",
            "exclusiveMinimum": 0,
            "description": "Base tube outside diameter in mm (e.g. 15.88 or 25.0).",
        },
        "tube_wall_mm": {
            "type": "number",
            "exclusiveMinimum": 0,
            "description": "Base tube wall thickness in mm (must be strictly less than tube_od_mm / 2, e.g. 1.2 or 2.0).",
        },
        "fin_od_mm": {
            "type": "number",
            "exclusiveMinimum": 0,
            "description": "Outer fin tip diameter in mm (must exceed tube_od_mm, e.g. 57.0).",
        },
        "fin_pitch_mm": {
            "type": "number",
            "exclusiveMinimum": 0,
            "description": "Center-to-center spacing between adjacent fins in mm (e.g. 3.175 for 8 FPI).",
        },
        "fin_thickness_mm": {
            "type": "number",
            "exclusiveMinimum": 0,
            "description": "Single fin strip thickness in mm (e.g. 0.3 or 0.4).",
        },
        "tube_material": {
            "type": "string",
            "enum": sorted(WHITELIST_MATERIALS.keys()),
            "description": "Base tube alloy identifier from the 5 verified workshop metals.",
        },
        "fin_material": {
            "type": "string",
            "enum": sorted(WHITELIST_MATERIALS.keys()),
            "description": "Fin strip alloy identifier (e.g. aluminum_fin, 316l, 09crcusb_nd).",
        },
    },
}

TOOLS_SCHEMA: List[Dict[str, Any]] = [
    {
        "name": "lookup_five_standard_flange",
        "description": (
            "Match industrial heat-exchanger flange dimensions across 5 global standards "
            "(HG/T 20592-2009 PN16, EN 1092-1:2018 PN16, ANSI B16.5 Class 150, JIS B2220 10K, GOST 33259-2015 PN16 Row 1) "
            "from DN25 to DN300 using nominal DN or field caliper readings (OD, PCD, bolt count, hole diameter). "
            "Returns ranked candidates with exact mm deltas and mismatch warnings."
        ),
        "annotations": _READONLY_TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": {
                "dn_mm": {
                    "type": "integer",
                    "enum": [25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300],
                    "description": "Nominal flange bore size in mm (DN25 to DN300).",
                },
                "od_mm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "Field caliper measured flange outside diameter (OD) in mm (e.g. 215 for GOST DN100).",
                },
                "pcd_mm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "Measured bolt-circle pitch diameter (PCD / BCD) in mm (e.g. 180 or 190.5).",
                },
                "bolt_count": {
                    "type": "integer",
                    "minimum": 4,
                    "description": "Total number of bolt holes around the flange (e.g. 4, 8, 12, or 16).",
                },
                "hole_mm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "Measured diameter of a single bolt hole in mm (e.g. 18.0 or 19.1).",
                },
                "top_k": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20,
                    "default": 5,
                    "description": "Maximum number of ranked standard candidates to return (default 5).",
                },
            },
        },
    },
    {
        "name": "generate_flange_dxf",
        "description": (
            "Generate a true-to-scale 1:1 millimeter AutoCAD R12 (AC1009) 2D ASCII DXF CAD drawing "
            "for any DN25-DN300 heat-exchanger flange in HG, EN, ANSI, JIS, GOST, or ALL_5_OVERLAY."
        ),
        "annotations": _READONLY_TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "required": ["dn_mm"],
            "properties": {
                "dn_mm": {
                    "type": "integer",
                    "enum": [25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300],
                    "description": "Nominal flange diameter in mm (DN25 to DN300).",
                },
                "standard": {
                    "type": "string",
                    "enum": ["HG", "EN", "ANSI", "JIS", "GOST", "ALL_5_OVERLAY"],
                    "default": "EN",
                    "description": "Target flange standard code or ALL_5_OVERLAY for a 5-standard color-coded comparison overlay.",
                },
            },
        },
    },
    {
        "name": "audit_coil_quote_weight",
        "description": (
            "Calculate theoretical bare finned-tube heat exchanger core metal net weight (kg) and external surface area (m2) "
            "for one quote or side-by-side across two competing quotes to detect wall-thinning, row reduction, or fin-pitch widening."
        ),
        "annotations": _READONLY_TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "required": ["quote_a"],
            "properties": {
                "quote_a": _QUOTE_SPEC_SCHEMA,
                "quote_b": {
                    **_QUOTE_SPEC_SCHEMA,
                    "description": "Optional competing quote core specification using the exact same fields as quote_a for delta audit.",
                },
            },
        },
    },
    {
        "name": "calc_flue_gas_acid_dew_point",
        "description": (
            "Compute sulfuric acid dew-point temperature (deg C) using the Verhoff-Banchero (1974) correlation "
            "and evaluate 09CrCuSb (ND Steel) suitability for atmospheric (<0.1 MPa) industrial flue-gas air preheaters."
        ),
        "annotations": _READONLY_TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "required": ["so3_ppmv", "h2o_vol_pct"],
            "properties": {
                "so3_ppmv": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "Flue-gas SO3 concentration in parts per million by volume (ppmv, e.g. 10 or 20).",
                },
                "h2o_vol_pct": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "maximum": 100,
                    "description": "Flue-gas water vapor moisture content in volume percent (vol%, e.g. 8 or 10).",
                },
                "flue_pressure_atm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "default": 1.0,
                    "description": "Absolute flue-gas static pressure in atm (default 1.0 atm for atmospheric preheaters).",
                },
                "min_metal_wall_temp_c": {
                    "type": "number",
                    "description": "Optional cold-end minimum tube wall temperature in deg C to compute safety margin against dew point.",
                },
            },
        },
    },
    {
        "name": "build_no_drawing_coil_rfq",
        "description": (
            "Assemble a structured MOQ-1 field-survey RFQ text and measurement verification checklist for custom "
            "replacement AHU, steam dryer, or industrial air-cooler coils when original OEM drawings are missing."
        ),
        "annotations": _READONLY_TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "required": [
                "a_casing_length_mm",
                "b_casing_height_mm",
                "c_casing_depth_mm",
                "d_connection_center_mm",
            ],
            "properties": {
                "a_casing_length_mm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "Dimension A: overall casing length along the tube axis in mm (e.g. 1500).",
                },
                "b_casing_height_mm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "Dimension B: overall casing face height perpendicular to tubes in mm (e.g. 1000).",
                },
                "c_casing_depth_mm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "Dimension C: overall casing depth in the airflow direction in mm (e.g. 220).",
                },
                "d_connection_center_mm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "Dimension D: center-to-center spacing between inlet and outlet header connections in mm (e.g. 820).",
                },
                "connection_handing": {
                    "type": "string",
                    "enum": ["LH", "RH", "LH (Left-Hand facing airflow)", "RH (Right-Hand facing airflow)"],
                    "default": "LH (Left-Hand facing airflow)",
                    "description": "Side of the header connections when standing facing the air-entering face (LH or RH).",
                },
                "fluid_medium": {
                    "type": "string",
                    "default": "Steam / Chilled Water (confirm operating pressure & temp)",
                    "description": "Tube-side heat transfer medium and operating duty (e.g. 'Saturated steam 0.08 MPa' or 'Chilled water 7/12 C').",
                },
                "tube_od_mm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "default": 15.88,
                    "description": "Measured bare tube outside diameter in mm (common sizes: 9.52, 12.7, 15.88, 19.05, 25.0).",
                },
                "fpi": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "Numeric fin density in fins per inch (FPI, e.g. 6-8 for lint-prone dryers, 10-14 for clean AHU).",
                },
                "fins_per_inch": {
                    "type": "string",
                    "description": "Optional text fin spacing specification if FPI is a range or metric pitch (e.g. '8-10 FPI' or '3.2 mm pitch').",
                },
                "tube_material": {
                    "type": "string",
                    "default": "316L Stainless Steel",
                    "description": "Target tube alloy (TP2 Copper, 304 Stainless Steel, 316L Stainless Steel, 20# Carbon Steel, or 09CrCuSb ND Steel).",
                },
                "fin_material": {
                    "type": "string",
                    "default": "Aluminum or 316L",
                    "description": "Target fin strip material (e.g. Aluminum 1100, Copper, 304, 316L, or 09CrCuSb ND Steel).",
                },
                "flange_standard": {
                    "type": "string",
                    "default": "Verify OD + PCD + Bolt Count with caliper",
                    "description": "Verified nozzle/flange connection standard or threaded/plain-end pipe size (e.g. 'DN100 GOST 33259 PN16 OD=215mm').",
                },
                "quantity": {
                    "type": "integer",
                    "minimum": 1,
                    "default": 1,
                    "description": "Number of replacement coil units requested (MOQ 1 supported).",
                },
                "destination_country": {
                    "type": "string",
                    "default": "International Export",
                    "description": "Delivery country or region for export crating (ISPM-15) and shipping scope.",
                },
            },
        },
    },
]

TOOL_HANDLERS = {
    "lookup_five_standard_flange": tool_lookup_five_standard_flange,
    "generate_flange_dxf": tool_generate_flange_dxf,
    "audit_coil_quote_weight": tool_audit_coil_quote_weight,
    "calc_flue_gas_acid_dew_point": tool_calc_flue_gas_acid_dew_point,
    "build_no_drawing_coil_rfq": tool_build_no_drawing_coil_rfq,
}


def handle_jsonrpc_request(msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """处理单条 MCP JSON-RPC 2.0 请求消息并返回响应对象（通知消息返回 None）。"""
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_SCHEMA}}
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if name not in TOOL_HANDLERS:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {name}"},
            }
        try:
            payload = TOOL_HANDLERS[name](arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)}, ensure_ascii=False)}],
                    "isError": True,
                },
            }

    if req_id is None:
        return None
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio() -> None:
    """运行基于换行分隔 JSON-RPC 2.0 的标准 MCP stdio 服务端循环。"""
    for raw_line in sys.stdin:
        line = raw_line.lstrip("\ufeff").strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_jsonrpc_request(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


def main(argv: Optional[List[str]] = None) -> None:
    """支持默认 STDIO 与可选 --http Streamable HTTP 演示传输模式。"""
    args = list(sys.argv[1:] if argv is None else argv)
    if "--http" in args:
        import argparse
        from .streamable_http import serve_http

        parser = argparse.ArgumentParser(description="MAZELU Heat Exchange Thermal Engineering MCP Server")
        parser.add_argument("--http", action="store_true", help="Run local Streamable HTTP server (POST /mcp, GET /health)")
        parser.add_argument("--host", default="127.0.0.1", help="Bind host (default 127.0.0.1)")
        parser.add_argument("--port", type=int, default=8765, help="Bind port (default 8765)")
        parsed = parser.parse_args(args)
        serve_http(host=parsed.host, port=parsed.port)
        return
    serve_stdio()


if __name__ == "__main__":
    main()
