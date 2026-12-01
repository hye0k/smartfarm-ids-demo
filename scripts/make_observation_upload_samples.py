"""Ten fictional single-observation JSON files for UI demonstration, never evaluation."""
from pathlib import Path
import json,zipfile,hashlib,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from nids.b_role.type_ensemble import TypeEnsemble
import pandas as pd
model=TypeEnsemble(ROOT.parent/'NIDS_B_실험/B_MLP_data.zip')
specs=[
 ('01_normal','정상 양방향 전송','Normal','SF-TEMP-01',[6,300000,220,18000,150,1000,980,1500,27,27,27,64240,65535]),
 ('02_ddos','DDoS 가정의 SYN 집중','ddos','SF-GW-01',[6,600000,10000,0,0,1000,0,60,2,2,0,64240,0]),
 ('03_scanning','서비스 탐색의 단일 SYN','scanning','SF-SRV-01',[6,60,1,0,0,0,0,60,2,2,0,1024,0]),
 ('04_dos','단일 서비스 부하 시나리오','dos','SF-WATER-01',[17,120000,2000,6000,100,1000,900,60,0,0,0,0,0]),
 ('05_password','인증 시도 시나리오의 한 연결','password','SF-SRV-01',[6,1800,20,2400,24,1500,1400,300,27,27,27,64240,65535]),
 ('06_backdoor','원격 연결 시나리오','backdoor','SF-GW-01',[6,6500,60,19000,90,12000,11900,1000,27,27,27,29200,28960]),
 ('07_injection','입력 공격 시나리오의 관련 통신','injection','SF-SRV-01',[6,4000,10,8000,12,120,110,1500,27,27,27,29200,28960]),
 ('08_xss','스크립트 공격 시나리오의 관련 통신','xss','SF-SRV-01',[6,2500,8,6000,10,80,70,1500,27,27,27,29200,28960]),
 ('09_mitm','중간 경로 변조를 가정한 통신','mitm','SF-SW-01',[6,5200,30,6100,32,600,580,1000,27,27,27,64240,65535]),
 ('10_ransomware','악성코드 관련 통신 시나리오','ransomware','SF-SRV-01',[6,90000,100,12000,70,4000,3900,1500,27,27,27,64240,65535]),
]
dest=ROOT/'frontend/demo/dist/observation-samples';dest.mkdir(exist_ok=True)
entries=[];predictions=[]
for name,title,label,device,values in specs:
 obs=dict(input_contract='single-observation-v1',observation_id='synthetic:'+name,device_id=device,
  observed_at='2026-12-01T12:00:00+09:00',profile='nf',synthetic=True,scenario=title,nids=dict(zip(model.features,values)),hids=None,
  target=dict(target_binary=int(label!='Normal'),attack_fine=label,label_scope='synthetic_scenario_assumption',empirically_verified=False),
  note='Fictional numeric example. Attack content/whole scenario is not reproduced or verified by these features.')
 path=dest/(name+'.json');path.write_text(json.dumps(obs,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 entries.append(dict(name=title,file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),target=label,device_id=device))
 pred=model.predict_frame(pd.DataFrame([obs['nids']])).iloc[0].to_dict();predictions.append(dict(file=path.name,fictional_target=label,actual_model_output=pred))
readme='관측 샘플 10개 사용 안내\n\n사이트에서 JSON 파일 하나를 선택한 뒤 분석 버튼을 누릅니다. 각 파일은 한 관측이며 장치 ID·시간·13개 네트워크 피처·가상 target을 포함합니다.\n\n모든 샘플은 가상으로 작성한 수치입니다. target은 시나리오 가정일 뿐 검증된 실제 정답이 아니며 모델 입력에 들어가지 않습니다. 모델 출력은 target과 다를 수 있습니다. 특히 XSS·Injection·MITM·랜섬웨어 내용이나 실행 여부를 이 숫자로 확인하는 것은 아닙니다. 본 샘플을 성능 평가 자료로 사용하지 않습니다.\n\nHIDS 지표는 없는 상태(hids=null)이므로 HIDS는 관측 없음입니다. 여러 파일을 하나의 배열로 합치지 말고 JSON 하나씩 사용합니다. 빈 필수 값은 0으로 채우지 않습니다.\n'
(dest/'사용안내.txt').write_text(readme,encoding='utf-8')
(dest/'catalog.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
with zipfile.ZipFile(dest/'관측_JSON_샘플_10개.zip','w',zipfile.ZIP_DEFLATED) as z:
 for entry in entries:z.write(dest/entry['file'],arcname=entry['file'])
 z.write(dest/'사용안내.txt',arcname='사용안내.txt')
out=ROOT.parent/'output/NIDS_관측_JSON_샘플_10개';out.mkdir(exist_ok=True)
import shutil
for p in dest.iterdir():shutil.copy2(p,out/p.name)
(out/'모델_실행결과_참고.json').write_text(json.dumps(predictions,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(samples=len(entries),folder=str(out),predictions=predictions),ensure_ascii=False))
