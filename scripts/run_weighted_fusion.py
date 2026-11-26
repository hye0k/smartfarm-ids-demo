"""Run opt-in weighted fusion on team Prediction JSONs; no training/evaluation."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.weighted_fusion import weighted_fuse


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--predictions',type=Path,required=True)
    parser.add_argument('--policy',type=Path,required=True)
    parser.add_argument('--linkage',choices=['same_event','scenario_composition','unpaired'],required=True)
    parser.add_argument('--pairing',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    read=lambda path:json.loads(path.read_text(encoding='utf-8'))
    result=weighted_fuse(read(args.predictions),args.linkage,read(args.policy),read(args.pairing) if args.pairing else None)
    with args.out.open('x',encoding='utf-8') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps(dict(status=result['status'],attack_detected=result['attack_detected'],
        score=result['combined_score'],reason=result['abstention_reason'])))


if __name__=='__main__':main()
