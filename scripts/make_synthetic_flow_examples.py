"""Create illustrative single-flow inputs and declared scenario targets, not empirical truth."""
import json,sys
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from nids.b_role.type_ensemble import TypeEnsemble

out=ROOT.parent/'output/NIDS_가상_단일플로우';out.mkdir(exist_ok=True)
model=TypeEnsemble(ROOT.parent/'NIDS_B_실험/B_MLP_data.zip','nf')
definitions=[
 ('normal',0,'Normal','정상 파일 전송을 가정한 양방향 TCP 플로우',
  [6,300000,220,18000,150,1000,980,1500,27,27,27,64240,65535]),
 ('ddos',1,'ddos','여러 공격원이 있다고 가정한 TCP SYN flood 중 한 출발지의 플로우',
  [6,600000,10000,0,0,1000,0,60,2,2,0,64240,0]),
 ('scanning',1,'scanning','서비스 탐색 과정의 응답 없는 단일 TCP SYN 플로우',
  [6,60,1,0,0,0,0,60,2,2,0,1024,0]),
]
rows=[];cases=[]
for name,target,category,story,values in definitions:
    features=dict(zip(model.features,values))
    row=dict(row_id='synthetic:'+name,**features,target_binary=target,attack_fine=category,label_scope='synthetic_scenario_assumption')
    rows.append(row)
    pd.DataFrame([row]).to_csv(out/(name+'_one_flow.csv'),index=False)
    prediction=model.predict_frame(pd.DataFrame([features])).iloc[0].to_dict()
    cases.append(dict(id=row['row_id'],synthetic=True,scenario=story,inputs=features,
        target=dict(target_binary=target,attack_fine=category,label_scope='synthetic_scenario_assumption',empirically_verified=False),
        actual_model_output=prediction))
pd.DataFrame(rows).to_csv(out/'all_three_flows.csv',index=False)
(out/'examples_with_targets.json').write_text(json.dumps(dict(
    note='Targets are author-declared fictional scenario labels, not independently verified ground truth. No tuning or selection by prediction.',
    profile='nf',threshold=model.threshold,model_system_sha256=model.system_sha256,cases=cases),ensure_ascii=False,indent=2),encoding='utf-8')
(out/'사용안내.txt').write_text('사이트의 CSV 파일 선택에서 normal_one_flow.csv, ddos_one_flow.csv, scanning_one_flow.csv 중 하나를 선택합니다. 입력 출처는 NF-ToN-IoT-v2 형식입니다. 단위를 확인하고 모델로 분석 실행을 누릅니다.\n\n각 CSV에는 13개 모델 입력과 별도 target_binary, attack_fine, label_scope가 있습니다. 모델은 명시된 13개 피처만 읽으며 target은 판정에 사용하지 않습니다.\n\n정상 target_binary=0, 공격 target_binary=1입니다. target은 가상 시나리오를 작성하면서 붙인 정답이며 실제 관측으로 검증한 정답이 아닙니다. 숫자 조합만으로 공격 종류가 보장되지 않으므로 모델이 다르게 판정할 수 있습니다. 특히 Scanning과 DDoS의 전체 양상은 한 플로우만으로 확인할 수 없습니다.\n\nexamples_with_targets.json에는 가상 target과 우리 고정 모델의 실제 출력이 각각 들어 있습니다. 학습·튜닝·성능 평가용 자료로 사용하지 않습니다. 단위는 바이트, 패킷 수, 지속시간 밀리초(ms), 윈도 바이트, 플래그 정수 비트값입니다.\n',encoding='utf-8')
print(json.dumps(cases,ensure_ascii=False))
