"""E1_7f_export.ipynb 생성기: 선택한 7개 피처 LightGBM을 학습해 웹 형식(E1.json과 같은 구조)으로 내보낸다."""
import json, pathlib
HERE = pathlib.Path(__file__).parent
cells = []
def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(keepends=True)})
def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n").splitlines(keepends=True)})
md(r"""
# E1 7개 피처 모델 내보내기
`E1_feature_eda.ipynb`에서 학습·검증 규칙으로 고른 7개 피처(TSLPI · POLI · NICE · PRI · CPUNR · Status · CPU)로
팀 E1과 같은 LightGBM을 학습하고, 웹 런타임이 읽는 `E1.json`과 같은 구조로 내보냅니다.
- 시험 결과가 EDA 실행 결과(TP 6,002 / FN 3,329 / FP 29 / TN 4,052)와 다르면 멈춥니다.
- 결과물: `e1_7f_bundle.zip` = `E1-7f.json`(웹 형식 모델) + `E1-7f_parity.json`(시험 행 번호·점수) + `E1-7f_test.json`(지표)
""")
code(r"""
import hashlib, json, pathlib, urllib.request, zipfile, joblib, numpy as np, pandas as pd
URL = 'https://huggingface.co/datasets/SilverDragon9/UNSW_TON-IoT_Train_Test_OS_Datasets/resolve/main/Train_Test_Linux_process.csv?download=true'
DATA = pathlib.Path('Train_Test_Linux_process.csv')
if not DATA.exists(): urllib.request.urlretrieve(URL, DATA)
assert hashlib.sha256(DATA.read_bytes()).hexdigest() == '63a878f944bea1d3347da7335833738d3e616fe3db41157330d3bb0dc3f23f7e'
import lightgbm, sklearn; print('lightgbm', lightgbm.__version__, '| sklearn', sklearn.__version__)
""")
code("%%writefile e1_feature_eda.py\n" + (HERE / 'e1_feature_eda.py').read_text(encoding='utf-8'))
code(r"""
import warnings; warnings.filterwarnings('ignore')
import importlib, e1_feature_eda as E; importlib.reload(E)
SELECTED = ['TSLPI', 'POLI', 'NICE', 'PRI', 'CPUNR', 'Status', 'CPU']
EXPECTED = {'TP': 6002, 'FN': 3329, 'FP': 29, 'TN': 4052}
df, y = E.load(DATA)
split, check = E.team_split(df); assert all(a and b for a, b in check.values()), check
tr, va, te = split['train'], split['validation'], split['test']
pipe, val = E.fit_eval_validation(df, y, split, SELECTED)
scores = pipe.predict_proba(df.iloc[te][SELECTED])[:, 1]
test = E.metrics(y[te], scores, val['threshold'])
test['per_type_recall'] = {k: round(v, 4) for k, v in E.per_type_recall(df, y, te, scores, val['threshold']).items()}
print('validation', {k: round(v, 4) for k, v in val.items()})
print('test', {k: (round(v, 4) if isinstance(v, float) else v) for k, v in test.items()})
assert {k: test[k] for k in EXPECTED} == EXPECTED, 'EDA 실행 결과와 다릅니다'
""")
code(r"""
joblib.dump(pipe, 'E1-7f.joblib'); model_sha = hashlib.sha256(pathlib.Path('E1-7f.joblib').read_bytes()).hexdigest()
pre = pipe.named_steps['preprocess']; model = pipe.named_steps['model']
num = pre.transformers_[0][2]; cat = pre.transformers_[1][2]
scale = pre.named_transformers_['number'].named_steps['scale']; enc = pre.named_transformers_['category'].named_steps['encode']
policy = {'channel': 'E1', 'model': 'lgbm_raw_7f', 'feature_mode': 'raw', 'threshold': val['threshold'], 'validation_target_far': 0.05,
          'threshold_reference': 'validation max Macro-F1 subject to validation FAR <= 5% (same rule as E1)',
          'score_meaning': 'classifier score, not calibrated incident probability', 'attack_type': None,
          'raw_required_fields': SELECTED, 'history_rows_required': 1, 'source': 'Train_Test_Linux_process.mirror.csv',
          'model_sha256': model_sha, 'feature_selection': 'HIDS/reports/20261213_e1_feature_eda (post-hoc; train/validation rules only)'}
artifact = {'policy': policy, 'numeric': list(num), 'median': pre.named_transformers_['number'].named_steps['missing'].statistics_.tolist(),
            'mean': scale.mean_.tolist(), 'scale': scale.scale_.tolist(), 'categorical': list(cat),
            'categories': [list(map(str, c)) for c in enc.categories_],
            'trees': [t['tree_structure'] for t in model.booster_.dump_model()['tree_info']]}
pathlib.Path('E1-7f.json').write_text(json.dumps(artifact), encoding='utf-8')
raw = df.iloc[te][SELECTED].astype(object).where(lambda d: d.notna(), None)
parity = {'test_rows': [int(i) for i in te], 'labels': [int(v) for v in y[te]], 'scores': [float(s) for s in scores],
          'raw': raw.to_dict('list'), 'threshold': val['threshold']}
pathlib.Path('E1-7f_parity.json').write_text(json.dumps(parity, default=str), encoding='utf-8')
E.write_json('E1-7f_test.json', {'validation': val, 'test': test, 'features': SELECTED, 'model_sha256': model_sha})
with zipfile.ZipFile('e1_7f_bundle.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for f in ['E1-7f.json', 'E1-7f_parity.json', 'E1-7f_test.json']: z.write(f)
print({f: pathlib.Path(f).stat().st_size for f in ['E1-7f.json', 'E1-7f_parity.json', 'E1-7f_test.json', 'e1_7f_bundle.zip']})
print('dims', len(num) + sum(len(c) for c in enc.categories_), '| trees', len(artifact['trees']), '| sha', model_sha)
""")
code(r"""
# 같은 7개 피처로 Random Forest (팀 E1 기준선 rf_raw와 같은 설정·같은 기준 규칙)
rf12_pipe, rf12_val = E.fit_eval_validation(df, y, split, E.FEATURES, 'rf')
rf12 = E.metrics(y[te], rf12_pipe.predict_proba(df.iloc[te][E.FEATURES])[:, 1], rf12_val['threshold'])
print('RF 12 test (team baseline check):', {k: round(rf12[k], 4) for k in ('accuracy', 'recall', 'far', 'macro_f1')})
rf_pipe, rf_val = E.fit_eval_validation(df, y, split, SELECTED, 'rf')
rf_scores = rf_pipe.predict_proba(df.iloc[te][SELECTED])[:, 1]
rf = E.metrics(y[te], rf_scores, rf_val['threshold'])
rf['per_type_recall'] = {k: round(v, 4) for k, v in E.per_type_recall(df, y, te, rf_scores, rf_val['threshold']).items()}
for name, m in [('RF 7', rf), ('LGBM 7', test)]:
    print(name, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()})
E.write_json('E1-7f_test.json', {'lgbm7': {'validation': val, 'test': test}, 'rf7': {'validation': rf_val, 'test': rf},
                                 'rf12_check': rf12, 'features': SELECTED, 'model_sha256': model_sha})
with zipfile.ZipFile('e1_7f_bundle.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for f in ['E1-7f.json', 'E1-7f_parity.json', 'E1-7f_test.json']: z.write(f)
""")
code(r"""
from google.colab import files
files.download('e1_7f_bundle.zip')
""")
nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
(HERE / 'E1_7f_export.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding='utf-8')
print('written', len(cells))
