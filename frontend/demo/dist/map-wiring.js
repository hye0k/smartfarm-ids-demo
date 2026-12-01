export function wirePaths(p){
 const point=k=>{const v=p[k];if(!v||![v.x,v.y].every(Number.isFinite))throw Error('Missing map anchor: '+k);return v;};
 const s=point('switch'),n=point('nids'),h=point('hids'),a=point('analysis'),g=point('gateway'),server=point('server');
 const branch=(key,bus)=>{const d=point(key);return `M${d.x} ${d.y}H${bus}V${s.y}H${s.x}`;};
 const sensorBus=(point('temperature').x+point('irrigation').x)/2,controlBus=(point('irrigation').x+s.x)/2;
 return {'edge-temperature':branch('temperature',sensorBus),'edge-humidity':branch('humidity',sensorBus),'edge-irrigation':branch('irrigation',controlBus),'edge-ventilation':branch('ventilation',controlBus),
  'edge-backbone':`M${s.x} ${s.y}H${g.x}H${server.x}`,'edge-gateway':`M${s.x} ${s.y}H${g.x}`,'edge-server':`M${s.x} ${s.y}H${g.x}H${server.x}`,
  'edge-external':`M${point('external').x} ${point('external').y}V${g.y}`,
  'edge-nids':`M${s.x} ${s.y}V${n.y}H${n.x}`,
  ...Object.fromEntries(['temperature','humidity','irrigation','ventilation'].map((key,i)=>{const d=point(key),x=d.x+55+i*5,bus=535;return ['edge-hids-'+key,`M${d.x} ${d.y}H${x}V${bus}H${h.x}V${h.y}`];})),
  'edge-hids-gateway':`M${g.x} ${g.y}V${h.y}H${h.x}`,'edge-hids-server':`M${server.x} ${server.y}V${h.y}H${h.x}`,
  'edge-nids-analysis':`M${n.x} ${n.y}V${a.y}H${a.x}`,'edge-hids-analysis':`M${h.x} ${h.y}V${a.y}H${a.x}`};
}
export function attachMapWiring(){
 const map=document.querySelector('#farm-map');
 const update=()=>{const base=map.getBoundingClientRect();if(!base.width||!base.height)return;const points={};
  const read=(key,selector)=>{const r=map.querySelector(selector).getBoundingClientRect();points[key]={x:+((r.left+r.width/2-base.left)/base.width*1360).toFixed(2),y:+((r.top+r.height/2-base.top)/base.height*620).toFixed(2)};};
  for(const key of ['temperature','humidity','irrigation','ventilation','switch','gateway','server'])read(key,`[data-device="${key}"] .node-icon`);
  read('nids','#nids-probe');read('hids','#hids-probe');read('analysis','.analysis-node');read('external','.external-node');
  for(const [id,d] of Object.entries(wirePaths(points)))document.getElementById(id)?.setAttribute('d',d);
 };
 new ResizeObserver(update).observe(map);document.fonts.ready.then(update);requestAnimationFrame(update);
}
