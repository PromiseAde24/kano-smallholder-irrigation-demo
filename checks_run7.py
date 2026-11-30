"""Checks for run 7 (labels v12): reproduces the Colab spatial CV and adds
location-only and NDVI-threshold baselines, Wilson intervals, exact McNemar tests,
error analysis, a paired learning-curve comparison and an embedding-to-NDVI ridge check.
Usage: python checks_run7.py <labels_csv> <learning_curves_csv> <out_dir>
Use scikit-learn 1.6.x to reproduce the Colab fold assignment exactly."""
import sys, json
import numpy as np, pandas as pd
from scipy.stats import binomtest
from sklearn.model_selection import GroupKFold
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.linear_model import LogisticRegression, RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, f1_score, r2_score

labels_csv, lc_csv, out = sys.argv[1], sys.argv[2], sys.argv[3]
df = pd.read_csv(labels_csv)
df['class'] = df['class'].astype(int)
df['block'] = (np.floor(df['lon'] / 0.02).astype(int).astype(str) + '_'
               + np.floor(df['lat'] / 0.02).astype(int).astype(str))
S2 = ['dry_B2', 'dry_B3', 'dry_B4', 'dry_B8', 'dry_B11', 'dry_B12', 'wet_B2', 'wet_B3', 'wet_B4', 'wet_B8',
      'wet_B11', 'wet_B12', 'dry_ndvi', 'wet_ndvi', 'ndvi_diff']
EMB = [f'A{i:02d}' for i in range(64)]
FS = {'Sentinel-2 seasonal': S2, 'AlphaEarth embeddings': EMB, 'Check: location only': ['lon', 'lat']}
MODELS = {
    'Random forest': lambda: RandomForestClassifier(n_estimators=300, random_state=0, n_jobs=-1),
    'k-nearest neighbours': lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5)),
    'Logistic regression': lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
}
y, groups = df['class'].to_numpy(), df['block'].to_numpy()
splits = list(GroupKFold(n_splits=5).split(df, y, groups))

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / d
    return c - h, c + h

def cv_pred(cols, make_model):
    X = df[cols].to_numpy(); pred = np.empty_like(y)
    for tr, te in splits:
        pred[te] = make_model().fit(X[tr], y[tr]).predict(X[te])
    return pred

def threshold_pred():
    x = df['dry_ndvi'].to_numpy(); pred = np.empty_like(y); chosen = []
    for tr, te in splits:
        cands = np.unique(x[tr]); best, bt = -1, None
        for t in cands:
            acc = accuracy_score(y[tr], np.where(x[tr] > t, 0, 1))
            if acc > best: best, bt = acc, t
        chosen.append(bt); pred[te] = np.where(x[te] > bt, 0, 1)
    return pred, chosen

rows, preds = [], {}
for fs, cols in FS.items():
    for m, mk in MODELS.items():
        if fs.startswith('Check') and m != 'Random forest':
            continue
        p = cv_pred(cols, mk); preds[(fs, m)] = p
        k = int((p == y).sum()); lo, hi = wilson(k, len(y))
        rows.append({'Features': fs, 'Model': m, 'Errors': len(y) - k, 'Overall accuracy': k / len(y),
                     'CI low': lo, 'CI high': hi, 'Macro F1': f1_score(y, p, average='macro'),
                     'F1, irrigated': f1_score(y, p, labels=[0], average='macro'),
                     'Missed irrigated': int(((y == 0) & (p == 1)).sum()),
                     'False alarms': int(((y == 1) & (p == 0)).sum())})
p, chosen = threshold_pred(); preds[('NDVI threshold', '-')] = p
k = int((p == y).sum()); lo, hi = wilson(k, len(y))
rows.append({'Features': 'Check: one January-March NDVI threshold', 'Model': '-', 'Errors': len(y) - k,
             'Overall accuracy': k / len(y), 'CI low': lo, 'CI high': hi,
             'Macro F1': f1_score(y, p, average='macro'), 'F1, irrigated': f1_score(y, p, labels=[0], average='macro'),
             'Missed irrigated': int(((y == 0) & (p == 1)).sum()), 'False alarms': int(((y == 1) & (p == 0)).sum())})
res = pd.DataFrame(rows).round(3); res.to_csv(f'{out}/checks_run7.csv', index=False)
print(res.to_string()); print('threshold per fold', np.round(chosen, 3))

def mcnemar(a, b):
    ra, rb = preds[a] == y, preds[b] == y
    only_a, only_b = int((ra & ~rb).sum()), int((~ra & rb).sum())
    pv = binomtest(only_a, only_a + only_b, 0.5).pvalue if only_a + only_b else 1.0
    return only_a, only_b, pv
pairs = [(('AlphaEarth embeddings', m), ('Sentinel-2 seasonal', m)) for m in MODELS] + \
        [(('AlphaEarth embeddings', 'Random forest'), ('NDVI threshold', '-')),
         (('Sentinel-2 seasonal', 'Random forest'), ('NDVI threshold', '-'))]
mc = []
for a, b in pairs:
    oa, ob, pv = mcnemar(a, b)
    mc.append({'A': ' / '.join(a), 'B': ' / '.join(b), 'Right only with A': oa, 'Right only with B': ob, 'p (exact)': round(pv, 3)})
mc = pd.DataFrame(mc); mc.to_csv(f'{out}/mcnemar_run7.csv', index=False); print(mc.to_string())

# Errors table
err = df[['lon', 'lat', 'class', 'dry_ndvi', 'wet_ndvi', 'ndvi_diff']].copy()
for key in [('Sentinel-2 seasonal', 'Random forest'), ('AlphaEarth embeddings', 'Random forest'), ('NDVI threshold', '-')]:
    err[f'pred {key[0]}'] = preds[key]
mask = (err.iloc[:, -3:].to_numpy() != y[:, None]).any(1)
err[mask].round(4).to_csv(f'{out}/errors_run7.csv', index=False)
print(err[mask].round(3).to_string())

# Sample description
xy = df[['lon', 'lat']].to_numpy(); kmx, kmy = 111.32 * np.cos(np.radians(11.65)), 110.6
d = np.sqrt(((xy[:, None, 0] - xy[None, :, 0]) * kmx) ** 2 + ((xy[:, None, 1] - xy[None, :, 1]) * kmy) ** 2)
np.fill_diagonal(d, np.inf); nn = d.min(1)
desc = {'n': len(df), 'per class': df['class'].value_counts().sort_index().to_dict(),
        'lon range': [round(df.lon.min(), 3), round(df.lon.max(), 3)], 'lat range': [round(df.lat.min(), 3), round(df.lat.max(), 3)],
        'blocks': int(df.block.nunique()), 'median points per block': float(df.groupby('block').size().median()),
        'nn median km': round(float(np.median(nn)), 2), 'share nn < 0.3 km': round(float((nn < 0.3).mean()), 3),
        'irrigated dry_ndvi median': round(float(df.loc[y == 0, 'dry_ndvi'].median()), 3),
        'not irrigated dry_ndvi median': round(float(df.loc[y == 1, 'dry_ndvi'].median()), 3),
        'irrigated with dry_ndvi < 0.30': int(((y == 0) & (df.dry_ndvi < 0.30)).sum()),
        'not irrigated with dry_ndvi > 0.30': int(((y == 1) & (df.dry_ndvi > 0.30)).sum()),
        'irrigated dry_ndvi min/max': [round(float(df.loc[y == 0, 'dry_ndvi'].min()), 3), round(float(df.loc[y == 0, 'dry_ndvi'].max()), 3)],
        'not irrigated dry_ndvi min/max': [round(float(df.loc[y == 1, 'dry_ndvi'].min()), 3), round(float(df.loc[y == 1, 'dry_ndvi'].max()), 3)]}
print(json.dumps(desc, indent=1)); json.dump(desc, open(f'{out}/sample_run7.json', 'w'), indent=1)

# Paired learning curve
lc = pd.read_csv(lc_csv)
w = lc.pivot_table(index=['Labels per class', 'Repeat'], columns='Features', values='Macro F1').reset_index()
w['diff'] = w['AlphaEarth embeddings'] - w['Sentinel-2 seasonal']
g = w.groupby('Labels per class').agg(
    emb_mean=('AlphaEarth embeddings', 'mean'), emb_p10=('AlphaEarth embeddings', lambda s: s.quantile(0.1)),
    s2_mean=('Sentinel-2 seasonal', 'mean'), s2_p10=('Sentinel-2 seasonal', lambda s: s.quantile(0.1)),
    diff_mean=('diff', 'mean'), emb_wins=('diff', lambda s: (s > 0).mean()), ties=('diff', lambda s: (s == 0).mean()),
    s2_wins=('diff', lambda s: (s < 0).mean())).round(3)
g.to_csv(f'{out}/learning_curve_paired_run7.csv'); print(g.to_string())

# What the embeddings capture: ridge from 64 bands to seasonal NDVI, same spatial folds
cap = {}
for target in ['dry_ndvi', 'wet_ndvi', 'ndvi_diff']:
    t = df[target].to_numpy(); pr = np.empty_like(t)
    for tr, te in splits:
        pr[te] = RidgeCV(alphas=np.logspace(-3, 3, 13)).fit(df[EMB].to_numpy()[tr], t[tr]).predict(df[EMB].to_numpy()[te])
    cap[target] = round(r2_score(t, pr), 3)
    if target == 'dry_ndvi':
        dry_pred = pr
for c in (0, 1):
    cap[f'dry_ndvi R2 within class {c}'] = round(r2_score(df.loc[y == c, 'dry_ndvi'], dry_pred[y == c]), 3)
corr = df[EMB].corrwith(df['dry_ndvi']).abs().sort_values(ascending=False)
cap['top band'] = corr.index[0]; cap['top band |r|'] = round(float(corr.iloc[0]), 3)
print(cap); json.dump(cap, open(f'{out}/embedding_ndvi_run7.json', 'w'), indent=1)

# Figures: sample layout and NDVI by class; embedding-predicted vs observed dry-season NDVI
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, axes = plt.subplots(1, 2, figsize=(11.5, 5), gridspec_kw={'width_ratios': [1, 1.1]})
for c, col, lab in [(1, 'grey', 'Not irrigated (1)'), (0, 'tab:green', 'Irrigated (0)')]:
    d = df[y == c]; axes[0].scatter(d.lon, d.lat, s=20, c=col, edgecolor='k', linewidth=0.3, label=lab)
axes[0].set_xlim(8.25, 8.65); axes[0].set_ylim(11.45, 11.85); axes[0].set_aspect('equal')
axes[0].set_xlabel('Longitude (°E)'); axes[0].set_ylabel('Latitude (°N)')
axes[0].set_title(f'Sample: {len(df)} points, {df.block.nunique()} blocks'); axes[0].legend(fontsize=8, loc='lower left')
rng = np.random.default_rng(0)
for c, col in [(0, 'tab:green'), (1, 'grey')]:
    v = df.loc[y == c, 'dry_ndvi']; axes[1].scatter(v, c + rng.uniform(-0.18, 0.18, len(v)), s=16, c=col, edgecolor='k', linewidth=0.3)
axes[1].axvspan(min(chosen), max(chosen), color='tab:red', alpha=0.25); axes[1].axvline(max(chosen), color='tab:red', lw=1)
axes[1].text(max(chosen) + 0.007, 0.5, f'NDVI threshold chosen\non training folds\n({min(chosen):.3f}–{max(chosen):.3f})', color='tab:red', fontsize=8, va='center')
axes[1].set_yticks([0, 1]); axes[1].set_yticklabels(['Irrigated', 'Not irrigated']); axes[1].set_ylim(1.5, -0.5)
axes[1].set_xlabel('Median NDVI, January–March 2023'); axes[1].set_title('Dry-season greenness by class'); axes[1].grid(axis='x', alpha=0.3)
plt.tight_layout(); plt.savefig(f'{out}/label_check_run7.png', dpi=150); plt.close()
fig, ax = plt.subplots(figsize=(5.2, 5))
for c, col, lab in [(1, 'grey', 'Not irrigated'), (0, 'tab:green', 'Irrigated')]:
    m = y == c; ax.scatter(df.loc[m, 'dry_ndvi'], dry_pred[m], s=16, c=col, edgecolor='k', linewidth=0.3, label=lab)
ax.plot([-0.2, 0.8], [-0.2, 0.8], 'k--', lw=0.8); ax.set_xlim(-0.2, 0.8); ax.set_ylim(-0.2, 0.8); ax.set_aspect('equal')
ax.set_xlabel('Observed January–March NDVI (Sentinel-2)'); ax.set_ylabel('Predicted from the 64 embedding bands')
ax.set_title(f"Embeddings track dry-season greenness\n(ridge regression, spatial blocks, R² = {cap['dry_ndvi']:.2f})", fontsize=10)
ax.legend(fontsize=8, loc='upper left'); ax.grid(alpha=0.3)
plt.tight_layout(); plt.savefig(f'{out}/embedding_ndvi_run7.png', dpi=150); plt.close()
