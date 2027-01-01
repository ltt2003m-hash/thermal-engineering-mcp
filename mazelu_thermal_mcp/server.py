"""MAZELU Heat Exchange — Open-Source Thermal Engineering MCP Server (STDIO JSON-RPC 2.0).

Zero external dependencies (Python 3.9+ stdlib only).
Provides five deterministic industrial heat-exchanger engineering tools for AI agents
(Claude Desktop, Cursor, VS Code, Antigravity, LangChain, OpenAI Agents):
  1. lookup_five_standard_flange  — 60-record DN25–DN300 HG/EN/ANSI/JIS/GOST caliper matcher
  2. generate_flange_dxf          — Flange reference pattern, no bore or machining approval
  3. audit_coil_quote_weight      — Pure physical bare-core metal weight & surface-area auditor
  4. calc_flue_gas_acid_dew_point — Verhoff-Banchero sulfuric acid dew-point & 09CrCuSb ND steel check
  5. build_no_drawing_coil_rfq    — Structured no-drawing field-survey coil RFQ builder

Project enquiries: Kunshan Mazelu Machinery Technology Co., Ltd.
Workshop: No. 18 Dingxiang East Road, Hudai Town, Binhu District, Wuxi, Jiangsu, China
Official Site: https://www.wxjnhr.com/en/ | Email: sales@wxjnhr.com | Tel: +86 187 9561 3962
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

SERVER_NAME = "mazelu-thermal-engineering-mcp"
SERVER_VERSION = "1.1.0"
PROTOCOL_VERSION = "2024-11-05"

PROJECT_COMPANY = "Kunshan Mazelu Machinery Technology Co., Ltd."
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
    adjacent_hole_mm = args.get("adjacent_hole_mm")
    bolt_count = args.get("bolt_count")
    hole_mm = args.get("hole_mm")
    top_k_raw = args.get("top_k", 5)
    if top_k_raw is None or top_k_raw == "":
        top_k = 5
    else:
        top_k_num = _parse_positive_number(top_k_raw, "top_k")
        if not top_k_num.is_integer():
            raise ValueError(f"top_k must be a positive integer (got {top_k_raw!r}).")
        if top_k_num > 20:
            raise ValueError("top_k cannot exceed 20.")
        top_k = int(top_k_num)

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

    od_mm = _parse_positive_number(od_mm, "od_mm") if (od_mm is not None and od_mm != "") else None
    pcd_mm = _parse_positive_number(pcd_mm, "pcd_mm") if (pcd_mm is not None and pcd_mm != "") else None
    if bolt_count is not None and bolt_count != "":
        bc_num = _parse_positive_number(bolt_count, "bolt_count")
        if not bc_num.is_integer():
            raise ValueError(f"bolt_count must be a positive integer (got {bolt_count!r}).")
        bolt_count = int(bc_num)
    else:
        bolt_count = None
    hole_mm = _parse_positive_number(hole_mm, "hole_mm") if (hole_mm is not None and hole_mm != "") else None
    inferred = False
    if adjacent_hole_mm is not None and adjacent_hole_mm != "":
        adj_val = _parse_positive_number(adjacent_hole_mm, "adjacent_hole_mm")
        if bolt_count is None or bolt_count < 3:
            raise ValueError("bolt_count (>= 3) is required when computing PCD from adjacent_hole_mm.")
        if pcd_mm is None:
            inferred = True
            pcd_mm = round(adj_val / math.sin(math.pi / bolt_count), 2)

    missing = [key for key, value in (("od_mm", od_mm), ("pcd_mm", pcd_mm),
               ("bolt_count", bolt_count), ("hole_mm", hole_mm)) if value is None]
    scored: List[Dict[str, Any]] = []
    for rec in candidates:
        err = 0.0
        deltas: Dict[str, Any] = {}
        if od_mm is not None:
            d = float(od_mm) - float(rec["od_mm"])
            deltas["delta_od_mm"] = d
            err += abs(d) * 2.0
        if pcd_mm is not None:
            d = float(pcd_mm) - float(rec["pcd_mm"])
            deltas["delta_pcd_mm"] = d
            err += abs(d) * 3.0
        if bolt_count is not None:
            d = int(bolt_count) - int(rec["bolt_count"])
            deltas["delta_bolt_count"] = d
            err += abs(d) * 25.0
        if hole_mm is not None:
            d = float(hole_mm) - float(rec["bolt_hole_mm"])
            deltas["delta_hole_mm"] = d
            err += abs(d) * 1.5

        verdict = "REFERENCE_ROW"
        if deltas:
            if err == 0 and not inferred:
                verdict = "PARTIAL_DIMENSION_MATCH" if missing else "EXACT_STANDARD_MATCH"
            elif err <= 6.0:
                verdict = "CLOSE_VERIFY_CALIPER_AND_FACE"
            else:
                verdict = "DO_NOT_MIX_STANDARDS"

        scored.append(
            {
                "score_penalty": err,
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
    # Determine ambiguity before applying the caller's display limit.
    best = [r for r in scored if r["score_penalty"] == scored[0]["score_penalty"]]
    if len(best) > 1:
        for row in best:
            if row["fit_verdict"] == "EXACT_STANDARD_MATCH":
                row["fit_verdict"] = "AMBIGUOUS_DIMENSION_MATCH"
    matches = scored[:top_k]
    target_dn = best[0]["dn_mm"] if len({r["dn_mm"] for r in best}) == 1 else None
    return {
        "query": args,
        "matches": matches,
        "measurement_review": {
            "missing_dimensions": missing,
            "pcd_inferred": inferred,
            "best_count": len(best),
            "best_candidates": [
                [r["dn_mm"], r["standard"], r["pressure_class"]] for r in best
            ] if len(best) > 1 and len(missing) < 4 else [],
            "guidance": "Never infer a standard from row order. Verify markings, rating, facing and drawing independently.",
        },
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
    """Explicit catalogue drilling reference. DN is a designation, never a bore."""
    if not isinstance(args, dict) or set(args) != {"dn_mm", "standard"}:
        raise ValueError("Specify only dn_mm and standard. Check measurements with lookup_five_standard_flange first.")
    dn_val = _parse_positive_number(args["dn_mm"], "dn_mm")
    if not dn_val.is_integer():
        raise ValueError("dn_mm must be an integer.")
    dn_mm = int(dn_val)
    std_filter = str(args["standard"]).strip().upper()
    records = [r for r in load_flange_records() if r["dn_mm"] == dn_mm]
    if not records:
        raise ValueError(f"Unsupported DN={dn_mm}. Supported: 25,32,40,50,65,80,100,125,150,200,250,300.")

    def family(rec):
        return rec["standard"].split()[0].split("/")[0]

    if std_filter in ("ALL", "ALL_5", "ALL_5_OVERLAY", "OVERLAY"):
        selected = records
        std_filter = "ALL_5_OVERLAY"
    else:
        selected = [r for r in records if std_filter in (family(r), r["standard"].upper())]
        if len(selected) != 1:
            raise ValueError("Select HG, EN, ANSI, JIS, GOST, or ALL_5_OVERLAY.")
        std_filter = family(selected[0])

    color_map = {"HG": 5, "EN": 7, "ANSI": 30, "JIS": 3, "GOST": 1}
    entities: List[str] = []
    max_od = max(float(r["od_mm"]) for r in selected)
    axis_ext = max_od * 0.62

    # Avoid duplicate contours in an overlay. PCD is a construction dimension.
    emitted = set()

    def add_circle(x, y, radius, layer, color):
        key = tuple(round(v, 4) for v in (x, y, radius))
        if key not in emitted:
            entities.extend(_dxf_circle(x, y, radius, layer, color))
            emitted.add(key)

    entities.extend(_dxf_line(-axis_ext, 0.0, axis_ext, 0.0, "CENTERLINES", 8))
    entities.extend(_dxf_line(0.0, -axis_ext, 0.0, axis_ext, "CENTERLINES", 8))

    summary_rows: List[Dict[str, Any]] = []
    for rec in selected:
        std_key = family(rec)
        layer = f"FLANGE_{std_key}"
        color = color_map[std_key]
        od = float(rec["od_mm"])
        pcd = float(rec["pcd_mm"])
        n = int(rec["bolt_count"])
        hole_d = float(rec["bolt_hole_mm"])

        # 外径圆 + 跨中心线对称排布的 N 个螺栓孔
        add_circle(0.0, 0.0, od / 2.0, layer, color)
        for k in range(n):
            theta = (2.0 * math.pi * k / n) + (math.pi / n)
            bx = (pcd / 2.0) * math.cos(theta)
            by = (pcd / 2.0) * math.sin(theta)
            add_circle(bx, by, hole_d / 2.0, f"{layer}_HOLES", color)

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

    # Use model-space TEXT for readers that ignore comments or metadata.
    designation = "5-STD OVERLAY / COINCIDENT CIRCLES SHOWN ONCE"
    if len(selected) == 1:
        designation = selected[0]["standard"] + " " + selected[0]["pressure_class"]
    labels = [
        "REFERENCE ONLY - NOT FOR FABRICATION",
        "BORE OMITTED - VERIFY AGAINST APPROVED DRAWING",
        "".join(f"\\U+{ord(c):04X}" for c in "仅供参考，禁止下料制造，未画内孔"),
        f"DN{dn_mm} / {designation} / mm",
        f"{BRAND_EN} | {OFFICIAL_SITE}",
    ]
    for idx, text in enumerate(labels):
        entities.extend(_dxf_text(-axis_ext, -max_od * (0.68 + idx * 0.05),
                                  max_od * 0.022, text, "ANNOTATIONS", 7))
    half_ext = max_od * 0.97
    layer_defs = [
        ("0", 7, "CONTINUOUS"),
        ("CENTERLINES", 8, "DASHDOT"),
        ("ANNOTATIONS", 7, "CONTINUOUS"),
    ]
    seen_layers = {ld[0] for ld in layer_defs}
    for row_s in summary_rows:
        base_l = row_s["layer"]
        c_val = color_map.get(base_l.replace("FLANGE_", ""), 7)
        for sub_l, lt in ((base_l, "CONTINUOUS"), (f"{base_l}_HOLES", "CONTINUOUS")):
            if sub_l not in seen_layers:
                layer_defs.append((sub_l, c_val, lt))
                seen_layers.add(sub_l)

    table_lines: List[str] = [
        "0", "SECTION", "2", "TABLES",
        "0", "TABLE", "2", "LTYPE", "70", "2",
        "0", "LTYPE", "2", "CONTINUOUS", "70", "0", "3", "Solid line", "72", "65", "73", "0", "40", "0.0",
        "0", "LTYPE", "2", "DASHDOT", "70", "0", "3", "Center line", "72", "65", "73", "4", "40", "18.0",
        "49", "10.0", "49", "-3.0", "49", "2.0", "49", "-3.0",
        "0", "ENDTAB",
        "0", "TABLE", "2", "LAYER", "70", str(len(layer_defs)),
    ]
    for l_name, l_col, l_type in layer_defs:
        table_lines.extend(["0", "LAYER", "2", l_name, "70", "0", "62", str(l_col), "6", l_type])
    table_lines.extend(["0", "ENDTAB", "0", "ENDSEC"])

    lines = [
        "0", "SECTION",
        "2", "HEADER",
        "9", "$ACADVER",
        "1", "AC1009",
        "9", "$MEASUREMENT",
        "70", "1",
        "9", "$LUNITS",
        "70", "2",
        "9", "$EXTMIN",
        "10", f"{-half_ext:.3f}",
        "20", f"{-half_ext:.3f}",
        "30", "0.0",
        "9", "$EXTMAX",
        "10", f"{half_ext:.3f}",
        "20", f"{half_ext:.3f}",
        "30", "0.0",
        "0", "ENDSEC",
        *table_lines,
        "0", "SECTION",
        "2", "BLOCKS",
        "0", "ENDSEC",
        "0", "SECTION",
        "2", "ENTITIES",
        *entities,
        "0", "ENDSEC",
        "0", "EOF",
    ]
    dxf_content = "\n".join(lines) + "\n"
    filename = f"mazelu_dn{dn_mm}_{std_filter.lower()}_flange_reference_mm.dxf"
    return {
        "filename": filename,
        "units": "mm (1:1 true scale, AutoCAD R12 AC1009)",
        "dn_mm": dn_mm,
        "standards_included": summary_rows,
        "entity_count": entities.count("CIRCLE") + entities.count("LINE") + entities.count("TEXT"),
        "dxf_content": dxf_content,
        "reference_only": True,
        "bore_mm": None,
        "note": "Catalogue bolt pattern only. Bore omitted. Not for fabrication. Confirm the standard, class, orientation and all dimensions against an approved drawing.",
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

    tubes_per_row = max(1, int(math.floor((face_h + 1e-6) / tube_pitch)))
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

    pt_m = tube_pitch / 1000.0
    h_m = face_h / 1000.0
    depth_m = max(0.12, rows * pt_m * 0.866 + 0.08)
    ubend_allowance_kg = total_tubes * (0.050 + 0.85 * math.pi * (pt_m / 2.0)) * tube_cross_m2 * tube_rho + fin_mass_kg * 0.035
    endplates_m2 = 2.0 * (h_m + 0.08) * depth_m
    channels_m2 = 2.0 * tube_len_m * (depth_m + 0.06)
    bare_total = tube_mass_kg + fin_mass_kg
    est_min_kg = bare_total + ubend_allowance_kg + (endplates_m2 * 0.0020 + channels_m2 * 0.0015) * 7850.0 + 2.0 * h_m * (4.5 + 0.9 * rows) + 3.8
    est_max_kg = bare_total + ubend_allowance_kg * 1.15 + (endplates_m2 * 0.0025 + channels_m2 * 0.0020) * 7850.0 + 2.0 * h_m * (6.8 + 1.3 * rows) + 7.5

    pt_eff = max(pt_m, od_m * 1.05)
    eff_span_m = max(0.0, min(fin_od_m, pt_eff) - od_m)
    sigma = max(0.12, 1.0 - (od_m / pt_eff) - (eff_span_m / pt_eff) * (fin_thk_m / fin_pitch_m))
    u_max = 2.8 / sigma
    re_d = max(100.0, 1.127 * u_max * od_m / 1.91e-5)
    hf_m = (fin_od_m - od_m) / 2.0
    sf_m = fin_pitch_m - fin_thk_m
    h_air = (0.134 * (re_d ** 0.681) * (0.71 ** (1.0 / 3.0)) * ((sf_m / hf_m) ** 0.2) * ((sf_m / fin_thk_m) ** 0.1134)) * 0.0271 / od_m
    k_fin = WHITELIST_MATERIALS[fin_mat_key]["k_w_mk"]
    k_tube = WHITELIST_MATERIALS[tube_mat_key]["k_w_mk"]
    m_fin = math.sqrt(max(1e-9, 2.0 * h_air / (k_fin * fin_thk_m)))
    phi = (fin_od_m / od_m - 1.0) * (1.0 + 0.35 * math.log(fin_od_m / od_m))
    m_ro_phi = m_fin * (od_m / 2.0) * phi
    eta_f = math.tanh(m_ro_phi) / m_ro_phi if m_ro_phi > 1e-6 else 1.0
    eta_o = 1.0 - (fin_sides_area_m2 / total_area_m2) * (1.0 - eta_f)
    fin_ratio = total_area_m2 / (math.pi * od_m * total_tube_len_m)
    r_wall = (od_m * math.log(od_m / id_m)) / (2.0 * k_tube)
    u_ext = 1.0 / ((1.0 / (eta_o * h_air)) + 1.8e-4 + fin_ratio * (3.5e-5 + r_wall + (od_m / id_m) * (0.9e-4 + 1.0 / 4500.0)))
    dp_air_pa = rows * 18.93 * (re_d ** -0.316) * ((pt_eff / od_m) ** -0.927) * 1.127 * (u_max ** 2)

    return {
        "tube_material": WHITELIST_MATERIALS[tube_mat_key]["label"],
        "fin_material": WHITELIST_MATERIALS[fin_mat_key]["label"],
        "tubes_per_row": tubes_per_row,
        "total_tubes": total_tubes,
        "equivalent_fpi": round(25.4 / fin_pitch, 2),
        "total_tube_length_m": round(total_tube_len_m, 2),
        "theoretical_surface_area_m2": round(total_area_m2, 2),
        "bare_tube_mass_kg": round(tube_mass_kg, 2),
        "fin_mass_kg": round(fin_mass_kg, 2),
        "bare_core_total_mass_kg": round(bare_total, 2),
        "collar_and_ubend_allowance_kg": round(ubend_allowance_kg, 2),
        "assembled_unit_estimated_kg_range": [round(est_min_kg, 1), round(est_max_kg, 1)],
        "fin_efficiency_pct": round(eta_f * 100.0, 1),
        "overall_u_ext_at_2p8ms_w_m2k": round(u_ext, 2),
        "thermal_conductance_ua_kw_k": round((u_ext * total_area_m2) / 1000.0, 3),
        "estimated_air_dp_at_2p8ms_pa": round(dp_air_pa, 1),
        "shopfloor_cutlist": {
            "straight_tube_saw_cut_mm": round(face_w + 37.0, 1),
            "straight_tube_qty_pcs": total_tubes,
            "raw_6m_mill_bars_needed": math.ceil(total_tubes / max(1, int(6003.0 // (face_w + 40.0)))) if face_w <= 5960.0 else math.ceil((total_tubes * (face_w + 37.0)) / 6000.0),
            "return_180deg_ubend_qty": max(0, total_tubes - tubes_per_row),
            "header_feed_stubs_qty": 2 * tubes_per_row,
            "hydrotest_strength_mpa_g": 0.60,
        },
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
    hcl_raw = args.get("hcl_ppmv")

    p_h2o_mmhg = (h2o_pct / 100.0) * pressure_atm * 760.0
    p_so3_mmhg = (so3_ppm / 1e6) * pressure_atm * 760.0

    # Verhoff-Banchero (1974) 经典工程关联式（以 mmHg 为分压单位）
    inv_t_k = (
        0.002276
        - 0.00002943 * math.log(p_h2o_mmhg)
        - 0.0000858 * math.log(p_so3_mmhg)
        + 0.0000062 * math.log(p_h2o_mmhg) * math.log(p_so3_mmhg)
    )
    if h2o_pct >= 100.0 or so3_ppm > 10000.0 or inv_t_k <= 0:
        raise ValueError("Require 0 < h2o_vol_pct < 100 and 0 < so3_ppmv <= 10000.")
    t_dp_k = 1.0 / inv_t_k
    t_dp_c = t_dp_k - 273.15
    p_h2o_bar = (h2o_pct / 100.0) * pressure_atm * 1.01325
    p_so3_bar = (so3_ppm / 1e6) * pressure_atm * 1.01325
    t_okkes_c = 203.25 + 27.6 * math.log10(p_h2o_bar) + 10.83 * math.log10(p_so3_bar) + 1.06 * (max(1e-6, math.log10(p_so3_bar) + 8.0) ** 2.19)
    t_zn_c = 150.0 + 11.664 * math.log(p_so3_mmhg) + 8.1328 * math.log(p_h2o_mmhg) - 0.383226 * math.log(p_so3_mmhg) * math.log(p_h2o_mmhg)
    ln_rw = math.log(max(1e-9, (h2o_pct / 100.0) * pressure_atm * 101.325) / 0.61121)
    t_water_dp_c = (243.04 * ln_rw) / (17.625 - ln_rw)

    if t_dp_c < t_water_dp_c - 0.5:
        raise ValueError(
            f"Inputs (so3_ppmv={so3_ppm}, h2o_vol_pct={h2o_pct}) fall outside the valid Verhoff-Banchero "
            f"correlation domain (T_vb={t_dp_c:.2f} C < T_water_dp={t_water_dp_c:.2f} C - 0.5 C)."
        )
    if t_dp_c < t_water_dp_c:
        t_dp_c = t_water_dp_c
    t_hcl_dp_c: Optional[float] = None
    if hcl_raw is not None and hcl_raw != "":
        if isinstance(hcl_raw, bool) or not math.isfinite(float(hcl_raw)) or float(hcl_raw) < 0.0:
            raise ValueError(f"hcl_ppmv must be a finite number >= 0 (got {hcl_raw!r}).")
        if float(hcl_raw) > 0.0:
            hcl_val = _parse_positive_number(hcl_raw, "hcl_ppmv")
            p_hcl_mmhg = (hcl_val / 1e6) * pressure_atm * 760.0
            inv_hcl = 3.7368 - 0.1591 * math.log(p_h2o_mmhg) - 0.0326 * math.log(p_hcl_mmhg) + 0.00269 * math.log(p_h2o_mmhg) * math.log(p_hcl_mmhg)
            if inv_hcl <= 0.0:
                raise ValueError("HCl dew-point correlation diverged; check hcl_ppmv input.")
            t_hcl_dp_c = round(max(t_water_dp_c, (1000.0 / inv_hcl) - 273.15), 1)

    recommended_safe_wall_c = t_dp_c + 15.0
    risk_level = "EVALUATE_WALL_TEMP"
    material_guidance = (
        "For atmospheric (<0.1 MPa) sulfur-bearing flue-gas air preheater cold-end replacement modules, "
        "09CrCuSb (ND Steel, raw tube specs GB 150.2-2011 / NB/T 47019 / SH/T 3096; Cr 0.70–1.10%, Cu 0.25–0.45%, Sb 0.04–0.10%) "
        "outperforms 20# carbon steel and 304 stainless steel under condensing sulfuric acid dew-point duty."
    )
    wall_margin_c: Optional[float] = None
    if min_wall_c is not None and min_wall_c != "":
        if isinstance(min_wall_c, bool) or not math.isfinite(float(min_wall_c)):
            raise ValueError(f"min_metal_wall_temp_c must be a finite number (got {min_wall_c!r}).")
        min_wall_val = float(min_wall_c)
        wall_margin_c = round(min_wall_val - t_dp_c, 2)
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
        "okkes_1987_dew_point_c": round(t_okkes_c, 1),
        "zarenezhad_2009_dew_point_c": round(t_zn_c, 1),
        "pure_water_dew_point_c": round(t_water_dp_c, 1),
        "hcl_kiang_1981_dew_point_c": t_hcl_dp_c,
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



def _build_coil_envelope_r12_dxf(a_mm: float, b_mm: float, c_mm: float, d_mm: float, handing: str, od_mm: float) -> str:
    is_rh = handing.upper().startswith("RH")
    side_x0 = a_mm + 180.0
    ext_x = side_x0 + c_mm + 120.0
    ext_y = b_mm + 100.0
    hdr = [
        "0", "SECTION", "2", "HEADER",
        "9", "$ACADVER", "1", "AC1009",
        "9", "$MEASUREMENT", "70", "1",
        "9", "$LUNITS", "70", "2",
        "9", "$EXTMIN", "10", "-130.000", "20", "-110.000", "30", "0.0",
        "9", "$EXTMAX", "10", f"{ext_x:.3f}", "20", f"{ext_y:.3f}", "30", "0.0",
        "0", "ENDSEC",
        "0", "SECTION", "2", "TABLES",
        "0", "TABLE", "2", "LTYPE", "70", "1",
        "0", "LTYPE", "2", "CONTINUOUS", "70", "0", "3", "Solid", "72", "65", "73", "0", "40", "0.0",
        "0", "ENDTAB",
        "0", "TABLE", "2", "LAYER", "70", "4",
        "0", "LAYER", "2", "0", "70", "0", "62", "7", "6", "CONTINUOUS",
        "0", "LAYER", "2", "CASING", "70", "0", "62", "7", "6", "CONTINUOUS",
        "0", "LAYER", "2", "NOZZLES", "70", "0", "62", "3", "6", "CONTINUOUS",
        "0", "LAYER", "2", "ANNOTATIONS", "70", "0", "62", "7", "6", "CONTINUOUS",
        "0", "ENDTAB", "0", "ENDSEC",
        "0", "SECTION", "2", "BLOCKS", "0", "ENDSEC",
        "0", "SECTION", "2", "ENTITIES",
    ]
    ents: List[str] = []
    for x1, y1, x2, y2 in ((0, 0, a_mm, 0), (a_mm, 0, a_mm, b_mm), (a_mm, b_mm, 0, b_mm), (0, b_mm, 0, 0),
                           (side_x0, 0, side_x0 + c_mm, 0), (side_x0 + c_mm, 0, side_x0 + c_mm, b_mm),
                           (side_x0 + c_mm, b_mm, side_x0, b_mm), (side_x0, b_mm, side_x0, 0)):
        ents.extend(_dxf_line(float(x1), float(y1), float(x2), float(y2), "CASING", 7))
    if d_mm > b_mm:
        raise ValueError("J exceeds casing height. Review connection offsets before drawing.")
    ny1 = (b_mm - d_mm) / 2.0
    ny2 = ny1 + d_mm
    nx = a_mm + 45.0 if is_rh else -45.0
    ents.extend(_dxf_circle(nx, ny1, max(12.0, od_mm), "NOZZLES", 3))
    ents.extend(_dxf_circle(nx, ny2, max(12.0, od_mm), "NOZZLES", 3))
    ents.extend(_dxf_text(0.0, -45.0, 14.0, f"MAZELU Heat Exchange R12 SURVEY ONLY - CENTERED SYMBOLS, NOT FOR FABRICATION | A={a_mm:g}xB={b_mm:g}xC={c_mm:g} J={d_mm:g}mm ({'RH' if is_rh else 'LH'})", "ANNOTATIONS", 7))
    return "\n".join([*hdr, *ents, "0", "ENDSEC", "0", "EOF"]) + "\n"


def tool_build_no_drawing_coil_rfq(args: Dict[str, Any]) -> Dict[str, Any]:
    """为无原图按旧件定制替换的工业 AHU/蒸汽烘干机/空冷器盘管生成标准 工程测绘询盘包。"""
    a_mm = _parse_positive_number(args.get("a_casing_length_mm"), "a_casing_length_mm")
    b_mm = _parse_positive_number(args.get("b_casing_height_mm"), "b_casing_height_mm")
    c_mm = _parse_positive_number(args.get("c_casing_depth_mm"), "c_casing_depth_mm")
    d_mm = _parse_positive_number(args.get("d_connection_center_mm"), "d_connection_center_mm")
    def optional_text(key: str) -> str:
        return str(args.get(key) or "").strip() or "To confirm"

    handing = optional_text("connection_handing")
    fluid = optional_text("fluid_medium")
    od = args.get("tube_od_mm")
    tube_od_mm = None if od is None else _parse_positive_number(od, "tube_od_mm")
    od_text = "To confirm" if tube_od_mm is None else f"{tube_od_mm:g} mm"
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
        fpi = "FPI: To confirm"
    tube_mat = optional_text("tube_material")
    fin_mat = optional_text("fin_material")
    flange_std = optional_text("flange_standard")
    qty = "To confirm"
    if args.get("quantity") is not None:
        qty_num = _parse_positive_number(args["quantity"], "quantity")
        if not qty_num.is_integer():
            raise ValueError("quantity must be a positive integer")
        qty = str(int(qty_num))
    dest = optional_text("destination_country")

    rfq_text = (
        f"Subject: Quantity {qty} | Custom No-Drawing Replacement Coil RFQ ({a_mm:g}x{b_mm:g}x{c_mm:g} mm)\n\n"
        f"To: {PROJECT_COMPANY} ({CONTACT_EMAIL} / Tel. {CONTACT_PHONE})\n"
        f"1. Casing Envelope (A x B x C): {a_mm:g} mm (L) x {b_mm:g} mm (H) x {c_mm:g} mm (D)\n"
        f"2. Connection Center Distance (sheet J) & Handing: {d_mm:g} mm | {handing}\n"
        f"3. Fluid & Duty: {fluid}\n"
        f"4. Tube & Fin Target: OD {od_text} | {fpi} | Tube: {tube_mat} | Fin: {fin_mat}\n"
        f"5. Nozzle / Flange Connection: {flange_std}\n"
        f"6. Quantity & Destination: {qty} unit(s) -> {dest}\n"
        "7. Please confirm drawing review, individual pressure test records and material test reports.\n"
    )

    review = d_mm >= b_mm
    if review:
        rfq_text += ("REVIEW REQUIRED: J is at least casing height B. Confirm the reference edge, "
                     "same-side port offsets and any external headers before quoting.\n")
    extra_dxf: Dict[str, Any] = {"requires_offset_review": review}
    if review and args.get("include_approval_dxf_r12") is True:
        raise ValueError("J exceeds or equals casing height. Review external offsets.")
    if args.get("include_approval_dxf_r12") is True:
        if tube_od_mm is None or handing.split()[0].upper() not in ("LH", "RH"):
            raise ValueError("DXF requires tube_od_mm and connection_handing (LH or RH).")
        extra_dxf["approval_envelope_dxf_r12"] = _build_coil_envelope_r12_dxf(a_mm, b_mm, c_mm, d_mm, handing, tube_od_mm)
    return {
        "rfq_ready_text": rfq_text,
        **extra_dxf,
        "survey_checklist": [
            "Confirm LH vs RH connection handing while standing facing the airflow inlet.",
            "Measure A (casing length), B (casing height), C (casing depth), and J (vertical center spacing H minus I for a same-side pair). Sheet D is nozzle size.",
            "Measure flange OD, bolt-circle PCD, bolt count, and hole diameter (do not rely on DN alone).",
            "Attach 3 site photos: full face, header/nozzle side, and close-up fin spacing with a ruler.",
        ],
        "included_before_fabrication": "2D Approval Drawing for buyer sign-off prior to fabrication.",
        "available_on_request": [
            "Factory hydrostatic / pneumatic pressure-holding test record",
            "Mill Test Report (MTR)",
        ],
        "direct_workshop_contact": {
            "manufacturer": BRAND_EN,
            "export_entity": PROJECT_COMPANY,
            "domestic_entity": PROJECT_COMPANY,
            "project_company_id": "91320583MA1MKWGX7C",
            "measurement_guide": OFFICIAL_SITE + "custom-coil-replacement.html",
            "field_sheet": OFFICIAL_PORTAL_ROOT + "downloads/mazelu-coil-measurement-sheet-a4-en.pdf?rev=1.1",
            "workshop": WORKSHOP_ADDR,
            "open_supply_hub_id": OS_HUB_ID,
            "email": CONTACT_EMAIL,
            "telephone": CONTACT_PHONE,
            "whatsapp": None,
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
            "Check measurement_review before reporting candidates. Ties persist even with top_k=1; dimensions do not prove interchangeability."
        ),
        "annotations": _READONLY_TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": {
                "dn_mm": {
                    "type": "integer",
                    "enum": [25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300],
                    "description": "Nominal size designation, not a measured bore (DN25 to DN300).",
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
                "adjacent_hole_mm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "Optional center-to-center chord distance between two adjacent bolt holes in mm when the pipe blocks diagonal caliper measurement; requires bolt_count.",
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
            "Reference-only DXF in mm, no bore, never for fabrication. Explicit catalogue pattern "
            "for any DN25-DN300 heat-exchanger flange in HG, EN, ANSI, JIS, GOST, or ALL_5_OVERLAY."
        ),
        "annotations": _READONLY_TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "required": ["dn_mm", "standard"],
            "additionalProperties": False,
            "properties": {
                "dn_mm": {
                    "type": "integer",
                    "enum": [25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300],
                    "description": "Nominal flange diameter in mm (DN25 to DN300).",
                },
                "standard": {
                    "type": "string",
                    "enum": ["HG", "EN", "ANSI", "JIS", "GOST", "ALL_5_OVERLAY"],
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
                "hcl_ppmv": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "Optional flue-gas HCl concentration in ppmv (Kiang 1981 hydrochloric acid dew-point check; condensing HCl attacks both ND steel and stainless steel).",
                },
            },
        },
    },
    {
        "name": "build_no_drawing_coil_rfq",
        "description": (
            "Assemble a structured field-survey RFQ text and measurement verification checklist for custom "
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
                    "description": "Sheet J (H minus I), not nozzle size D: center-to-center spacing between vertically aligned header connections in mm (e.g. 820).",
                },
                "connection_handing": {
                    "type": "string",
                    "enum": ["LH", "RH", "LH (Left-Hand facing airflow)", "RH (Right-Hand facing airflow)"],
                    "description": "Side of the header connections when standing facing the air-entering face (LH or RH).",
                },
                "fluid_medium": {
                    "type": "string",
                    "description": "Tube-side heat transfer medium and operating duty (e.g. 'Saturated steam 0.08 MPa' or 'Chilled water 7/12 C').",
                },
                "tube_od_mm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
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
                    "description": "Target tube alloy (TP2 Copper, 304 Stainless Steel, 316L Stainless Steel, 20# Carbon Steel, or 09CrCuSb ND Steel).",
                },
                "fin_material": {
                    "type": "string",
                    "description": "Target fin strip material (e.g. Aluminum 1100, Copper, 304, 316L, or 09CrCuSb ND Steel).",
                },
                "flange_standard": {
                    "type": "string",
                    "description": "Verified nozzle/flange connection standard or threaded/plain-end pipe size (e.g. 'DN100 GOST 33259 PN16 OD=215mm').",
                },
                "quantity": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Number of replacement coil units requested.",
                },
                "destination_country": {
                    "type": "string",
                    "description": "Delivery country or region for export crating (ISPM-15) and shipping scope.",
                },
                "include_approval_dxf_r12": {
                    "type": "boolean",
                    "default": False,
                    "description": "Requires tube_od_mm and connection_handing. When true, includes a millimetre AutoCAD R12 (AC1009) survey schematic with centered nozzle symbols, not a fabrication drawing, as a DXF string.",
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


def handle_jsonrpc_request(msg: Any) -> Optional[Dict[str, Any]]:
    """处理单条 MCP JSON-RPC 2.0 请求消息并返回响应对象（通知消息返回 None）。"""
    if not isinstance(msg, dict):
        return {
            "jsonrpc": "2.0",
            "id": None,
            "error": {"code": -32600, "message": "Invalid Request: JSON-RPC message must be a JSON object."},
        }
    method = msg.get("method")
    req_id = msg.get("id")
    raw_params = msg.get("params")
    if raw_params is not None and not isinstance(raw_params, dict):
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32602, "message": "Invalid params: params must be a JSON object."},
        }
    params = raw_params or {}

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
        raw_args = params.get("arguments")
        if raw_args is not None and not isinstance(raw_args, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: arguments must be a JSON object."},
            }
        arguments = raw_args or {}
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
        if not isinstance(msg, dict):
            resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Invalid Request: JSON-RPC message must be a JSON object."},
            }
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
