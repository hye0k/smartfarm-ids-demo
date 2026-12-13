"""E1_feature_eda.ipynb 생성기. 사용법: python build_notebook.py"""
import json, pathlib
HERE = pathlib.Path(__file__).parent
cells = []
def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(keepends=True)})
def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n").splitlines(keepends=True)})

md(r"""
# E1 호스트 HIDS — EDA와 피처 줄이기

팀 E1(LightGBM, CMD 묶음 분할)과 **같은 데이터·분할·모델 설정·기준 규칙**으로, 12개 피처 중 쓸모없는 것을 줄여도 되는지 확인합니다.

## 미리 정한 규칙 (결과를 보고 바꾸지 않음)
1. **EDA와 필터는 학습 구간만** 봅니다.
   - A. 한 값이 학습 행의 99.5% 이상이면 제거 (거의 상수)
   - A'. 라벨과의 정보량(MI)이 0.001 bit 미만이면 제거
   - B. 숫자 피처끼리 |순위상관| ≥ 0.95면 정보량이 작은 쪽 제거
2. **하나씩 빼 보기(backward elimination)는 검증 구간만** 봅니다. 매 단계 빼도 검증 Macro-F1이 가장 덜 떨어지는 피처를 뺍니다.
3. **선택:** 검증 Macro-F1이 최고값(12개 전체 포함)보다 0.005 이내인 **가장 작은 조합**.
4. **기준값:** 팀 E1과 같은 규칙 (검증 오경보율 ≤ 5%에서 Macro-F1 최대).
5. **시험은 선택을 파일로 잠근 뒤 한 번만** 봅니다. 12개 전체는 팀 결과(TP 5,990 / FN 3,341 / FP 23 / TN 4,058)와 같아야 합니다.
6. **진단(선택에 쓰지 않음):** Status를 뺀 모델. Status `0` 값이 DoS·DDoS·Injection에만 있어 수집 흔적일 수 있기 때문입니다.

**주의:** 12개 전체 모델의 시험 결과는 이미 알려져 있습니다. 이 실험의 선택은 학습·검증만 썼지만, 사후 분석이라는 점은 함께 밝혀야 합니다.
""")

code(r"""
import hashlib, json, pathlib, urllib.request, numpy as np, pandas as pd
URL = 'https://huggingface.co/datasets/SilverDragon9/UNSW_TON-IoT_Train_Test_OS_Datasets/resolve/main/Train_Test_Linux_process.csv?download=true'
DATA = pathlib.Path('Train_Test_Linux_process.csv')
if not DATA.exists():
    urllib.request.urlretrieve(URL, DATA)
print('rows file sha256 ok:', hashlib.sha256(DATA.read_bytes()).hexdigest() == '63a878f944bea1d3347da7335833738d3e616fe3db41157330d3bb0dc3f23f7e')
import lightgbm, sklearn; print('lightgbm', lightgbm.__version__, '| sklearn', sklearn.__version__)
""")

module = (HERE / 'e1_feature_eda.py').read_text(encoding='utf-8')
code("%%writefile e1_feature_eda.py\n" + module)

code(r"""
import importlib, e1_feature_eda as E; importlib.reload(E)
OUT = pathlib.Path('e1_eda_out'); OUT.mkdir(exist_ok=True)
df, y = E.load(DATA)
split, check = E.team_split(df)
print('split (rows ok, sha ok):', check)
assert all(a and b for a, b in check.values()), '팀 E1 분할과 다릅니다. 멈춥니다.'
tr, va, te = split['train'], split['validation'], split['test']
""")

md("## 1. EDA (학습 구간)")
code(r"""
prof = E.profile(df.iloc[tr], y[tr])
assoc = E.associations(df.iloc[tr])
conf = E.label_conflicts(df, y)
pd.set_option('display.width', 200)
display(prof.round(4))
print({k: v for k, v in conf.items() if k != 'attack_rows_identical_to_normal'})
print('attack rows identical to a normal row:', {k: round(v, 3) for k, v in conf['attack_rows_identical_to_normal'].items()})
""")

md("## 2. 필터 규칙 A·B")
code(r"""
filt = E.filter_steps(prof, assoc)
print('removed:', filt['removed']); print('kept:', filt['kept'])
E.fig_profile(prof, filt, OUT / 'fig1_profile.png'); E.fig_category_by_type(df, OUT / 'fig2_status_state.png'); E.fig_assoc(assoc, OUT / 'fig3_association.png')
""")

md("## 3. 검증 구간에서 하나씩 빼 보기")
code(r"""
import time; t0 = time.time()
_, full_val = E.fit_eval_validation(df, y, split, E.FEATURES)
print('all 12 (validation):', {k: round(v, 4) for k, v in full_val.items()})
path = E.backward_elimination(df, y, split, filt['kept'])
chosen, best = E.choose(path, full_val['macro_f1'])
for p in path: print(p['n'], f"-{p['removed']}" if p['removed'] else 'start', f"F1 {p['macro_f1']:.4f} AUC {p['roc_auc']:.4f} recall {p['recall']:.4f} FAR {p['far']:.4f}")
print('best', round(best, 4), '| chosen', chosen['n'], chosen['features'], f'({time.time()-t0:.0f}s)')
_, nostatus_val = E.fit_eval_validation(df, y, split, [f for f in E.FEATURES if f != 'Status'])
print('diagnostic no-Status (validation):', {k: round(v, 4) for k, v in nostatus_val.items()})
E.fig_backward(path, chosen, full_val, OUT / 'fig4_backward.png')
lock = {'rule': E.RULE, 'filter': filt, 'full_validation': full_val, 'path': path, 'chosen': chosen, 'best_validation_macro_f1': best,
        'diagnostic_no_status_validation': nostatus_val}
assert not (OUT / 'selection_lock.json').exists() or json.loads((OUT / 'selection_lock.json').read_text())['chosen']['features'] == chosen['features']
E.write_json(OUT / 'selection_lock.json', lock); print('locked before test')
""")

md("## 4. 시험 (한 번만)")
code(r"""
assert not (OUT / 'test.json').exists(), '시험을 이미 봤습니다.'
sets = {'all12': E.FEATURES, 'selected': chosen['features'], 'diag_no_status': [f for f in E.FEATURES if f != 'Status']}
test = {}
for name, feats in sets.items():
    pipe, vm = E.fit_eval_validation(df, y, split, feats)
    s = pipe.predict_proba(df.iloc[te][feats])[:, 1]
    m = E.metrics(y[te], s, vm['threshold']); m['per_type_recall'] = E.per_type_recall(df, y, te, s, vm['threshold']); m['features'] = feats
    test[name] = m
    print(name, len(feats), {k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items() if k not in ('per_type_recall', 'features')})
    print('   per type:', {k: round(v, 3) for k, v in m['per_type_recall'].items()})
print('team match:', {k: test['all12'][k] for k in E.TEAM_TEST} == E.TEAM_TEST)
E.write_json(OUT / 'test.json', test)
E.fig_indistinguishable(conf, test['all12']['per_type_recall'], OUT / 'fig5_indistinguishable.png')
""")

md("## 5. 요약 (복사용)")
code(r"""
summary = {'filter_removed': filt['removed'], 'full_val': full_val,
           'path': [{k: p[k] for k in ('n', 'removed', 'macro_f1', 'roc_auc', 'recall', 'far', 'threshold')} for p in path],
           'chosen': chosen['features'], 'nostatus_val': nostatus_val, 'test': test,
           'conflicts': conf, 'profile': prof.to_dict('records')}
print('SUMMARY_JSON_START'); print(json.dumps(summary, default=float)); print('SUMMARY_JSON_END')
from IPython.display import Image, display
for f in sorted(OUT.glob('fig*.png')): display(Image(str(f), width=800))
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
(HERE / 'E1_feature_eda.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding='utf-8')
print('written', len(cells), 'cells')
