"""Export a prespecified random sample for UI replay; never select by prediction."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data/team_v7/nids_farm_external/farm_external.parquet'
OUTPUT = ROOT / 'frontend/demo/dist/record-examples'
SEED = 20261203

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def iso(ms):
    return datetime.fromtimestamp(int(ms) / 1000, timezone.utc).isoformat(timespec='milliseconds')

def main():
    manifest = json.loads((SOURCE.parent / 'manifest.json').read_text(encoding='utf-8-sig'))
    before = digest(SOURCE)
    assert before == manifest['file_sha256']
    features = json.loads((ROOT / 'frontend/demo/dist/model/manifest.json').read_text())['features']
    size = pq.ParquetFile(SOURCE).metadata.num_rows
    indices = np.random.default_rng(SEED).choice(size, size=100, replace=False)
    columns = features + ['row_id', 'capture_id', 'target_binary', 'scenario_label', 'label_scope', 'first_seen_ms', 'last_seen_ms']
    sample = pq.read_table(SOURCE, columns=columns).take(indices).to_pandas()
    values = []
    for index, (_, row) in zip(indices, sample.iterrows()):
        values.append(dict(
            input_contract='single-observation-v1', observation_id='farm:' + str(row.row_id),
            device_id='SF-GW-01', observed_at=iso(row.first_seen_ms), profile='farm', synthetic=False,
            time_source='pcap_first_seen_ms',
            display_binding_note='SF-GW-01은 구성도 표시용 매핑이며 원본 장치 신원이 아닙니다.',
            source=dict(dataset='Farm-Flow NFStream re-extraction', source_row_index=int(index),
                        row_id=str(row.row_id), capture_id=str(row.capture_id),
                        first_seen_ms=int(row.first_seen_ms), last_seen_ms=int(row.last_seen_ms),
                        flow_end_at=iso(row.last_seen_ms)),
            reference_label=dict(binary=int(row.target_binary), scenario=str(row.scenario_label),
                                 scope=str(row.label_scope), note='캡처 시나리오 라벨이며 개별 플로우의 악성 여부가 검증된 것은 아닙니다.'),
            nids={key:float(row[key]) for key in features}, hids=None, equipment=None))
    values.sort(key=lambda o:(o['source']['first_seen_ms'], o['observation_id']))
    assert len(values) == len({o['observation_id'] for o in values}) == 100
    assert all(o['source']['last_seen_ms'] >= o['source']['first_seen_ms'] > 0 for o in values)
    OUTPUT.mkdir(exist_ok=True)
    data = dict(input_contract='observation-batch-v1', sample_kind='real_dataset_replay',
                sampling=dict(method='uniform random without replacement, before inference', seed=SEED,
                              source_rows=size, sample_rows=100), observations=values)
    target = OUTPUT / 'farm100.json'
    target.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    selection = dict(source_file='data/team_v7/nids_farm_external/farm_external.parquet',
                     source_sha256=before, sample_sha256=digest(target), seed=SEED,
                     source_row_indices=[int(i) for i in indices], count=100,
                     label_scope=manifest['label_scope'], selection_uses_labels_or_predictions=False,
                     synthetic=False, host_records=0, equipment_records=0,
                     device_binding='demo gateway mapping; not verified device identity',
                     purpose='UI replay, not new independent evaluation or tuning',
                     time_source='PCAP-derived first_seen_ms, converted to UTC; no field clock calibration verified')
    (OUTPUT/'farm100-selection.json').write_text(json.dumps(selection,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    assert digest(SOURCE) == before
    print(json.dumps(dict(rows=100,source_rows=size,source_sha256=before,
                          first=values[0]['observed_at'],last=values[-1]['observed_at'],
                          captures=len({o['source']['capture_id'] for o in values}),
                          scenario_labels=sample.scenario_label.value_counts().to_dict()),ensure_ascii=False))

if __name__ == '__main__':
    main()
