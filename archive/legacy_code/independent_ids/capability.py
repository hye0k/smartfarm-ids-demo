"""Explicit source capability matrix; additional field names do not create observations."""
from archive.legacy_code.independent_ids.nf import FEATURES

def x_capability():
    conditional={'PROTOCOL':'Protocol','IN_BYTES':'Scr_ip_bytes','OUT_BYTES':'Des_ip_bytes',
                 'IN_PKTS':'Scr_pkts','OUT_PKTS':'Des_pkts','DST_PORT_SERVICE':'fixed service mapping(Des_port)'}
    return {'target':'current X-IIoTID CSV','requested_profile':'nf-independent32-v1','requested_features':len(FEATURES),
        'conditionally_mappable_fields':conditional,'missing_or_non_equivalent_fields':[f for f in FEATURES if f not in conditional],
        'complete_adapter_supported':False,'joint_evaluation_ready':False,
        'reason':'X does not contain full TCP flag bitmasks/windows/retransmissions/packet-size bins/directional durations or NF application fields.',
        'missing_policy':'No structural-column zero/median padding. Gather sufficient paired observations, or validate a different model/input design.',
        'old_ton13_reference_path':'A separate limited-feature baseline; it cannot supply missing fields for an NF32 model.'}
