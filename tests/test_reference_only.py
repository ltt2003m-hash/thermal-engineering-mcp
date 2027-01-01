"""Reference flange files may describe a bolt pattern, never an inferred bore."""
import math
from pathlib import Path

import pytest

from mazelu_thermal_mcp.server import load_flange_records, tool_generate_flange_dxf as export


def entities(text):
    lines = text.splitlines()
    assert text.isascii() and len(lines) % 2 == 0
    current = None
    for key, val in zip(lines[::2], lines[1::2]):
        if key == '0':
            if current:
                yield current
            current = {key: val} if val in ('CIRCLE', 'TEXT') else None
        elif current:
            current[key] = val


def test_catalogue_is_drilling_reference_only():
    rows = load_flange_records()
    assert len(rows) == 60
    for row in rows:
        result = export(dict(dn_mm=row['dn_mm'], standard=row['standard']))
        items = list(entities(result['dxf_content']))
        labels = [x['1'] for x in items if x['0'] == 'TEXT']
        assert any('NOT FOR FABRICATION' in line for line in labels)
        assert any('BORE OMITTED' in line for line in labels)
        assert any(r'\U+4EC5' in line for line in labels)
        assert result['reference_only'] and result['bore_mm'] is None
        assert 'reference' in result['filename'] and '/' not in result['filename']
        circles = [x for x in items if x['0'] == 'CIRCLE']
        centers = [x for x in circles if float(x['10']) == float(x['20']) == 0]
        assert [float(x['40']) * 2 for x in centers] == [row['od_mm']]
        holes = [x for x in circles if x not in centers]
        assert len(holes) == row['bolt_count']
        for i, hole in enumerate(holes):
            a = (2*i+1) * math.pi / len(holes)
            assert float(hole['40'])*2 == row['bolt_hole_mm']
            for k, f in [('10',math.cos), ('20',math.sin)]:
                assert abs(float(hole[k])-row['pcd_mm']*f(a)/2) < 0.0001
    for dn in sorted({r['dn_mm'] for r in rows}):
        text = export(dict(dn_mm=dn, standard='ALL_5_OVERLAY'))['dxf_content']
        assert 'NOT FOR FABRICATION' in text and 'BORE OMITTED' in text and 'OVERLAY' in text
        keys = [(x['10'],x['20'],x['40']) for x in entities(text) if x['0']=='CIRCLE']
        assert len(keys) == len(set(keys))
        if dn == 100:
            assert (Path(__file__).resolve().parents[1]/'docs/mazelu-dn100-5std-overlay.dxf').read_text('ascii') == text


@pytest.mark.parametrize('args', [
    {'dn_mm':100}, {'dn_mm':100,'standard':''}, {'dn_mm':100,'standard':'1'},
    {'dn_mm':100,'standard':'E'}, {'dn_mm':100.0000001,'standard':'EN'},
    {'dn_mm':100,'standard':'EN','od_mm':218}, {'dn_mm':100,'standard':'EN','bore_mm':100},
    {'dn_mm':100,'standard':'EN\n0\nEOF'}, {'dn_mm':100,'standard':'HG/EN'},
])
def test_no_auto_standard_rounding_or_ignored_measurements(args):
    with pytest.raises(ValueError):
        export(args)
