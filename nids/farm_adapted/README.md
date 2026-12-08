# Farm 적응 NIDS 실행기

이 폴더는 **현재 NF→Farm NIDS의 Python 실행 코드를 담은 폴더**입니다.

**요약:** 원본 A 전처리·참고 유형과 추가 학습 이진 모델을 조합합니다. 웹은 같은 모델의 브라우저 아티팩트를 실행합니다.

현재 NIDS의 Python 실행기입니다. 원본 A ZIP에서 저장 전처리·참고 유형 모델을 읽고, models/nids/farm_adapted/binary.ubj와 고정 기준을 적용합니다. 이전 A 원본은 덮어쓰지 않습니다.

```powershell
python -m nids.farm_adapted.runtime --package data/runtime/role_a_nids.zip --input input.csv --input-profile farm --confirm-csv-units --out runs/farm43.json --diagnostics-out runs/farm43-details.json
```

저장소 최상위에서 필요한 Python 의존성과 별도 A ZIP을 준비한 환경에서 실행합니다. 웹은 포함된 JSON 모델을 사용하므로 별도 ZIP 없이 실행할 수 있습니다. 공격 유형은 참고 추정이며 Farm에서 검증하지 않았습니다.

[모델·전처리·결과](../../docs/NIDS_ROLE_A.md).
