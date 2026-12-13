"""Embed only aggregate profiles in a portable offline explorer."""
from pathlib import Path
import pandas as pd

base = Path(__file__).resolve().parent
data = pd.read_csv(base/'results/explorer_groups.csv')
template = (base/'explorer_template.html.txt').read_text(encoding='utf-8')
assert template.count('/*GROUP_DATA*/[]') == 1
(base/'Profile_explorer.html').write_text(
    template.replace('/*GROUP_DATA*/[]', data.to_json(orient='records', double_precision=8)),
    encoding='utf-8')
