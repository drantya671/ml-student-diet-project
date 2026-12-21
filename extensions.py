"""Compare dietary outcomes, inspect boundaries and test feature sensitivity."""
import itertools
import numpy as np
import pandas as pd
from analyze import VIEWS, ari, fit, prepare, sqdist


def compare_emissions(frame):
    """Resample within each fixed group. No refitting or causal interpretation."""
    rng = np.random.default_rng(413)
    out = []
    for key in ['F3 - F2', 'P2 - P1', 'within F1', 'within F2', 'within F3']:
        if key == 'F3 - F2':
            first, second = frame.Food == 3, frame.Food == 2
        else:
            mask = (frame.Food == int(key[-1])) if key.startswith('within') else frame.Food > 0
            first, second = mask & (frame.Purchasing == 2), mask & (frame.Purchasing == 1)
        x, y = [frame.loc[m, 'GHGE intensity'].to_numpy() for m in (first, second)]
        diff = x.mean() - y.mean()
        rep = rng.choice(x, (5000, len(x))).mean(1) - rng.choice(y, (5000, len(y))).mean(1)
        lo, hi = np.quantile(rep, [.025, .975])
        out.append(dict(contrast=key, n_first=len(x), n_second=len(y), mean_first=x.mean(),
                        mean_second=y.mean(), difference=diff, lower=lo, upper=hi))
    return pd.DataFrame(out)


def diagnostic_tables(frame, out):
    """Examine how each input and the choice of k affect food assignments."""
    cols = VIEWS['Food']
    x = prepare(frame[cols].to_numpy(float), 'Food')
    lab = frame.Food.to_numpy()
    rows = []
    for j, col in enumerate(cols):
        alternate = fit(np.delete(x, j, axis=1), 3, 41)
        rows.append(dict(omitted=col, ARI=ari(lab, alternate)))
    pd.DataFrame(rows).sort_values('ARI').to_csv(out/'feature_sensitivity.csv', index=False)
    two = fit(x, 2, 41)
    high = max((0, 1), key=lambda h: frame.loc[two == h, 'Vegetables'].mean())
    alt = np.where(two == high, 'Higher vegetable mean', 'Lower vegetable mean')
    pd.crosstab(frame.Food, alt).to_csv(out/'food_two_vs_three.csv')
    dist = np.sqrt(sqdist(x, x))
    np.fill_diagonal(dist, 0)
    profiles = []
    for f in (1, 2, 3):
        part = frame.loc[lab == f]
        own = dist[np.ix_(lab == f, lab == f)].sum(1) / (len(part) - 1)
        other = np.min([dist[np.ix_(lab == f, lab == g)].mean(1)
                        for g in (1, 2, 3) if g != f], axis=0)
        sil = (other - own) / np.maximum(own, other)
        profiles.append(dict(Food=f, n=len(part), mean_silhouette=sil.mean(),
                             negative=int((sil < 0).sum()), negative_share=(sil < 0).mean(),
                             q25=part['GHGE intensity'].quantile(.25),
                             median=part['GHGE intensity'].median(),
                             q75=part['GHGE intensity'].quantile(.75)))
    pd.DataFrame(profiles).to_csv(out/'food_boundaries.csv', index=False)


def build(frame, out):
    """Write the interval, sensitivity, and explorer summary tables."""
    compare_emissions(frame).to_csv(out/'emissions_contrasts.csv', index=False)
    diagnostic_tables(frame, out)
    # Only aggregate records are used in the offline explorer.
    measures = ['GHGE intensity', 'GHGE daily', 'PANDiet', 'Vegetables', 'Pulses', 'Meat']
    rows = []
    for f, k, p, clean in itertools.product(range(4), range(3), range(3), range(2)):
        part = frame[~frame.Flagged] if clean else frame
        for col, code in [('Food', f), ('Kitchen', k), ('Purchasing', p)]:
            if code:
                part = part.loc[part[col] == code]
        row = dict(Food=f, Kitchen=k, Purchasing=p, unflagged_only=clean, n=len(part))
        row.update(part[measures].mean().to_dict())
        for col, count in [('Food', 3), ('Kitchen', 2), ('Purchasing', 2)]:
            for j in range(1, count+1):
                row[col[0]+str(j)] = int((part[col] == j).sum())
        rows.append(row)
    pd.DataFrame(rows).to_csv(out/'explorer_groups.csv', index=False)
