export const SINGLE_SAMPLES = [
  {
    "input_contract": "single-observation-v1",
    "observation_id": "synthetic:normal",
    "device_id": "SF-TEMP-01",
    "observed_at": "2026-12-01T12:00:00+09:00",
    "profile": "nf",
    "synthetic": true,
    "scenario": "정상 파일 전송을 가정한 양방향 TCP 플로우",
    "nids": {
      "PROTOCOL": 6,
      "IN_BYTES": 300000,
      "IN_PKTS": 220,
      "OUT_BYTES": 18000,
      "OUT_PKTS": 150,
      "DURATION_IN": 1000,
      "DURATION_OUT": 980,
      "MAX_IP_PKT_LEN": 1500,
      "TCP_FLAGS": 27,
      "CLIENT_TCP_FLAGS": 27,
      "SERVER_TCP_FLAGS": 27,
      "TCP_WIN_MAX_IN": 64240,
      "TCP_WIN_MAX_OUT": 65535
    },
    "hids": null,
    "target": {
      "target_binary": 0,
      "attack_fine": "Normal",
      "label_scope": "synthetic_scenario_assumption",
      "empirically_verified": false
    }
  },
  {
    "input_contract": "single-observation-v1",
    "observation_id": "synthetic:ddos",
    "device_id": "SF-GW-01",
    "observed_at": "2026-12-01T12:00:00+09:00",
    "profile": "nf",
    "synthetic": true,
    "scenario": "여러 공격원이 있다고 가정한 TCP SYN flood 중 한 출발지의 플로우",
    "nids": {
      "PROTOCOL": 6,
      "IN_BYTES": 600000,
      "IN_PKTS": 10000,
      "OUT_BYTES": 0,
      "OUT_PKTS": 0,
      "DURATION_IN": 1000,
      "DURATION_OUT": 0,
      "MAX_IP_PKT_LEN": 60,
      "TCP_FLAGS": 2,
      "CLIENT_TCP_FLAGS": 2,
      "SERVER_TCP_FLAGS": 0,
      "TCP_WIN_MAX_IN": 64240,
      "TCP_WIN_MAX_OUT": 0
    },
    "hids": null,
    "target": {
      "target_binary": 1,
      "attack_fine": "ddos",
      "label_scope": "synthetic_scenario_assumption",
      "empirically_verified": false
    }
  },
  {
    "input_contract": "single-observation-v1",
    "observation_id": "synthetic:scanning",
    "device_id": "SF-SRV-01",
    "observed_at": "2026-12-01T12:00:00+09:00",
    "profile": "nf",
    "synthetic": true,
    "scenario": "서비스 탐색 과정의 응답 없는 단일 TCP SYN 플로우",
    "nids": {
      "PROTOCOL": 6,
      "IN_BYTES": 60,
      "IN_PKTS": 1,
      "OUT_BYTES": 0,
      "OUT_PKTS": 0,
      "DURATION_IN": 0,
      "DURATION_OUT": 0,
      "MAX_IP_PKT_LEN": 60,
      "TCP_FLAGS": 2,
      "CLIENT_TCP_FLAGS": 2,
      "SERVER_TCP_FLAGS": 0,
      "TCP_WIN_MAX_IN": 1024,
      "TCP_WIN_MAX_OUT": 0
    },
    "hids": null,
    "target": {
      "target_binary": 1,
      "attack_fine": "scanning",
      "label_scope": "synthetic_scenario_assumption",
      "empirically_verified": false
    }
  }
];
