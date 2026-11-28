import json
import subprocess
from collections import Counter, defaultdict

PCAP = "lr5_v01.pcap"
TARGET_IP = "10.41.173.17"

def run_tshark(display_filter, fields):
    cmd = ["tshark", "-r", PCAP, "-Y", display_filter, "-T", "fields"]
    for f in fields:
        cmd.extend(["-e", f])
    env = {"TZ": "UTC", "PATH": "/usr/bin:/bin"}
    out = subprocess.check_output(cmd, env=env, text=True)
    return [line.split("\t") for line in out.strip().splitlines() if line]

# 1. Аналіз SYN-сканування
syn_rows = run_tshark("tcp.flags.syn==1 && tcp.flags.ack==0", ["frame.time", "ip.src", "ip.dst", "tcp.dstport"])
syn_by_src = defaultdict(list)
for ts, src, dst, port in syn_rows:
    syn_by_src[src].append((ts, dst, port))

scanner_ip, scanner_events = max(syn_by_src.items(), key=lambda x: len(x[1]))
scan_ports = {e[2] for e in scanner_events}

# 2. Аналіз UDP Flood
udp_rows = run_tshark(f"udp && ip.dst=={TARGET_IP}", ["frame.time", "ip.src"])
udp_sources = {r[1] for r in udp_rows}
dos_start = udp_rows[0][0]
dos_end = udp_rows[-1][0]

# 3. Зведення сповіщень Suricata (custom.rules)
alerts = Counter()
with open("out_custom/eve.json") as f:
    for line in f:
        rec = json.loads(line)
        if rec.get("event_type") == "alert":
            alerts[rec["alert"]["signature"]] += 1

report = {
    "pcap": PCAP,
    "port_scan": {
        "source_ip": scanner_ip,
        "target_ip": TARGET_IP,
        "start_utc": scanner_events[0][0],
        "end_utc": scanner_events[-1][0],
        "syn_count": len(scanner_events),
        "unique_ports": len(scan_ports)
    },
    "dos_attack": {
        "type": "UDP Flood",
        "target_ip": TARGET_IP,
        "start_utc": dos_start,
        "end_utc": dos_end,
        "packet_count": len(udp_rows),
        "unique_spoofed_sources": len(udp_sources)
    },
    "custom_suricata_alerts": dict(alerts)
}

with open("incident_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

print(json.dumps(report, indent=2, ensure_ascii=False))
