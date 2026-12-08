"""저장된 호스트 IDS·설비 IDS 모델로 예측한다.

사용법
  python predict.py host <TON_IoT process 형식 CSV> [출력 CSV]
  python predict.py farm <Smart-Farm-IDS 형식 CSV> [출력 CSV]

출력: 입력 행마다 score(클수록 공격 의심)와 alert(1 = 공격 의심)를 붙인 CSV.
"""
import os
import sys

import joblib
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))   # joblib이 host_model·farm_model 클래스를 찾는 곳


def load_host_csv(path):
    df = pd.read_csv(path, low_memory=False)
    df.columns = [c.strip() for c in df.columns]
    return df


def load_farm_csv(path):
    import sfids_fe as fe
    return fe.load(path) if "Class" in pd.read_csv(path, nrows=1).columns else _farm_no_label(path)


def _farm_no_label(path):
    """라벨(Class) 열이 없는 운영 데이터: 같은 전처리(펌프 Active=1, 조명 On=1)만 한다."""
    import numpy as np
    d = pd.read_csv(path)
    for c in ["WaterPumpToTank", "WaterPumpFromTank"]:
        if d[c].dtype == object:
            d[c] = (d[c].astype(str).str.strip().str.lower() == "active").astype(int)
    if d["Light"].dtype == object:
        d["Light"] = (d["Light"].astype(str).str.strip().str.lower() == "on").astype(int)
    for c in ["Day", "Hour", "Minute", "Second"]:   # 시간 변수는 모델 입력에서 빠지지만 표 구성에 필요하다
        if c not in d.columns:
            d[c] = 0
    d["t_sec"] = np.arange(len(d), dtype=float)
    return d


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("host", "farm"):
        print(__doc__)
        sys.exit(1)
    kind, src = sys.argv[1], sys.argv[2]
    dst = sys.argv[3] if len(sys.argv) > 3 else os.path.splitext(src)[0] + f"_{kind}_pred.csv"
    model = joblib.load(os.path.join(HERE, f"{kind}_ids.joblib"))
    df = load_host_csv(src) if kind == "host" else load_farm_csv(src)
    out = pd.DataFrame({"score": model.score(df)})
    out["alert"] = (out["score"] >= model.threshold if kind == "farm" else out["score"] > model.threshold).astype(int)
    out.to_csv(dst, index=False)
    print(f"{len(out)}행 예측, 경보 {int(out.alert.sum())}행 ({out.alert.mean():.1%}) → {dst}")


if __name__ == "__main__":
    main()
