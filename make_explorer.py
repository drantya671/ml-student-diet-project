"""Build the offline profile explorer from the aggregate CSV."""
from pathlib import Path
from string import Template
from xml.etree import ElementTree as ET

import pandas as pd

ROOT = Path(__file__).resolve().parent
KEYS = ['Food', 'Kitchen', 'Purchasing', 'unflagged_only']
MEASURES = [
    ('GHGE intensity', 'Emissions intensity', 'kg CO₂e / 2,000 kcal', 2),
    ('GHGE daily', 'Daily emissions', 'kg CO₂e / day', 2),
    ('PANDiet', 'Nutrient adequacy', 'PANDiet points', 1),
    ('Vegetables', 'Vegetables', 'g / 2,000 kcal', 0),
    ('Pulses', 'Pulses', 'g / 2,000 kcal', 1),
    ('Meat', 'Selected meats', 'g / 2,000 kcal', 1),
]
GROUPS = [
    ('Food', [('F1', 'Low produce'), ('F2', 'Mixed'), ('F3', 'Plant-rich')]),
    ('Cooking', [('K1', 'Lower scores'), ('K2', 'Higher scores')]),
    ('Purchasing', [('P1', 'Lower uptake'), ('P2', 'Higher uptake')]),
]


def mini_plot(selected, reference, limit):
    """Fixed zero-based scale for each measure; labels are in the table."""
    svg = ET.Element('svg', viewBox='0 0 120 18', **{'aria-hidden': 'true'})
    ET.SubElement(svg, 'rect', x='1', y='5', width='117', height='8', fill='#edf2f5')
    ET.SubElement(svg, 'rect', x='1', y='5', width=f'{117 * selected / limit:.2f}',
                  height='8', fill='#32536B')
    x = f'{1 + 117 * reference / limit:.2f}'
    ET.SubElement(svg, 'line', x1=x, x2=x, y1='2', y2='16', stroke='#9a592e',
                  **{'stroke-width': '2'})
    return ET.tostring(svg, encoding='unicode')


def render(data, caps, key):
    f, k, p, clean = key
    s, ref = data.loc[key], data.loc[(0, 0, 0, clean)]
    n, total = int(s.n), int(ref.n)
    small = '<p class="note">Fewer than 30 students. Treat these averages with caution.</p>' if n < 30 else ''
    rows = []
    for field, name, unit, d in MEASURES:
        a, b = s[field], ref[field]
        rows.append(f'<tr><th scope="row">{name}<small>{unit}</small></th>'
                    f'<td>{a:.{d}f}</td><td>{b:.{d}f}</td>'
                    f'<td class="plot">{mini_plot(a, b, caps[field])}</td></tr>')
    member_sections = []
    for title, groups in GROUPS:
        members = []
        for i, (code, label) in enumerate(groups):
            count = int(s[code])
            head = f'<th scope="rowgroup" rowspan="{len(groups)}">{title}</th>' if i == 0 else ''
            members.append(f'<tr>{head}<th scope="row">{code} · {label}</th>'
                           f'<td>{count}</td><td>{count / n:.1%}</td></tr>')
        member_sections.append('<tbody>' + ''.join(members) + '</tbody>')
    left, right = (data.loc[(f, k, group, clean)] for group in (1, 2))
    caution = ' One of these groups has fewer than 30 students.' if min(left.n, right.n) < 30 else ''
    target = 'All unflagged' if clean else 'All students'
    return (
        f'<p class="count"><b>{n} of {total}</b> students ({n / total:.1%})</p>{small}'
        '<h2>Average values</h2><table><thead><tr><th>Measure</th><th class="num">Selected</th>'
        f'<th class="num">{target}</th><th class="plot">Comparison</th></tr></thead><tbody>{"".join(rows)}</tbody></table>'
        '<p class="note">The bar shows the selected mean; the brown line shows the reference. '
        'Each measure uses its own fixed scale, starting at zero. Selected meats include red meat, pork, processed meat and offal.</p>'
        '<h2>Profile breakdown</h2><table><thead><tr><th>Dimension</th><th>Profile</th><th class="num">n</th>'
        f'<th class="num">Share</th></tr></thead>{"".join(member_sections)}</table>'
        '<h2>Purchasing comparison</h2><p>Keeping the food and cooking filters fixed, emissions intensity was '
        f'{left["GHGE intensity"]:.2f} for P1 (n = {int(left.n)}) and '
        f'{right["GHGE intensity"]:.2f} for P2 (n = {int(right.n)}) kg CO₂e / 2,000 kcal.'
        f'{caution} This is a descriptive comparison, not a causal effect.</p>'
    )


def build(frame, template):
    """Validate all 72 aggregate states and render a self-contained HTML page."""
    data = frame.set_index(KEYS, verify_integrity=True)
    expected = {(f, k, p, c) for f in range(4) for k in range(3) for p in range(3) for c in range(2)}
    assert set(data.index) == expected and (data.n > 0).all()
    for _, groups in GROUPS:
        assert data[[code for code, _ in groups]].sum(axis=1).eq(data.n).all()
    caps = {field: float(data[field].max()) * 1.04 for field, *_ in MEASURES}
    states = '\n'.join(f'<template id="s-{"-".join(map(str, key))}">{render(data, caps, key)}</template>'
                       for key in sorted(expected))
    return Template(template).substitute(default=render(data, caps, (3, 0, 0, 0)), states=states)


if __name__ == '__main__':
    frame = pd.read_csv(ROOT / 'results/explorer_groups.csv')
    template = (ROOT / 'explorer_template.html.txt').read_text(encoding='utf-8')
    output_dir = ROOT / 'docs'
    output_dir.mkdir(exist_ok=True)
    (output_dir / 'Profile_explorer.html').write_text(build(frame, template), encoding='utf-8')
