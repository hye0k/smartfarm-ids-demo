"""Hand-computed wire fixture verifies our accounting, not source nProbe identity."""
from pathlib import Path
import json,socket,tempfile
import dpkt
from free_extractor import streamer,record,FEATURES
ROOT=Path(__file__).resolve().parents[1]

def ethernet(src,dst,proto,transport):
    ip=dpkt.ip.IP(src=socket.inet_aton(src),dst=socket.inet_aton(dst),p=proto,ttl=64,data=transport)
    ip.len=len(ip)
    return bytes(dpkt.ethernet.Ethernet(src=b'\x00\x01\x02\x03\x04\x05',dst=b'\x06\x07\x08\x09\x0a\x0b',type=dpkt.ethernet.ETH_TYPE_IP,data=ip))

def main():
    tcp=[(1.0,'10.0.0.1','10.0.0.2',1000,80,dpkt.tcp.TH_SYN,1000,b''),
         (1.25,'10.0.0.2','10.0.0.1',80,1000,dpkt.tcp.TH_SYN|dpkt.tcp.TH_ACK,2000,b''),
         (1.5,'10.0.0.1','10.0.0.2',1000,80,dpkt.tcp.TH_ACK|dpkt.tcp.TH_PUSH,3000,b'x'*20),
         (1.75,'10.0.0.2','10.0.0.1',80,1000,dpkt.tcp.TH_ACK,4000,b'x'*10)]
    with tempfile.TemporaryDirectory(prefix='nf_fixture_') as tmp:
        p=Path(tmp)/'known.pcap'
        with p.open('wb') as h:
            w=dpkt.pcap.Writer(h)
            for ts,a,b,sp,dp,flags,win,data in tcp:
                t=dpkt.tcp.TCP(sport=sp,dport=dp,flags=flags,win=win,data=data);t.off=5
                w.writepkt(ethernet(a,b,6,t),ts=ts)
            for ts,data in [(2.0,b'abcd'),(2.5,b'abcdef')]:
                u=dpkt.udp.UDP(sport=3000,dport=5000,data=data);u.ulen=len(u)
                w.writepkt(ethernet('10.0.0.3','10.0.0.4',17,u),ts=ts)
            w.close()
        flows=list(streamer(p));actual={f.protocol:record(f) for f in flows}
        expected_tcp=dict(zip(FEATURES,[6,100,2,90,2,500,500,40,60,26,26,18,3000,4000]))
        expected_udp=dict(zip(FEATURES,[17,66,2,0,0,500,0,32,34,0,0,0,0,0]))
        assert actual=={6:expected_tcp,17:expected_udp},(actual,expected_tcp,expected_udp)
        assert all(f.udps.tcp_parse_errors==0 for f in flows)
    result={'status':'passed','checked_features':FEATURES,'fixtures':['bidirectional TCP','unidirectional UDP'],
        'verified':'IP-byte units, packet counts, directional ms durations, IP length extrema, OR flags, max raw TCP windows',
        'not_verified':'bit-for-bit identity with original NF-ToN-IoT-v2 nProbe exporter or flow segmentation'}
    (ROOT/'reports/free_extractor_fixture.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result),flush=True)
if __name__=='__main__':main()
