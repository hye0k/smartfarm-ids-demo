"""NF pretrained A + locked Farm adaptation. Original A remains a reference."""
from pathlib import Path
import argparse,hashlib,json
import xgboost as xgb
from NIDS.a_role.runtime import RoleANIDS
ROOT=Path(__file__).resolve().parents[2]

class FarmAdaptedNIDS(RoleANIDS):
 def __init__(self,package,input_profile='farm'):
  super().__init__(package,input_profile)
  folder=ROOT/'NIDS/models/farm_adapted';policy=json.loads((folder/'policy.json').read_text(encoding='utf-8'))
  data=(folder/'binary.ubj').read_bytes()
  if hashlib.sha256(data).hexdigest()!=policy['binary_ubj_sha256']:raise ValueError('Adapted binary checksum mismatch')
  self.a_binary=xgb.Booster();self.a_binary.load_model(bytearray(data));self.a_binary.set_param({'nthread':2})
  self.threshold=policy['threshold'];self.system_sha256=hashlib.sha256(json.dumps({'reference_runtime':self.system_sha256,'binary':policy['binary_ubj_sha256'],'threshold':self.threshold,'runtime':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},sort_keys=True).encode()).hexdigest()
  self.binary_source='NF_then_Farm43';self.type_validation='A reference only; not validated on Farm or adapted binary gate'

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['package','input','out']:p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--input-profile',choices=['nf','farm'],default='farm');p.add_argument('--confirm-csv-units',action='store_true');p.add_argument('--diagnostics-out',type=Path);p.add_argument('--evaluation-id',default='farm43-preview');p.add_argument('--split',choices=['demo','fusion_validation','test'],default='demo')
 a=p.parse_args()
 from NIDS.b_role.input_adapter import read_input,predict_input
 from COMMON.backend.output_fusion import check_batch
 m=FarmAdaptedNIDS(a.package,a.input_profile)
 batch,detail=predict_input(read_input(a.input),m,a.evaluation_id,a.split,None,None,a.confirm_csv_units);check_batch(batch)
 detail.update(binary_source=m.binary_source,type_source='A reference only',type_validation=m.type_validation)
 for path,value in [(a.out,batch),(a.diagnostics_out,detail)]:
  if path:
   path.parent.mkdir(parents=True,exist_ok=True)
   with path.open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
if __name__=='__main__':main()
