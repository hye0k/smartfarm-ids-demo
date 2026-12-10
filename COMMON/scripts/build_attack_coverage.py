"""Aggregate locked predictions and saved REL-PR parameters; never fit or tune.
Run from workspace: .venv_smartfarm/Scripts/python.exe smartfarm-ids-demo/COMMON/scripts/build_attack_coverage.py
Original CSV and saved research predictions are local prerequisites, not bundled datasets.
"""
from pathlib import Path
import hashlib,html,json,sys
import numpy as np
import pandas as pd

REPO=Path(__file__).resolve().parents[2]
WORK=REPO.parent
sys.path.insert(0,str(REPO/'HIDS/research/e2_hybrid_pr'))
import e2_anomaly as ea
from export_rel_pr import score_from_params


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pct(x):return f'{100*x:.4f}%' if 0 < x < 1 and round(100*x,2)==100 else f'{100*x:.2f}%'
def table(headers,rows):return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,row))+' |' for row in rows])
def conf(y,p):
 y=np.asarray(y)==1;p=np.asarray(p,bool)
 return {k:int(v.sum()) for k,v in dict(TP=y&p,FP=~y&p,FN=y&~p,TN=~y&~p).items()}


def main():
 sources={
  'nids_scenarios':WORK/'output/modeling/43_farm_transfer_20261202/scenario_results.csv',
  'nids_test':WORK/'output/modeling/43_farm_transfer_20261202/test_september_predictions.parquet',
  'host_csv':WORK/'output/hids_sources_20261208/Train_Test_Linux_process.mirror.csv',
  'host_predictions':WORK/'output/hids_independent_20261208/E1/test_predictions.csv.gz',
  'equipment_csv':WORK/'output/hids_sources_20261208/Smart-Farm-IDS.csv',
  'equipment_predictions':WORK/'output/hids_independent_20261208/E2/test_predictions.csv.gz',
  'relation_params':REPO/'HIDS/reports/20261210_hybrid_pr/rel_pr_params.json'}
 scenarios=pd.read_csv(sources['nids_scenarios']);nids=scenarios[scenarios.system.eq('nf_then_farm')&scenarios.scenario.ne('Normal')].copy()
 nrows=[]
 for _,v in nids.iterrows():nrows.append(dict(split=str(v.part),attack=str(v.scenario),attacks=int(v.attack_rows),detected=int(v.TP),missed=int(v.FN),recall=float(v.attack_recall)))
 ns=pd.read_parquet(sources['nids_test']);assert int(ns.nf_then_farm_prediction[ns.target_binary.eq(1)].sum())==192683
 assert sum(v['detected'] for v in nrows if v['split']=='test_september')==192683
 host=pd.read_csv(sources['host_csv']);hp=pd.read_csv(sources['host_predictions']);idx=hp.original_row.to_numpy(int)
 np.testing.assert_array_equal(hp.truth.to_numpy(),host.iloc[idx].label.to_numpy())
 hp['attack']=host.iloc[idx]['type'].astype(str).str.lower().to_numpy();hrows=[]
 for name,g in hp[hp.truth.eq(1)].groupby('attack'):
  hits=int(g.prediction.sum());hrows.append(dict(attack=name,attacks=len(g),detected=hits,missed=len(g)-hits,recall=hits/len(g)))
 assert sum(x['detected'] for x in hrows)==5990
 d,y=ea.load(sources['equipment_csv']);params=json.loads(sources['relation_params'].read_text(encoding='utf8'));scores=score_from_params(d,params)
 ep=pd.read_csv(sources['equipment_predictions']);ix=ep.original_row.to_numpy(int);np.testing.assert_array_equal(ep.truth.to_numpy(),y[ix]);truth=y[ix];sup=ep.prediction.to_numpy(bool);rel=scores[ix]>=1;union=sup|rel
 cm={name:conf(truth,p) for name,p in [('E2-SUP',sup),('REL-PR',rel),('HYBRID-PR',union)]}
 expected=json.loads((REPO/'HIDS/reports/20261210_hybrid_pr/metrics.json').read_text(encoding='utf8'))['test_confusion']
 for name,c in cm.items():assert all(c[k]==expected[name][k] for k in c),(name,c)
 mask=truth==1;overlap={k:int(v.sum()) for k,v in dict(both=mask&sup&rel,sup_only=mask&sup&~rel,rel_only=mask&~sup&rel,neither=mask&~sup&~rel).items()}
 erows=[]
 # Attack subtypes are not available: retain sequence IDs, not inferred attack labels.
 for a,b in ea.episodes(truth):
  if b-a<10:continue
  erows.append(dict(start_original_row=int(ix[a]),observations=int(b-a),sup_detected=int(sup[a:b].sum()),rel_detected=int(rel[a:b].sum()),hybrid_detected=int(union[a:b].sum()),hybrid_recall=float(union[a:b].mean())))
 assert sum(overlap.values())==4103
 assert overlap['rel_only']==1841 and overlap['sup_only']==269
 payload={'date':'2026-12-10','scope':'Aggregation of fixed outputs and saved parameters; no fit, threshold change, or fresh independent evaluation',
 'service_model_changed':True,'current_equipment_model':'HYBRID-PR','nids':nrows,'host':hrows,'equipment_confusion':cm,'equipment_attack_overlap':overlap,'equipment_runs_ge10':erows,
 'cross_layer_joint_dataset_available':False,'cross_layer_combined_recall':None,'equipment_research_post_hoc':True,
 'context':'Full original equipment sequence preceding context retained; synthetic experiments not rerun; row durations not verified seconds',
 'sources':{k:{'file':p.name,'sha256':sha(p)} for k,p in sources.items()}}
 out=REPO/'COMMON/submission/attack_coverage.json';out.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 blocks=[]
 def section(title,text,headers=None,rows=None):blocks.append((title,text,headers,rows))
 section('1. 변경 모델의 사용 판단','사용자 결정에 따라 HYBRID-PR을 현재 설비 경로에 연결했습니다. 기존 LightGBM과 저장 REL-PR의 OR 규칙이며 새 학습·기준 조정은 없습니다. 앞 30관측은 보류하고, 관계식은 원 코드대로 과거 잔차 900개 전까지 학습 중심값을 사용한 뒤 직전 최대 3,600관측 중앙값을 씁니다. 시험을 본 후 설계한 탐색 시제품이라는 한계를 유지합니다. 새 독립 자료와 현장 운영 검증은 남아 있습니다.')
 section('2. 현재 NIDS — Farm 공통 시험','현재 NF→Farm 43차 이진 모델의 공격 시나리오별 재현율입니다. 공격 이름을 맞춘 비율이 아니라 해당 시나리오의 공격 라벨 플로우를 공격으로 표시한 비율입니다. Farm09_2022 폴더 198,968행 중 공격 195,102행이며 캡처 시나리오 라벨입니다. ICMP는 24행뿐이므로 작은 표본의 수치를 일반화하지 않습니다.',
 ['시나리오','공격 관측','탐지','누락','공격 재현율'],[[x['attack'],f"{x['attacks']:,}",f"{x['detected']:,}",f"{x['missed']:,}",pct(x['recall'])] for x in nrows if x['split']=='test_september'])
 section('3. 현재 NIDS — 별도 공격 전용 구간','Farm10_2022 폴더 394,963행은 공격 라벨만 있는 추가 진단입니다. 앞 표의 공통 시험과 합치지 않으며 정상 오경보·정밀도·전체 운영 성능을 검증하는 구간이 아닙니다. 관측 수의 차이와 시나리오 라벨 한계를 유지합니다.',
 ['시나리오','공격 관측','탐지','누락','공격 재현율'],[[x['attack'],f"{x['attacks']:,}",f"{x['detected']:,}",f"{x['missed']:,}",pct(x['recall'])] for x in nrows if x['split']=='attack_only_october'])
 section('4. 현재 E1 호스트 — 공격 유형별 탐지','ToN-IoT Linux 프로세스 고정 시험 13,412행 중 공격 9,331행을 원본 type으로 묶었습니다. 모델 출력은 정상/공격이고 attack_type은 null입니다. 따라서 Injection 98.05%는 공격 이름을 식별한 성능이 아니라 Injection 표본을 악성으로 탐지한 비율입니다. NIDS와 다른 환경·표본이므로 직접 우열이나 결합 재현율로 읽지 않습니다.',
 ['원본 공격 라벨','공격 관측','탐지','누락','공격 재현율'],[[x['attack'],f"{x['attacks']:,}",f"{x['detected']:,}",f"{x['missed']:,}",pct(x['recall'])] for x in hrows])
 section('5. E2 설비 — 같은 시험에서 확인한 상호 보완','설비 원본에는 Normal/Attack만 있고 세부 공격 유형 정답은 없습니다. 아래는 같은 34,500행에서 기존 E2의 저장 예측과 REL-PR 저장 파라미터 출력을 행별 대조한 결과입니다. 두 점수의 가중합이 아니라 어느 쪽이든 경보면 경보인 설비 내부 OR 후보입니다. 모델을 다시 학습하거나 기준을 조정하지 않았습니다.',
 ['구성','공격 탐지 / 4,103','공격 누락','정상 오경보 / 30,397','정밀도','공격 재현율'],[[k,f"{v['TP']:,}",f"{v['FN']:,}",str(v['FP']),pct(v['TP']/(v['TP']+v['FP'])),pct(v['TP']/(v['TP']+v['FN']))] for k,v in cm.items()])
 section('6. 어느 쪽이 놓친 것을 다른 쪽이 잡았나','같은 설비 시험의 공격 관측 4,103행을 네 경우로 나눴습니다. REL-PR은 기존 E2가 놓친 3,807행 중 1,841행을 추가 탐지했습니다. 기존 E2도 REL-PR이 놓친 269행을 탐지했습니다. 이 범위에서는 실제 상호 보완을 확인했습니다. 다만 설계가 사후 탐색이므로 독립 검증된 개선 효과가 아닙니다.',
 ['공격 관측의 탐지 조합','관측 수'],[['둘 다 탐지',overlap['both']],['기존 E2만 탐지',overlap['sup_only']],['REL-PR만 탐지',overlap['rel_only']],['둘 다 누락',overlap['neither']]])
 section('7. 설비 공격 연속 구간별 결과','10관측 이상 이어진 공격 라벨 구간 5개입니다. 원본에 세부 유형이 없어 센서 조작·구동기 공격 이름을 정답으로 붙이지 않았습니다. 구간 내 한 건이라도 잡은 5/5와 모든 공격 행을 잡은 비율 52.08%는 다른 지표입니다. 짧은 공격 12행은 아래에서 제외되지만 앞의 전체 수치에는 포함합니다. 초 단위 길이로 확정하지 않습니다.',
 ['구간 시작 원본행(0 기준)','공격 관측 수','기존 E2 탐지','REL-PR 탐지','HYBRID-PR 탐지','구간 내 탐지율'],[[x['start_original_row'],x['observations'],x['sup_detected'],x['rel_detected'],x['hybrid_detected'],pct(x['hybrid_recall'])] for x in erows])
 section('8. NIDS·E1·E2 간 보완은 어디까지 말할 수 있나','NIDS는 통신 패턴, E1은 프로세스 활동, E2는 설비 관계·작동 변화를 봅니다. 서로 다른 관측 근거를 제공한다는 설계상의 보완은 설명할 수 있습니다. 그러나 같은 실제 공격을 동시 수집한 자료가 없어 NIDS가 놓친 특정 관측을 E1/E2가 잡았다는 수치와 세 IDS 결합 재현율은 아직 없습니다.',
 ['관측 영역','이번에 확인한 근거','남은 검증'],[['네트워크 Flood·스캔','Farm 시나리오별 NIDS 탐지율','동일 사건의 호스트·설비 누락 구조 미확인'],['호스트 활동','E1 공격별 탐지율, password·scanning·MITM 누락','다른 자료의 NIDS 수치로 해당 누락 구조를 직접 보완했다고 주장 불가'],['설비 값 관계·변화','같은 설비 시험에서 E2/REL-PR의 상호 누락 보완','실제 MITM·고장 원인·다른 농장 일반화 미검증']])
 section('9. 발표와 보고서에 쓸 수 있는 결론','“세 계층의 관측을 나란히 제공하여 분석가의 확인을 돕는다. 설비 내부에서는 같은 시험에서 기존 E2와 관계식 탐지기가 서로 다른 공격 관측을 잡는 상호 보완을 확인했다. 다만 이는 탐색적 결과이고, 네트워크·호스트·설비 전체의 교차 탐지 효과와 실제 공격 차단은 아직 검증하지 않았다.”\n\n탐지는 공격을 의심해 표시하는 기능이고 차단은 통신·장치 동작을 멈추는 기능입니다. 이 프로젝트는 자동 차단을 하지 않습니다. 합성 변조 실험의 탐지율은 실제 MITM 탐지율과 구분합니다. 고장에도 관계 경보가 발생할 수 있고, 관계를 유지한 위조·전체 재전송에는 취약합니다.')
 md='# 공격별 탐지 범위와 모델 보완 결과\n\n2026-12-10. 저장된 고정 예측·파라미터의 집계이며 새 학습·기준 선택을 하지 않았습니다.\n\n'
 for title,text,headers,rows in blocks:md+='## '+title+'\n\n'+text+'\n\n'+(table(headers,rows)+'\n\n' if headers else '')
 md+='## 자료와 재현\n\n- [기계 판독 집계·원본 체크섬](../submission/attack_coverage.json)\n- [집계 코드](../scripts/build_attack_coverage.py): 로컬 원본·고정 예측 파일이 필요합니다. 입력 경로는 코드 상단 sources를 참조합니다.\n- [NIDS 원본 비교](../../NIDS/models/farm_adapted/results.json) · [E1/E2 고정 시험](../../HIDS/reports/20261208_independent/final_test.json)\n- [REL-PR 파라미터·사후 설계 기록](../../HIDS/reports/20261210_hybrid_pr/README.md)\n'
 (REPO/'COMMON/docs/ATTACK_COVERAGE.md').write_text(md,encoding='utf8')
 body=''
 for title,text,headers,rows in blocks:
  body+='<section><h2>'+html.escape(title)+'</h2><p>'+html.escape(text).replace('\n\n','</p><p>')+'</p>'
  if headers:
   body+='<div class="scroll"><table><thead><tr>'+''.join('<th>'+html.escape(str(x))+'</th>' for x in headers)+'</tr></thead><tbody>'
   for row in rows:body+='<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in row)+'</tr>'
   body+='</tbody></table></div>'
  body+='</section>'
 page='''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>온실지킴 · 공격별 탐지와 보완 근거</title><style>body{font-family:system-ui,sans-serif;background:#f3f7f4;color:#183e32;line-height:1.75;margin:0}main{max-width:1100px;margin:auto;padding:28px 22px}header{padding:12px 0}section{background:white;padding:24px;border:1px solid #dce8df;border-radius:16px;margin:20px 0}h1{font-size:30px}h2{font-size:22px}table{border-collapse:collapse;width:100%;white-space:nowrap}td,th{padding:10px;border-bottom:1px solid #dce8df;text-align:left}th{background:#edf5ef}.scroll{overflow-x:auto}a{color:#17684f}.notice{background:#fff3d8;padding:16px;border-radius:12px}@media print{body{background:white}section{break-inside:avoid}}</style><main><header><a href="index.html">← 관측 화면</a> · <a href="plan.html">모델·데이터 안내</a><h1>공격별 탐지 범위와 보완 결과</h1><p>2026-12-10 · 실제 저장 예측 집계 · 현재 서비스와 탐색 연구를 구분합니다.</p><p class="notice">현재 웹의 E2는 HYBRID-PR을 실제 실행합니다. 시험 후 설계한 탐색 시제품이며, 여러 공격 징후를 관측하지만 세 IDS의 통합 탐지율이나 자동 차단을 입증한 결과는 아닙니다.</p></header>'''+body+'''<footer><a href="https://github.com/hye0k/smartfarm-ids-demo/blob/main/COMMON/docs/ATTACK_COVERAGE.md">GitHub 수치·코드·평가 범위</a></footer></main></html>'''
 (REPO/'WEB/dist/attack-coverage.html').write_text(page,encoding='utf8')
 print(json.dumps({'nids_attack_rows':len(nrows),'host_attack_types':len(hrows),'same_row_equipment_confusion':cm,'overlap':overlap,'long_runs':len(erows)},ensure_ascii=False))

if __name__=='__main__':main()
