"""Write the development selection after bounded validation experiments.

This is NOT the project's four-model freeze or a held-out evaluation.
"""
from pathlib import Path
import hashlib
import json
import pandas as pd
from summarize_mlp_experiments import collect

ROOT=Path(__file__).resolve().parents[1]


def main():
    frame=collect()
    selected=frame[frame.seed.eq(42)].sort_values(['binary_macro_f1','far'],ascending=[False,True]).iloc[0]
    confirmed=frame[frame.seed.eq(7)]
    if len(confirmed)!=1:raise ValueError('Expected one seed-7 confirmation, excluded from selection')
    confirmation=confirmed.iloc[0]
    selected_dir=ROOT/'runs'/selected.run_id
    config=json.loads((selected_dir/'training_config.json').read_text(encoding='utf-8'))
    other=json.loads((ROOT/'runs'/confirmation.run_id/'training_config.json').read_text(encoding='utf-8'))
    for key in ['hidden_dims','learning_rate','batch_size','max_epochs','patience','class_weight_power','weight_decay','train_rows','validation_rows']:
        if config[key]!=other[key]:raise ValueError('Confirmation changed more than seed: '+key)
    verification=json.loads((selected_dir/'reload_verification.json').read_text(encoding='utf-8'))
    if verification['status']!='passed' or verification['test_used'] or verification['farm_used']:
        raise ValueError('Missing saved-model verification')
    baseline=frame[frame.run_id.eq('b-nids-torch-20261124-01')].iloc[0]
    payload=dict(status='development_candidate_not_held_out_result',
        selection_rule='Among seed-42 runs, highest validation binary Macro-F1; tie -> lower FAR',
        selected_run=selected.run_id,relative_run_path='nids/runs/'+selected.run_id,
        settings={k:config[k] for k in ['hidden_dims','class_weight_power','weight_decay','learning_rate','batch_size','seed']},
        metrics=selected.to_dict(),confirmation=confirmation.to_dict(),
        confirmation_used_for_selection=False,
        delta_from_baseline_pp={k:100*(selected[k]-baseline[k]) for k in ['binary_macro_f1','far','attack_recall','type_accuracy']},
        test_used=False,farm_used=False,api_connected_to_site=False,
        artifact_hashes={name:hashlib.sha256((selected_dir/name).read_bytes()).hexdigest() for name in ['pipeline.joblib','model.pt','manifest.json','feature_contract.json']},
        limitations=['Repeated validation selection is optimistic; independent held-out evaluation remains pending',
            'FAR remains high and DoS recall weak',
            'The binary-selected wider model loses exact-type accuracy relative to run 04',
            'Seed confirmation is sensitivity analysis on the same validation, not independent testing'])
    (ROOT/'reports/b_pytorch_development_selection.json').write_text(json.dumps(payload,indent=2,allow_nan=False),encoding='utf-8')
    table=frame.copy()
    numeric=['accuracy','binary_macro_f1','far','attack_recall','type_accuracy']
    for name in numeric:table[name]=table[name].map(lambda v:f'{v*100:.2f}')
    lines=['# PyTorch MLP 개선 결과와 선택','',
        '모든 값은 반복 사용한 validation 결과다. test/Farm은 사용하지 않았다. 좋은 회차만 남기지 않고 전체 실험을 보존한다.','',
        '| 회차 | 가중치 power | 구조 | L2 | seed | Macro-F1 (%) | FAR (%) | 공격 Recall (%) | 유형 Accuracy (%) |',
        '|---|---|---|---|---|---|---|---|---|']
    for _,r in table.iterrows():
        lines.append(f"| {r.run_id.rsplit('-',1)[-1]} | {r.class_weight_power} | {r.hidden_dims} | {r.weight_decay} | {r.seed} | {r.binary_macro_f1} | {r.far} | {r.attack_recall} | {r.type_accuracy} |")
    lines += ['',f'개발 선택 모델: **{selected.run_id}**. seed-7 확인 실행은 선택 후보에서 제외했다.',
        '',f"기준 대비 이진 Macro-F1 {payload['delta_from_baseline_pp']['binary_macro_f1']:+.2f}pp, FAR {payload['delta_from_baseline_pp']['far']:+.2f}pp, 공격 Recall {payload['delta_from_baseline_pp']['attack_recall']:+.2f}pp.",
        '', '## 무엇이 좋아졌고 무엇이 남았나?', '',
        '가중치 차이를 없애 정상 오탐을 크게 줄였다. L2와 은닉층 확대의 추가 개선은 작고 유형별 절충이 있다. 05는 이진 주지표 기준 선택이고, 정확한 유형 이름이 중요하면 유형 Accuracy가 더 높은 04도 보존해 비교해야 한다. 선택 기준을 사후에 바꿔 하나가 모든 면에서 최고라고 하지 않는다.',
        '', '정상 오탐률은 여전히 높고 DoS 탐지 약점이 남는다. validation에 없는 Backdoor·극소수 MITM/Ransomware를 강한 검증으로 설명하지 않는다. 다른 seed의 결과가 다르면 그 변화도 공개한다.',
        '', '## 재현과 인계', '',
        '기존 01~06 실행 폴더는 유지한다. 선택된 모델의 전처리·가중치·manifest·관측별 점수·메모를 인계한다. PyTorch 모듈 nids/pytorch_mlp.py와 같은 클래스 순서가 필요하다. 학습/평가 파이프라인은 A의 다른 알고리즘 모델과 50:50 평균 가능한 형식을 유지한다.',
        '', '현재 선택 기록은 최종 시험 잠금이 아니다. 네 모델·규칙 고정 뒤 공통 평가기로 test/Farm을 열어야 하며 API·웹 연결도 별도 작업이다.']
    (ROOT.parent/'docs/B_PYTORCH_IMPROVEMENT_RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    for _,r in frame.iterrows():
        memo=ROOT/'runs'/r.run_id/'improvement_memo.md'
        memo.write_text(f"# {r.run_id}\n\n개발 validation 결과. seed={r.seed}, hidden={r.hidden_dims}, power={r.class_weight_power}, L2={r.weight_decay}.\n\n이진 Macro-F1 {r.binary_macro_f1*100:.2f}%, FAR {r.far*100:.2f}%, 공격 Recall {r.attack_recall*100:.2f}%, 유형 Accuracy {r.type_accuracy*100:.2f}%.\n\n전체 비교·선택·한계는 docs/B_PYTORCH_IMPROVEMENT_RESULTS.md와 노션 B 회차별 토글을 참조. test/Farm 미사용.\n",encoding='utf-8')
    print(json.dumps(payload,allow_nan=False))


if __name__=='__main__':main()
