"""Author fictional observations for UI demonstration, never an evaluation dataset."""
import json
import subprocess
from datetime import datetime,timedelta,timezone
from pathlib import Path

root=Path(__file__).resolve().parents[1];observations=[]
def add(channel,i,values,device,note):
 o={'input_contract':'single-observation-v1','observation_id':f'demo:{channel}:{i+1:03}',
  'device_id':device,'observed_at':(datetime(2026,12,8,9,tzinfo=timezone(timedelta(hours=9)))+timedelta(seconds=i)).isoformat(),
  'synthetic':True,'time_source':'synthetic_demo_clock','profile':'nf','nids':None,'hids':None,'equipment':None,
  'source':{'dataset':'가상 스마트팜 데모 로그','kind':'authored_synthetic','sequence_id':'fictional-'+channel},
  'scenario_note':note,'display_binding_note':'장치·시각·수치는 모두 시연용 가상 정보이며 실제 수집 기록이 아닙니다.'}
 o[channel]=values;observations.append(o)

for i in range(20):
 busy=i>=10;n=2+i%4 if not busy else 150+i*20
 x={'PROTOCOL':6 if i%3 else 17,'IN_BYTES':n*(64 if not busy else 900),'IN_PKTS':n,
  'OUT_BYTES':80+i*8 if not busy else 32,'OUT_PKTS':2 if not busy else 1,
  'DURATION_IN':120+i*15 if not busy else 30+i,'DURATION_OUT':80+i*8 if not busy else 0,
  'MAX_IP_PKT_LEN':512 if not busy else 1460,'TCP_FLAGS':24 if not busy else 2,
  'CLIENT_TCP_FLAGS':24 if not busy else 2,'SERVER_TCP_FLAGS':24 if not busy else 0,
  'TCP_WIN_MAX_IN':8192,'TCP_WIN_MAX_OUT':8192 if not busy else 0}
 if x['PROTOCOL']==17:
  for k in ['TCP_FLAGS','CLIENT_TCP_FLAGS','SERVER_TCP_FLAGS','TCP_WIN_MAX_IN','TCP_WIN_MAX_OUT']:x[k]=0
 add('nids',i,x,'SF-SRV-01','가상 통신량 증가' if busy else '가상 주기적 상태 전송')
for i in range(20):
 busy=i>=10
 x={'TRUN':1 if not busy else 4,'TSLPI':2 if not busy else 0,'TSLPU':0,'POLI':'norm','NICE':0,
  'PRI':120,'RTPR':0,'CPUNR':i%4,'Status':'0','EXC':0,'State':'S' if not busy else 'R','CPU':round(.03+i*.01,2) if not busy else 40+i*2}
 add('hids',i,x,'SF-GW-01','가상 프로세스 부하 증가' if busy else '가상 프로세스 상태 수집')
for i in range(60):
 shift=max(0,i-39);pump='Active' if 40<=i<47 or 50<=i<56 else 'Inactive'
 x={'WaterLevel':round(20+(i%5)*.1-shift*.35,2),'WaterPumpToTank':pump,'WaterPumpFromTank':'Inactive',
  'WaterTemperature':round(25+(i%4)*.02+shift*.1,2),'Ec':round(800+i%7*2+shift*4,2),'Tds':round(300+i%5+shift,2),
  'LightIntensity':round(1000+i%8*5,2),'Humidity':round(65+(i%3)*.1,2),'Temperature':round(26+(i%4)*.05+shift*.15,2),
  'HeatIndex':round(27+(i%4)*.05+shift*.15,2),'AirQuality':400+i%6,'SoilHumidity1':round(35+(i%3)*.1-shift*.2,2),
  'SoilHumidity2':round(34+(i%4)*.1-shift*.15,2),'Light':'On' if i<45 else 'Off'}
 add('equipment',i,x,'SF-WATER-01','가상 수위·온도·펌프 변화' if shift else '가상 설비 주기 관측')

file=root/'frontend/demo/dist/record-examples/demo-logs.json'
file.write_text(json.dumps({'input_contract':'observation-batch-v1','description':'All values are authored fiction. No empirical targets or model outputs are embedded.','observations':observations},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(str(file))

# Selection is for UI coverage only. It never changes model weights or evaluation data.
subprocess.run(["node",str(root/"scripts/balance_demo_logs.mjs")],check=True)
