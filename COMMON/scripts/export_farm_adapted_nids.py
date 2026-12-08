"""Export locked experiment43 model. Never fit or select on test data."""
from pathlib import Path
import hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import xgboost as xgb
from COMMON.scripts.export_browser_nids import booster

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--package',type=Path,default=ROOT/'COMMON/data/runtime/role_a_nids.zip');a=p.parse_args()
 source=a.source;lock=json.loads((source/'selection_lock.json').read_text(encoding='utf-8'));chosen=lock['selected']['nf_then_farm']
 assert chosen['extra_rounds']==300 and lock['test_metrics_read'] is False
 folder=ROOT/'NIDS/models/farm_adapted';folder.mkdir(parents=True,exist_ok=True)
 for filename in ['plan.json','selection_lock.json','results.json','input_overlap.json','unrepeated_diagnostic.json','verification.json']:
  shutil.copy2(source/filename,folder/filename)
 shutil.copy2(source/'nf_then_farm_300.ubj',folder/'binary.ubj')
 assets=ROOT/'WEB/dist/model';original=json.loads((assets/'frozen-nids.json').read_text(encoding='utf-8'))
 prior=json.loads((assets/'manifest.json').read_text(encoding='utf-8'))
 if prior['version']=='browser-nids-a-v1':(assets/'a-reference-manifest.json').write_text(json.dumps(prior,indent=2)+'\n',encoding='utf-8')
 model=xgb.Booster();model.load_model(folder/'binary.ubj')
 model.set_param({'nthread':2})
 artifact={**original,'version':'browser-nids-farm-adapted-v1','threshold':chosen['threshold'],'a_binary':booster(model),
  'binary_source':'NF_then_Farm43','type_source':'A','type_validation':'NF-only; not validated on Farm or adapted binary gate',
  'binary_ubj_sha256':digest(folder/'binary.ubj'),'selection_lock_sha256':digest(folder/'selection_lock.json')}
 (folder/'policy.json').write_text(json.dumps({'binary_ubj_sha256':artifact['binary_ubj_sha256'],'threshold':chosen['threshold']}),encoding='utf-8')
 from NIDS.farm_adapted.runtime import FarmAdaptedNIDS
 artifact['python_system_sha256']=FarmAdaptedNIDS(a.package,'farm').system_sha256
 target=assets/'farm-adapted-nids.json';target.write_text(json.dumps(artifact,separators=(',',':'),allow_nan=False),encoding='utf-8')
 manifest={k:artifact[k] for k in ['version','threshold','features','binary_source','type_source','type_validation','python_system_sha256','binary_ubj_sha256','selection_lock_sha256']}
 manifest.update(artifact='model/farm-adapted-nids.json',artifact_sha256=digest(target),B_included=False)
 (assets/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
 (folder/'policy.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({'rounds':model.num_boosted_rounds(),'threshold':chosen['threshold'],'binary_sha256':manifest['binary_ubj_sha256'],'browser_sha256':manifest['artifact_sha256']}))
if __name__=='__main__':main()
