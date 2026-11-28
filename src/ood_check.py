"""Independent extension: out-of-range check before trusting a crop recommendation.
Rebuilds the group's Random Forest (same settings) and measures how many real LDD
soil points fall outside the training ranges that the group pipeline silently clips."""
import sys, json, xml.etree.ElementTree as ET
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score

TRAIN, CLIM, SOIL, OUT = sys.argv[1:5]
FEATS = ['N','P','K','temperature','humidity','ph','rainfall']
THAI = ['rice','maize','coconut','coffee','banana','mango','papaya','watermelon','muskmelon','orange','mungbean','blackgram']

# 1. retrain the group model (StandardScaler + RF 100 trees, random_state 42, stratified 80/20)
df = pd.read_csv(TRAIN)
X = pd.get_dummies(df.drop(columns=['label']), drop_first=True).astype(float)
y = df['label']
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
sc = StandardScaler().fit(Xtr)
rf = RandomForestClassifier(n_estimators=100, random_state=42).fit(sc.transform(Xtr), ytr)
pred = rf.predict(sc.transform(Xte))
print(f'Rebuilt RF test accuracy {accuracy_score(yte,pred):.4f}, macro F1 {f1_score(yte,pred,average="macro"):.4f}')
lo, hi = df[FEATS].min(), df[FEATS].max()

# 2. Thai soil points with rainy-season weather from nearest TMD station (same as group notebook)
raw = pd.read_csv(SOIL, encoding='utf-8-sig', low_memory=False)
bad = {'no_coords','off_land','far_from_province','value_out_of_range','date_future'}
flags = raw.qa_flags.fillna('').str.split(';')
ok = (raw[['ph','om_pct','p_mg_kg','k_mg_kg']].notna().all(axis=1) & ~flags.apply(lambda f: bool(bad & set(f)))
      & raw.lat.between(5,21) & raw.lon.between(97,106))
s = raw[ok].reset_index(drop=True)
rows = []
for st in ET.parse(CLIM).getroot().iter('StationClimateNormal'):
    nv = st.find('NormalValue'); el = nv.find('Element')
    rows.append(dict(station=st.findtext('StationName'), lat=pd.to_numeric(st.findtext('Latitude'), errors='coerce'),
                     lon=pd.to_numeric(st.findtext('Longitude'), errors='coerce'), element=el.text,
                     vals=[pd.to_numeric(c.text, errors='coerce') for c in nv if c.tag.startswith('ValueOn')]))
clim = pd.DataFrame(rows).dropna(subset=['lat'])
def wide(n):
    d = clim[clim.element == n].drop_duplicates('station').set_index('station'); return pd.DataFrame(d.vals.tolist(), index=d.index)
T, H, R = wide('Mean Dry-bulb Temperature'), wide('Mean Relative Humidity'), wide('Total Rainfall')
stn = clim.drop_duplicates('station').set_index('station')[['lat','lon']]
stn = stn.loc[stn.index.intersection(T.dropna().index).intersection(H.dropna().index).intersection(R.dropna().index)]
def hav(a1,o1,a2,o2):
    a1,o1,a2,o2 = map(np.radians,(a1,o1,a2,o2))
    return 6371*2*np.arcsin(np.sqrt(np.sin((a2-a1)/2)**2+np.cos(a1)*np.cos(a2)*np.sin((o2-o1)/2)**2))
idx = np.empty(len(s), int)
for i in range(0, len(s), 20000):
    D = hav(s.lat.values[i:i+20000,None], s.lon.values[i:i+20000,None], stn.lat.values[None], stn.lon.values[None]); idx[i:i+20000] = D.argmin(1)
sid = stn.index[idx]; m = [4,5,6,7,8,9]
F = pd.DataFrame({'N': s.om_pct*20, 'P': s.p_mg_kg, 'K': s.k_mg_kg, 'temperature': T.loc[sid, m].mean(axis=1).values,
                  'humidity': H.loc[sid, m].mean(axis=1).values, 'ph': s.ph, 'rainfall': R.loc[sid, m].mean(axis=1).values})
print(f'Soil points used: {len(F):,}')

# 3. the extension: count how many inputs are outside the training range
out = (F[FEATS] < lo) | (F[FEATS] > hi)
n_out = out.sum(axis=1)
by_feat = (out.mean()*100).round(1)
levels = pd.cut(n_out, [-1,0,1,7], labels=['In range (0 inputs)','Partly out (1 input)','Far out (2+ inputs)'])
summary = levels.value_counts().reindex(levels.cat.categories)
res = {'n_points': int(len(F)), 'pct_out_by_feature': by_feat.to_dict(),
       'levels': {k: [int(v), round(100*v/len(F),1)] for k, v in summary.items()},
       'training_range': {f: [float(lo[f]), float(hi[f])] for f in FEATS}}

# 4. top-1 confidence of the (clipped) prediction, by level: does the model still look confident?
rng = np.random.default_rng(42); samp = rng.choice(len(F), size=min(20000, len(F)), replace=False)
Fc = F.iloc[samp][FEATS].clip(lo, hi, axis=1)
Xs = pd.DataFrame(0.0, index=Fc.index, columns=X.columns); Xs[FEATS] = Fc.values
Xs['location_CHIANG MAI' if 'location_CHIANG MAI' in Xs else Xs.columns[-1]] = 0  # location left at the reference level
P = rf.predict_proba(sc.transform(Xs)); mask = np.array([c in THAI for c in rf.classes_], float)
P = P*mask; P = P/np.clip(P.sum(1, keepdims=True), 1e-9, None)
top1 = P.max(1); lv = levels.iloc[samp].values
conf = pd.DataFrame({'level': lv, 'top1': top1}).groupby('level', observed=True).top1.agg(['count','mean', lambda v: (v>=0.70).mean()])
conf.columns = ['points','mean_top1','share_clear(>=0.70)']
res['confidence_sample'] = conf.round(3).reset_index().to_dict(orient='records')

# 5. three worked examples with the new rule
ex = pd.DataFrame([
    dict(case='A: typical central plain field', N=60, P=40, K=40, temperature=28.0, humidity=78, ph=6.5, rainfall=180),
    dict(case='B: high-potassium soil',         N=60, P=40, K=320, temperature=28.0, humidity=78, ph=6.5, rainfall=180),
    dict(case='C: acid, high-P soil',            N=30, P=210, K=260, temperature=27.0, humidity=80, ph=3.2, rainfall=200)])
Xe = pd.DataFrame(0.0, index=ex.index, columns=X.columns); Xe[FEATS] = ex[FEATS].clip(lo, hi, axis=1).values
Pe = rf.predict_proba(sc.transform(Xe))*mask; Pe = Pe/Pe.sum(1, keepdims=True)
out_rows = []
for i, r in ex.iterrows():
    o = [f for f in FEATS if r[f] < lo[f] or r[f] > hi[f]]
    top = np.argsort(-Pe[i])[:3]
    out_rows.append(dict(case=r.case, out_inputs=o, top3=[(rf.classes_[j], round(float(Pe[i, j]), 2)) for j in top]))
res['examples'] = out_rows
json.dump(res, open(OUT, 'w'), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
