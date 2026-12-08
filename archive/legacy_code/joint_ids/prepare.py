"""Rebuild both input views and all four partitions from one immutable release."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
import pandas as pd
from archive.legacy_code.joint_ids.profiles import NETWORK,CATEGORICAL,BOOLEAN,clean_network,EXPECTED_SHA,PROFILES

ROOT=Path(__file__).resolve().parents[3]
PARTS=['train','model_validation','fusion_validation','test']


def grouped_components(buckets,resources):
    parent=list(range(len(buckets)));sizes=[1]*len(parent)
    def find(a):
        while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
        return a
    for values in [buckets,resources]:
        seen={}
        for i,v in enumerate(values):
            if v not in seen:seen[v]=i;continue
            a,b=find(i),find(seen[v])
            if a!=b:
                if sizes[a]<sizes[b]:a,b=b,a
                parent[b]=a;sizes[a]+=sizes[b]
    return np.array([find(i) for i in range(len(parent))])


def allocate_groups(groups,labels,seed=42):
    """Class-aware grouped split construction, never informed by model scores."""
    table=pd.crosstab(groups,labels);classes=table.columns.tolist()
    counts=table.to_numpy(float);support=(counts>0).sum(axis=0)
    ratios=np.array([.6,.15,.10,.15]);targets=ratios[:,None]*counts.sum(axis=0)[None,:]
    totals=np.zeros_like(targets);assignment={};rng=np.random.default_rng(seed)
    # Classes lacking four distinct components are train-only. Do not split a
    # dependent component merely to manufacture held-out class coverage.
    forced=(counts[:,support<4]>0).any(axis=1) if (support<4).any() else np.zeros(len(counts),bool)
    for i in np.where(forced)[0]:assignment[table.index[i]]=0;totals[0]+=counts[i]
    rarity=(counts/np.maximum(counts.sum(axis=0),1)).max(axis=1)
    order=sorted(np.where(~forced)[0],key=lambda i:(-rarity[i],-counts[i].sum(),rng.random()))
    for i in order:
        c=counts[i];cost=[]
        for k in range(4):
            candidate=totals.copy();candidate[k]+=c
            cost.append(np.square((candidate-targets)/np.maximum(targets,1)).sum())
        k=int(np.argmin(cost));assignment[table.index[i]]=k;totals[k]+=c
    return assignment,{str(c):int(s) for c,s in zip(classes,support)}


def prepare(source,out):
    if out.exists():raise FileExistsError('Use a fresh dataset directory')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=EXPECTED_SHA:raise ValueError('Unreviewed source version')
    raw=pd.read_csv(source,low_memory=False)
    old=PROFILES['hids']
    host_cols=old['features'];h=raw[host_cols].apply(pd.to_numeric,errors='coerce').astype(float)
    h=h.mask(~np.isfinite(h)|(h<0));n=clean_network(raw)
    resource=pd.util.hash_pandas_object(h[host_cols[:24]],index=False)
    network=pd.util.hash_pandas_object(n,index=False)
    bucket=np.floor(pd.to_numeric(raw.Timestamp,errors='coerce')/10)
    valid=h[host_cols[:24]].notna().all(axis=1)&~h[host_cols[:24]].fillna(0).eq(0).all(axis=1)&bucket.notna()
    ids=np.where(valid)[0]
    components=grouped_components(bucket.iloc[ids].to_numpy(),resource.iloc[ids].to_numpy())
    # Label-blind one representative per nominal resource window. All source rows
    # participate in building components BEFORE this reduction.
    frame=pd.DataFrame({'source_row':ids,'group':components,'bucket':bucket.iloc[ids].to_numpy(),
        'resource_hash':resource.iloc[ids].to_numpy(),'network_hash':network.iloc[ids].to_numpy()})
    frame=frame.drop_duplicates('bucket').drop_duplicates('resource_hash')
    frame['label']=raw.class1.iloc[frame.source_row].to_numpy()
    allocation,support=allocate_groups(frame.group,frame.label)
    frame['part']=[PARTS[allocation[g]] for g in frame.group]
    # Strict unseen-network-input sensitivity: remove cross-partition exact
    # network duplicates in fixed train -> validation -> fusion -> test order.
    seen=set();retained=[];removed={}
    for part in PARTS:
        d=frame[frame.part.eq(part)];keep=~d.network_hash.isin(seen)
        retained.append(d[keep]);removed[part]=int((~keep).sum());seen.update(d.network_hash)
    frame=pd.concat(retained).sort_values('source_row')
    train_labels=set(frame.loc[frame.part.eq('train'),'label'])
    unknown=set(frame.label)-train_labels
    if unknown:raise ValueError('Held-out labels absent from train: '+str(unknown))
    classes=['Normal']+sorted(train_labels-{'Normal'})
    profiles={
        'nids':{'feature_profile_id':'joint-x-network26-v2','features':NETWORK,'categorical':CATEGORICAL,
            'log1p':[c for c in NETWORK if c not in CATEGORICAL+BOOLEAN]},
        'hids':{'feature_profile_id':'joint-x-host30-v2','features':host_cols,'categorical':[], 'log1p':old['log1p']}}
    for profile in profiles.values():profile.update(class_order=classes,normal_label='Normal',label_namespace='x_iiotid_joint_v2',fault_supported=False)
    assert not set(NETWORK)&set(host_cols)
    stats={};overlap={}
    for part in PARTS:
        d=frame[frame.part.eq(part)];counts=d.label.value_counts()
        if not len(d) or 'Normal' not in counts or len(counts)<2:raise ValueError('Insufficient binary support')
        stats[part]={'rows':len(d),'normal':int(counts.get('Normal',0)),'attack':int(len(d)-counts.get('Normal',0)),
            'classes':{str(k):int(v) for k,v in counts.items()},'groups':int(d.group.nunique()),
            'absent_classes':sorted(train_labels-set(counts.index))}
    for i,a in enumerate(PARTS):
        for b in PARTS[i+1:]:
            counts={k:len(set(frame.loc[frame.part.eq(a),k])&set(frame.loc[frame.part.eq(b),k])) for k in ['group','bucket','resource_hash','network_hash']}
            if any(counts.values()):raise ValueError('Partition reuse survived')
            overlap[a+'__'+b]=counts
    out.mkdir(parents=True);files=[]
    for part in PARTS:
        d=frame[frame.part.eq(part)];idx=d.source_row.to_numpy();pair=['xjoint:'+str(i) for i in idx]
        index=pd.DataFrame({'pair_id':pair,'source_row_number':idx,'partition':part,
            'group_id':d.group.to_numpy(),'nominal_10s_bucket':d.bucket.to_numpy(),
            'resource_hash':d.resource_hash.to_numpy(),'network_hash':d.network_hash.to_numpy(),
            'target_binary':d.label.ne('Normal').astype(int).to_numpy(),'attack_fine':d.label.to_numpy(),
            'nids_observation_id':['xn:'+str(i) for i in idx],'hids_observation_id':['xh:'+str(i) for i in idx]})
        for view,data in [('index',index),('nids',n.loc[idx].reset_index(drop=True)),('hids',h.loc[idx].reset_index(drop=True))]:
            if view!='index':data.insert(0,'pair_id',pair)
            p=out/f'{part}_{view}.parquet';data.to_parquet(p,index=False)
            files.append({'file':p.name,'rows':len(data),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    manifest={'dataset_id':'x-joint-grouped-v2','source_sha256':EXPECTED_SHA,'seed':42,'source_rows':len(raw),
        'excluded_invalid_resource_or_time_rows':int((~valid).sum()),'candidate_representatives':sum(len(d) for d in retained)+sum(removed.values()),
        'network_repeat_purged':removed,'class_order':classes,'profiles':profiles,'splits':stats,'files':files,
        'cross_split_overlap':overlap,'class_component_support':support,
        'all_source_classes':sorted(raw.class1.unique().tolist()),
        'excluded_classes':sorted(set(raw.class1)-set(frame.label)),
        'pairing_basis':'same publisher-correlated release row; III.E Algorithm 2',
        'pairing_reference':'https://github.com/Alhawawreh/X-IIoTID',
        'split_rule':'union same nominal 10s bucket OR exact resource24; lowest source row representatives; class-aware 60/15/10/15 component allocation; <4-component classes train-only; purge cross-partition network duplicates',
        'raw_log_alignment_independently_verified':False,'model_performance_evaluated':False,
        'limitations':['Industrial gateway benchmark, not a field smart farm',
            'Publisher row correlation inherited; imperfect timestamps and no attack-run IDs',
            'Dependent components cannot be divided to create rare-class test support',
            'Representative window sampling changes flow/class proportions',
            'Train-only and excluded classes cannot be claimed as held-out supported',
            'Four new models must be trained; old NF/Farm and old X runs are incompatible',
            'No sensor-fault ground truth or automatic response']}
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    return manifest


def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();m=prepare(a.source,a.out);print(json.dumps({'dataset_id':m['dataset_id'],'splits':m['splits'],'excluded_classes':m['excluded_classes']},ensure_ascii=True))


if __name__=='__main__':main()
