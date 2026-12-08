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
  add('p','팀원이 보고한 평가 결과입니다. 현재 관측 파일에 대해 실행한 점수가 아닙니다. 모델과 실행 코드를 받은 뒤 재현하고 연결합니다.');
  const table=add('table','');table.className='input-table';
  const row = values => {const tr=add('tr','',table);for(const value of values)add('td',value,tr);};
  row(['구분','데이터와 역할','보고한 결과','현재 연결 상태']);
  row(['E1 호스트 IDS','TON_IoT Linux 프로세스 기록 90,112행. 제어기·게이트웨이 내부 활동 관측.',
    '개선 후보 AE+RF: AUC 0.81 / 재현율 43% / 오경보율 4.1%. 공식 주 모델은 AE.', '모델·실행 코드 수령 대기']);
  row(['E2 설비 IDS','Smart-Farm-IDS 172,800행. 센서 11개·구동기 3개의 상태 관측.',
    'Gradient Boosting: 평균 AUC 0.724 / 10초 이상 공격 구간 탐지 69.4% / 시간당 오경보 7.6건.', '모델·실행 코드 수령 대기']);
  add('p','E1은 프로그램(CMD)별 분리, E2는 과거로 학습하고 다음 시간대를 시험하는 7개 블록 평가라고 보고했습니다. AUC와 구간 탐지율은 정확도와 다른 지표이며 NIDS 결과와 직접 순위를 매기지 않습니다.');
  const details=add('details','');add('summary','두 경보의 연결 연구와 한계',details);
  add('p','팀 연구는 서로 다른 환경의 두 자료를 합성한 실험대에서 연결 규칙을 평가했습니다. 실제 탐지기 사용 시 사슬 연결 성공률은 2.7%, 완벽한 탐지기를 가정하면 100%라고 보고했습니다. 실제 농장의 동일 사건·인과관계를 확인한 결과는 아닙니다.',details);
  add('p','서비스는 NIDS·E1·E2의 개별 결과를 보존합니다. 합성 연구의 경보를 현재 장치의 경보로 만들거나 세 점수를 합쳐 공격을 확정하지 않습니다. 누락된 필수 입력은 보류합니다.',details);
  const link=add('a','팀 연구 원문');link.href='https://github.com/hye0k/smartfarm-ids-demo/tree/add-mugeonkyungmin-results';
}
