"""Create an executed analysis notebook and report from the locked experiment43 outputs."""
from pathlib import Path
import json,sys,html,os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import nbformat
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/modeling/43_farm_transfer_20261202'
REPO=ROOT/'smartfarm-ids-demo'
sys.path.insert(0,str(REPO))
from NIDS.b_role.type_ensemble import TypeEnsemble

def main():
    result=json.loads((OUT/'results.json').read_text())
    plan=json.loads((OUT/'plan.json').read_text())
    systems=['NF_A_frozen','farm_only','nf_then_farm']
    rows=[{'system':s,**result['results']['test_september'][s]} for s in systems]
    table=pd.DataFrame(rows)
    table.to_csv(OUT/'comparison.csv',index=False)
    # Diagnostic only: use already locked models/thresholds; no reselection or retraining.
    raw=pd.read_parquet(REPO/'COMMON/data/team_v7/nids_farm_external/farm_external.parquet')
    assignment=pd.read_parquet(OUT/'split_assignment.parquet')
    assert np.array_equal(raw.row_id,assignment.row_id)
    source=TypeEnsemble(ROOT/'NIDS_B_실험/B_MLP_data.zip',input_profile='farm')
    x,valid=source.prepare(raw[source.features]);assert valid.all()
    hashes=pd.util.hash_pandas_object(x,index=False).to_numpy()
    seen=set(hashes[assignment.split.eq('train')])
    from experiment43_farm_transfer import metrics
    diagnostic={}
    for part in ['test_september','attack_only_october']:
        mask=assignment.split.eq(part).to_numpy()
        pred=pd.read_parquet(OUT/f'{part}_predictions.parquet')
        assert np.array_equal(pred.row_id,raw.loc[mask,'row_id'])
        new=~np.isin(hashes[mask],list(seen));diagnostic[part]={'unrepeated_rows':int(new.sum()),'systems':{}}
        for s in systems:
            t=result['results'][part][s]['threshold']
            diagnostic[part]['systems'][s]=metrics(pred.target_binary.to_numpy()[new],pred[s+'_score'].to_numpy()[new],t)
    (OUT/'unrepeated_diagnostic.json').write_text(json.dumps(diagnostic,indent=2),encoding='utf-8')
    fig,axes=plt.subplots(1,3,figsize=(12,4.4))
    names=['NF frozen','Farm only','NF + Farm']
    for ax,key,title in zip(axes,['attack_recall','FAR','macro_f1'],['Attack recall (higher better)','False alarm rate (lower better)','Binary Macro-F1 (higher better)']):
        vals=table[key].to_numpy()*100
        ax.bar(names,vals,color=['#8295a0','#5896b3','#25856c'])
        ax.set_ylim(0,100 if key!='FAR' else max(10,max(vals)*1.3))
        ax.set_title(title,fontsize=10);ax.set_ylabel('%');ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
        for i,v in enumerate(vals):ax.text(i,v+.6,f'{v:.2f}',ha='center',fontsize=10)
    fig.suptitle('Same September Farm captures | validation-selected settings',fontsize=13)
    fig.text(.5,.01,'Exploratory: previously seen Farm corpus; capture-scenario labels; 66.34% repeated train inputs.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.04,1,.94));fig.savefig(OUT/'comparison.png',dpi=180);plt.close(fig)
    nb=nbformat.v4.new_notebook()
    nb.metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}}
    nb.cells=[nbformat.v4.new_markdown_cell('# 43차 · 일반 IoT 학습 모델의 Farm 전이와 추가 학습\n\n원본 A·B와 배포 모델을 보존한 별도 이진 탐지 실험이다. Farm 단독 학습과 NF 사전 학습 후 Farm 추가 학습을 같은 시험 행으로 비교한다. 이 노트북은 실제 실행 결과를 읽고 분석하며, 재학습 코드는 별도 스크립트에 있다. 로컬 실행 기록이며 Colab 실행 확인을 의미하지 않는다.'),
        nbformat.v4.new_code_cell('from pathlib import Path\nimport json, pandas as pd\nfrom IPython.display import display, Image\nfolder=Path.cwd()\nresult=json.loads((folder/"results.json").read_text())\nplan=json.loads((folder/"plan.json").read_text())\ndisplay(pd.DataFrame(plan["split_counts"]).T)'),
        nbformat.v4.new_markdown_cell('## 비교 설계\n8월 폴더의 각 캡처에서 앞 구간을 학습, 뒤 구간을 검증으로 지정하고 경계를 가로지르는 플로우는 제외했다. 폴더명과 실제 월이 다른 기록이 있어 타임스탬프 순서도 확인했다. 9월 폴더 전체를 공통 시험, 정상 자료가 없는 10월은 공격 탐지율만 확인했다.\n\n양쪽 모두 추가 0·100·300개 트리 후보를 검증에서 선택했다. 검증 공격 Recall 하한을 만족하면서 FP 최소, 동률이면 FN 최소, 다시 동률이면 추가 트리가 적은 후보를 선택했다. 시험 성능을 보기 전에 selection_lock.json에 잠갔다.'),
        nbformat.v4.new_code_cell('display(pd.read_json(folder/"validation_candidates.json")[["family","extra_rounds","FAR","attack_recall","macro_f1","threshold"]])\nprint("선정:", {k:v["extra_rounds"] for k,v in result["selected"].items()})\ndisplay(pd.read_csv(folder/"comparison.csv")[["system","FP","FN","attack_recall","FAR","macro_f1","roc_auc"]])\ndisplay(Image(filename=str(folder/"comparison.png")))'),
        nbformat.v4.new_markdown_cell('## 해석\nNF+Farm은 Farm 단독보다 공격 누락이 7,374행 줄었지만 정상 오탐은 136행 늘었다. 따라서 모든 지표가 좋아졌다고 설명하지 않는다. 기존 NF 모델에 비해서는 탐지율과 오탐 모두 개선됐다. 추가 학습은 Farm 정답을 사용하므로 NF만으로 스마트팜에 일반화한 성능이 아니다. 당시 NIDS의 이진 결과는 A와 동일했고 A80/B20은 공격 유형에만 적용되었다. 현재 운영은 A 단독이며 본 결과는 연구 기록이다. 이 실험에서는 유형 분류나 B MLP를 재학습하지 않았다.'),
        nbformat.v4.new_code_cell('d=json.loads((folder/"unrepeated_diagnostic.json").read_text())\nprint("학습과 같은 입력을 제외한 사후 진단(모델 재선택 없음):")\nfor part,value in d.items():\n    print(part, value["unrepeated_rows"])\n    display(pd.DataFrame(value["systems"]).T[["normal_rows","attack_rows","attack_recall","FAR","macro_f1"]])\ndisplay(pd.read_csv(folder/"scenario_results.csv").query("part == \'test_september\'")[["system","scenario","total_rows","attack_recall","FAR"]])'),
        nbformat.v4.new_markdown_cell('## 한계와 재현\nFarm은 이전에도 확인한 자료이며 새 독립 시험이 아니다. 정상 캡처는 2개뿐이고 9월 시험의 66.34%는 학습과 같은 입력이다. 캡처 분리는 다른 농장·장치 분리를 보장하지 않는다. 공격 시나리오 캡처에 포함된 모든 흐름이 실제 악성이라고 개별 검증된 것도 아니다. NF 원래 학습 자료의 라벨 조건부 정제와 추출기 차이 한계도 남는다. 10월은 정상이 없어 FAR를 계산할 수 없다.\n\n재학습은 프로젝트 최상위에서 `python smartfarm-ids-demo/COMMON/scripts/experiment43_farm_transfer.py`로 실행한다. 기존 결과 폴더가 있으면 덮어쓰지 않고 중단한다. 원본 데이터·A·배포 모델은 변경하지 않았다. 기존 모델 교체나 웹 반영 전에는 별도 검증과 유형 모델 호환 확인이 필요하다.')]
    # Execute real cells in this interpreter: no external kernel/socket permissions needed.
    shell=InteractiveShell.instance();previous=Path.cwd();os.chdir(OUT)
    try:
        for count,cell in enumerate([c for c in nb.cells if c.cell_type=='code'],1):
            with capture_output(display=True) as captured:
                executed=shell.run_cell(cell.source,store_history=False)
            executed.raise_error();cell.execution_count=count;cell.outputs=[]
            if captured.stdout:cell.outputs.append(nbformat.v4.new_output('stream',name='stdout',text=captured.stdout))
            if captured.stderr:cell.outputs.append(nbformat.v4.new_output('stream',name='stderr',text=captured.stderr))
            cell.outputs.extend(nbformat.v4.new_output('display_data',data=o.data,metadata=o.metadata) for o in captured.outputs)
    finally:os.chdir(previous)
    nb.metadata['execution_method']='Actual local IPython in-process cell execution; not Colab'
    nbformat.write(nb,OUT/'43_Farm_전이_추가학습_비교.ipynb')
    displaytable=table[['system','normal_rows','attack_rows','FP','FN','attack_recall','FAR','macro_f1','roc_auc']].copy()
    for k in ['attack_recall','FAR','macro_f1','roc_auc']:displaytable[k]=displaytable[k].map(lambda v:f'{v*100:.2f}%')
    body='''<h1>NIDS 43차 실험 보고서</h1><p>2026-12-02 · 별도 탐색 실험 · 기존 배포 모델 유지</p>
<h2>결론</h2><p>NF 사전학습 A에 Farm 학습 구간을 추가 학습한 후보는 기존 NF 모델보다 탐지율과 오탐률이 개선됐다. Farm 단독 모델과 비교하면 탐지율·Macro-F1은 높지만 오탐률은 더 높다. 어느 환경에서나 우수하다는 결과는 아니다.</p>
<h2>같은 시험 자료의 결과</h2><p>9월 폴더 198,968행: 정상 3,866행, 공격 시나리오 195,102행. 정상 비중이 작으므로 정확도만으로 비교하지 않는다.</p>'''+displaytable.to_html(index=False)+'''<img src="comparison.png" alt="동일 시험 자료의 탐지율, 오탐률, Macro-F1 비교"><p>Farm 단독 → NF+Farm: 탐지율 94.98% → 98.76%, Macro-F1 70.28% → 86.22%. 대신 정상 오탐 108 → 244행(2.79% → 6.31%)으로 증가했다. 공격 누락은 9,793 → 2,419행으로 감소했다.</p>
<h2>어떻게 비교했나</h2><p>같은 13개 공통 입력과 A의 프로토콜 원핫 열 순서를 사용했다. Farm 단독은 분류기를 처음부터 500트리로 학습했다. NF+Farm은 NF에서 학습한 A의 500트리에 Farm으로 트리를 추가했다. 양쪽 모두 추가 0·100·300트리 후보와 동일 검증 규칙을 적용했다. 검증에서 Farm 단독은 500트리, NF+Farm은 총 800트리가 선택됐다. 검증 Recall 하한 98.7013%를 만족하는 후보에서 FP, FN, 추가 트리 수 순으로 선택했다. 시험 전에 선택 기록과 임계값을 잠갔다.</p>
<p>8월 폴더는 캡처별 시작시각의 70% 분위점을 경계로 나눴다. 학습은 종료시각이 경계 이전, 검증은 시작시각이 경계 이후인 행이다. 경계를 걸친 76,566행을 제외했다. 학습 90,473행, 검증 71,624행이며 실제 시각도 9월 시험보다 앞선다. 9월 전체 캡처를 시험으로 남겼다. TCP 플래그는 기존 승인된 Farm 하위 8비트 변환만 사용했다. 원본 값·파일은 바꾸지 않았다.</p>
<h2>10월 공격 시나리오 보조 결과</h2><p>394,963행의 탐지율: NF 고정 27.52%, Farm 단독 71.73%, NF+Farm 98.16%. 정상 표본이 없어 FAR나 이진 Macro-F1은 계산하지 않는다.</p>
<h2>해석의 범위</h2><p>Farm 추가 학습은 Farm 라벨을 사용한다. 일반 IoT 자료만 학습해 스마트팜에서도 98.76%를 얻었다고 설명하면 안 된다. 당시 배포 구성의 이진 판정은 A였고 A80/B20은 유형 분류였다. 현재 운영은 A 단독이며 실험43은 연구 기록이다. 이번 비교는 이진 탐지만 다루며, B MLP나 공격 유형 모델을 새로 학습하지 않았다. 원래 A·B·배포 파일은 그대로다.</p>
<h2>남은 한계</h2><ul><li>Farm은 이전에 확인한 자료이므로 새 독립 검증이 아니다.</li><li>정상 캡처는 2개뿐이며, 9월 시험 입력의 66.34%가 학습에도 있다. 검증도 동일 캡처의 뒤 구간이라 반복 패턴이 남는다. unrepeated_diagnostic.json은 고정 모델로 반복되지 않는 시험 행을 별도 진단한 결과다.</li><li>Farm 정답은 캡처 시나리오 라벨이다. 개별 플로우 악성 여부를 검증한 정답이 아니다. ICMP 9월 시험은 24행뿐이다.</li><li>서로 다른 농장·장치에서의 일반화, 실제 경보 비용 감소, 현장 피해 감소를 입증하지 않았다.</li><li>NF 원래 평가의 라벨 조건부 정제·반복 시험 노출과 NF/Farm 추출기 차이는 기존 한계로 유지한다.</li><li>추가 학습 모델은 트리 수와 총 학습 자료도 다르다. 사전학습 자체의 순수 효과를 분리한 실험이 아니다.</li></ul>
<h2>파일 안내</h2><p>43_Farm_전이_추가학습_비교.ipynb: 실제 실행한 분석 노트북. plan.json: 사전 설계. selection_lock.json: 시험 전 후보 고정. results.json: 전체 수치. scenario_results.csv: 시나리오별 결과. *_predictions.parquet: 같은 시험 행의 점수. *.ubj: 별도 후보 모델. 원본 A와 Farm 데이터 해시 불변을 확인했다.</p>
<p>실험 스크립트: smartfarm-ids-demo/scripts/experiment43_farm_transfer.py. 노션·GitHub·웹 배포는 자동 변경하지 않았다.</p>'''
    unseen=pd.DataFrame([{'system':s,**diagnostic['test_september']['systems'][s]} for s in systems])
    unseen=unseen[['system','FP','FN','attack_recall','FAR','macro_f1']]
    for k in ['attack_recall','FAR','macro_f1']:unseen[k]=unseen[k].map(lambda v:f'{v*100:.2f}%')
    extra='<h2>학습과 같은 입력을 제외한 진단</h2><p>9월 시험 중 학습에서 같은 입력이 나타나지 않은 66,976행(정상 2,997, 공격 시나리오 63,979)을 이미 고정한 모델로 확인했다. 후보·임계값 재선택은 하지 않았다. 이 부분에서도 NF+Farm은 탐지율과 Macro-F1이 높지만 Farm 단독보다 오탐률은 높다. 완전한 새 데이터셋의 독립 시험은 아니다.</p>'+unseen.to_html(index=False)
    body=body.replace('<h2>남은 한계</h2>',extra+'<h2>남은 한계</h2>')
    (OUT/'NIDS_43차_실험보고서.html').write_text('<!doctype html><html lang="ko"><meta charset="utf-8"><title>NIDS 43차 실험</title><style>body{max-width:1100px;margin:48px auto;padding:0 24px;font:17px/1.8 "Malgun Gothic",sans-serif;color:#203b35}h1,h2{line-height:1.4}h2{margin-top:40px}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:9px;border:1px solid #d3dfda}img{width:100%}p{word-break:keep-all}</style>'+body+'</html>',encoding='utf-8')
    print('REPORT AND EXECUTED NOTEBOOK',OUT)
    print(json.dumps(diagnostic,ensure_ascii=False))

if __name__=='__main__':main()
