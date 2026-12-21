"""Check the supplied study's saved tables and links between analysis and report."""
from pathlib import Path
import numpy as np
import pandas as pd
from analyze import ari, fit, metrics, sqdist
from make_explorer import build as build_explorer

base = Path(__file__).resolve().parent
root = base / 'results'


def read(name):
    """Read a saved results table by its name without the .csv extension."""
    return pd.read_csv(root / (name + '.csv'))


def verify():
    """Check saved outputs against cohort totals, toy cases, and regeneration."""
    # A toy example with known group memberships and hand-calculated distances.
    points = np.array([[0.], [1.], [9.], [10.]])
    labels = fit(points, 2, seed=41)
    assert ari(labels, [1, 1, 0, 0]) == 1
    assert np.isclose(ari(labels, [1, 0, 1, 0]), -.5)
    result = metrics(points, labels, np.sqrt(sqdist(points, points)))
    assert np.isclose(result['silhouette'], 1 - .5 * (1/9.5 + 1/8.5))
    assert np.isclose(result['CH'], 162)
    a = read('assignments')
    assert len(a) == a.ID.nunique() == 582 and a.Flagged.sum() == 184
    profiles = read('profiles')
    for col in ['Food', 'Kitchen', 'Purchasing']:
        p = profiles.loc[profiles['view'] == col]
        assert a[col].value_counts().sort_index().tolist() == p.n.tolist()
        models = read('models')
        pool = models[(models['view'] == col) & (models.method == 'k-means') &
                      (models.smallest >= .05 * len(a))]
        assert len(p) == pool.loc[pool.silhouette.idxmax(), 'k']
    for _, pair in read('overlap').iterrows():
        x, y = pair['first'], pair['second']
        assert np.isclose(ari(a[x], a[y]), pair.ARI)
        tab = read('counts_' + x + '_' + y)
        assert np.array_equal(tab.iloc[:, 1:].values, pd.crosstab(a[x], a[y]).values)
    profiles = read('food_boundaries')
    assert profiles.negative.sum() == 40
    assert np.isclose(np.average(profiles.mean_silhouette, weights=profiles.n), .17724798972662484)
    transition = read('food_two_vs_three')
    assert np.array_equal(transition.iloc[:, 1:].sum(axis=1), profiles.n)
    assert len(read('feature_sensitivity')) == 7
    contrasts = read('emissions_contrasts')
    assert np.allclose(contrasts.mean_first - contrasts.mean_second, contrasts.difference)
    assert (contrasts.lower <= contrasts.difference).all() and (contrasts.upper >= contrasts.difference).all()
    assert np.allclose(contrasts.difference, [-1.8382, -.0863, .3195, -.2951, -.1963], atol=.0001)
    groups = read('explorer_groups')
    assert len(groups) == 72 and not groups.isna().any().any()
    assert not groups.duplicated(['Food', 'Kitchen', 'Purchasing', 'unflagged_only']).any()
    for _, row in groups.iterrows():
        part = a[~a.Flagged] if row.unflagged_only else a
        for field in ('Food', 'Kitchen', 'Purchasing'):
            if row[field]:
                part = part.loc[part[field] == row[field]]
        assert row.n == len(part)
        for key in ('F1', 'F2', 'F3', 'K1', 'K2', 'P1', 'P2'):
            field = dict(F='Food', K='Kitchen', P='Purchasing')[key[0]]
            assert row[key] == (part[field] == int(key[1])).sum()
    assert (base / 'docs' / 'Student_diet_profiles.pdf').read_bytes().startswith(b'%PDF')
    html = (base / 'docs' / 'Profile_explorer.html').read_text(encoding='utf-8')
    template = (base / 'explorer_template.html.txt').read_text(encoding='utf-8')
    assert html == build_explorer(groups, template), 'Regenerate the explorer from the saved results.'
    print('Checks passed for the algorithms, model selection, group counts, contrasts and 72 explorer selections.')


if __name__ == '__main__':
    verify()
