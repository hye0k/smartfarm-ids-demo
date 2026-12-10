// Team-reported evaluation summaries. Never used as per-observation predictions.
export const HIDS_RESEARCH = {
  evidence_kind: 'team_reported_not_reproduced',
  source_commit: '339e7c9',
  runtime_connected: {host: false, equipment: false},
  host: {dataset: 'TON_IoT Linux', rows: 90112,
    primary: {model: 'Autoencoder', auc: 0.78, recall: 0.34, far: 0.196, f1: 0.36},
    improvement_candidate: {model: 'Autoencoder + Random Forest', auc: 0.81, recall: 0.43, far: 0.041, f1: 0.51}},
  equipment: {dataset: 'Smart-Farm-IDS', rows: 172800, model: 'Gradient Boosting',
    auc: 0.724, worst_auc: 0.464, ap: 0.453, segment_recall: 0.694, false_alarms_per_hour: 7.6},
  synthetic_linkage: {seeds: 10, chains: 220, oracle_recall: 1, detector_recall: 0.027}
};

const root = globalThis.document?.querySelector('#hids-research-content');
if (root) {
  const add = (tag, text, parent = root) => {const el=document.createElement(tag);el.textContent=text;parent.append(el);return el;};
  add('h3','현재 연결 모델 · 평가 범위 구분');
  const current=add('table','');current.className='input-table';
  for(const values of [['구분','모델','정확도','정밀도','공격 재현율'],['E1 호스트','LightGBM','74.92%','99.62%','64.19%'],['E2 설비','HYBRID-PR (사후 탐색)','94.15%','97.62%','52.08%']]){const tr=add('tr','',current);for(const v of values)add('td',v,tr);}
  add('p','RF·XGBoost·LightGBM의 검증 결과로 선택하고 고정 시험을 한 번 평가했습니다. 기존 E2의 공격 재현율7.21%를 보완하는 저장 HYBRID-PR을 현재 실행합니다. 새 모델의 재현율52.08%는 시험 확인 뒤 설계한 탐색 결과이며 독립 검증된 운영 성능이 아닙니다. 정상/공격만 구분하며 고장 원인·공격 유형은 판별하지 않습니다.');
  add('p','E1은 프로그램 그룹 분리에도 시험 입력95.44%가 학습에 같은 조합으로 존재합니다. E2는 시각 불연속이 있어 파일 순서를 사용합니다. 향후 독립 장치·회차와 동시 관측을 확보해 검증해야 합니다. 현재 세 채널은 개별 결과만 표시합니다.');
  add('h3','공격별 탐지와 보완 근거');
  add('p','공격별 탐지 수와 누락 수, 설비 내부의 같은 행 대조 결과를 별도 설명 화면에 정리했습니다. HYBRID-PR은 사후 탐색 시제품이며 현재 설비 관측에 실제 실행합니다. 관계식의 학습 기준 시작 정책과 고장 혼동 한계를 함께 표시합니다. 세 IDS의 결합 탐지율이나 차단 효과로 해석하지 않습니다.');
  const coverageLink=add('a','공격별 상세 결과와 상호 보완 범위 보기');coverageLink.href='attack-coverage.html';
  add('h3','이전 팀 보고 · 별도 평가 조건');
  add('p','아래는 이전339e7c9의 보고 수치이며 현재 관측의 예측이 아닙니다. 새a395155의 팀 가중치·코드는 수령해 실행했습니다. 팀 원본 전체 재입력은 학습 사용 이력이 있어 독립 시험 성능과 우열 비교하지 않습니다. 최종 연결은 이번에 별도 개발한 LightGBM입니다.');
  const table=add('table','');table.className='input-table';
  const row = values => {const tr=add('tr','',table);for(const value of values)add('td',value,tr);};
  row(['구분','데이터와 역할','보고한 결과','현재 연결 상태']);
  row(['E1 호스트 IDS','TON_IoT Linux 프로세스 기록 90,112행. 제어기·게이트웨이 내부 활동 관측.',
    '개선 후보 AE+RF: AUC 0.81 / 재현율 43% / 오경보율 4.1%. 공식 주 모델은 AE.', '이전 보고 기록 · 현재 독립 모델과 별개']);
  row(['E2 설비 IDS','Smart-Farm-IDS 172,800행. 센서 11개·구동기 3개의 상태 관측.',
    'Gradient Boosting: 평균 AUC 0.724 / 10초 이상 공격 구간 탐지 69.4% / 시간당 오경보 7.6건.', '이전 보고 기록 · 현재 독립 모델과 별개']);
  add('p','E1은 프로그램(CMD)별 분리, E2는 과거로 학습하고 다음 시간대를 시험하는 7개 블록 평가라고 보고했습니다. AUC와 구간 탐지율은 정확도와 다른 지표이며 NIDS 결과와 직접 순위를 매기지 않습니다.');
  const details=add('details','');add('summary','두 경보의 연결 연구와 한계',details);
  add('p','팀 연구는 서로 다른 환경의 두 자료를 합성한 실험대에서 연결 규칙을 평가했습니다. 실제 탐지기 사용 시 사슬 연결 성공률은 2.7%, 완벽한 탐지기를 가정하면 100%라고 보고했습니다. 실제 농장의 동일 사건·인과관계를 확인한 결과는 아닙니다.',details);
  add('p','서비스는 NIDS·E1·E2의 개별 결과를 보존합니다. 합성 연구의 경보를 현재 장치의 경보로 만들거나 세 점수를 합쳐 공격을 확정하지 않습니다. 누락된 필수 입력은 보류합니다.',details);
  const link=add('a','팀 연구 원문');link.href='https://github.com/hye0k/smartfarm-ids-demo/tree/archive/20261208/add-mugeonkyungmin-results';
}
