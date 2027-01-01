import json
import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_reference_geometry_and_exports(tmp_path):
    source = ROOT / "workbench" / "build.py"
    ctx = runpy.run_path(str(source))
    data = json.loads(ctx["data"])
    assert len(data["rows"]) == len(data["files"]) == 60
    assert len({(r["standard"],r["dn_mm"]) for r in data["rows"]}) == 60
    for row, drawing in zip(data["rows"],data["files"]):
        assert "NOT FOR FABRICATION" in drawing and "BORE OMITTED" in drawing
        assert "NOMINAL_BORE" not in drawing
        assert "AC1009" in drawing and drawing.rstrip().endswith("EOF")
        circles = drawing.split("\nCIRCLE\n")[1:]
        holes = [c for c in circles if abs(float(c.split("\n40\n",1)[1].splitlines()[0])*2-row["bolt_hole_mm"]) < 0.001]
        assert len(holes) == row["bolt_count"]
        for c in holes:
            x,y = [float(c.split(f"\n{k}\n",1)[1].splitlines()[0]) for k in (10,20)]
            assert abs((x*x+y*y)**0.5*2-row["pcd_mm"]) < 0.002
    subprocess.run([sys.executable,str(source),str(tmp_path)],check=True)
    pages=list(tmp_path.rglob("*.html"))
    assert len(pages)==4
    for page in pages:
        html=page.read_text(encoding="utf-8")
        assert "Kunshan Mazelu Machinery Technology Co., Ltd." in html
        assert "https://www.wxjnhr.com/"+page.relative_to(tmp_path).as_posix() in html
        if page.name=="flange-match-dxf.html":
            assert 'id="confirmPattern"' in html and "NOMINAL_BORE" not in html
            assert html.count("NOT FOR FABRICATION") >= 60
        assert 'id="example"' in html and 'id="brief"' in html

