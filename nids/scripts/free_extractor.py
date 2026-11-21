"""Free, explicitly approximate nProbe-comparable profile. No commercial code."""
import os
DLL_HANDLE = os.add_dll_directory(r'C:\Windows\System32\Npcap') if os.name=='nt' else None
import dpkt
from nfstream import NFStreamer, NFPlugin

FEATURES = ['PROTOCOL','IN_BYTES','IN_PKTS','OUT_BYTES','OUT_PKTS',
    'DURATION_IN','DURATION_OUT','MIN_IP_PKT_LEN','MAX_IP_PKT_LEN',
    'TCP_FLAGS','CLIENT_TCP_FLAGS','SERVER_TCP_FLAGS','TCP_WIN_MAX_IN','TCP_WIN_MAX_OUT']
PROFILE='nids-nf-farm-ip14-v1'
SETTINGS=dict(accounting_mode=1,idle_timeout=60,active_timeout=120,
    statistical_analysis=True,n_dissections=0,n_meters=1,bpf_filter='ip',
    decode_tunnels=False,snapshot_length=65535)

class TCPFields(NFPlugin):
    def on_init(self,packet,flow):
        flow.udps.client_flags=0;flow.udps.server_flags=0
        flow.udps.window_in=0;flow.udps.window_out=0;flow.udps.tcp_parse_errors=0
        self.on_update(packet,flow)
    def on_update(self,packet,flow):
        if packet.protocol!=6:return
        try:
            ip=dpkt.ip.IP(bytes(packet.ip_packet))
            tcp=ip.data
            if not isinstance(tcp,dpkt.tcp.TCP):
                # Non-initial fragments have no TCP header; not a missing window.
                if ip.offset==0:flow.udps.tcp_parse_errors+=1
                return
            if packet.direction==0:
                flow.udps.client_flags |= int(tcp.flags)
                flow.udps.window_in=max(flow.udps.window_in,int(tcp.win))
            else:
                flow.udps.server_flags |= int(tcp.flags)
                flow.udps.window_out=max(flow.udps.window_out,int(tcp.win))
        except (ValueError, dpkt.Error, AttributeError, TypeError):
            flow.udps.tcp_parse_errors+=1

def streamer(path):
    return NFStreamer(source=str(path),udps=TCPFields(),**SETTINGS)

def record(flow):
    u=flow.udps
    return dict(PROTOCOL=flow.protocol,IN_BYTES=flow.src2dst_bytes,IN_PKTS=flow.src2dst_packets,
        OUT_BYTES=flow.dst2src_bytes,OUT_PKTS=flow.dst2src_packets,
        DURATION_IN=flow.src2dst_duration_ms,DURATION_OUT=flow.dst2src_duration_ms,
        MIN_IP_PKT_LEN=flow.bidirectional_min_ps,MAX_IP_PKT_LEN=flow.bidirectional_max_ps,
        TCP_FLAGS=u.client_flags|u.server_flags,CLIENT_TCP_FLAGS=u.client_flags,
        SERVER_TCP_FLAGS=u.server_flags,TCP_WIN_MAX_IN=u.window_in,TCP_WIN_MAX_OUT=u.window_out)
