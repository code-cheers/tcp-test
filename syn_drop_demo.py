#!/usr/bin/env python3
from time import sleep

from mininet.log import info, setLogLevel

from common import CAPTURE_DIR, build_net, safe_stop, start_tcpdump

CAPTURE_FILE = CAPTURE_DIR / "handshake_syn_drop.pcap"


def main():
    net = tcpdump = None
    try:
        net, h1, h2 = build_net()
        intf = h1.intfNames()[0]
        h1.cmd("iptables -w -I INPUT -p tcp --dport 5000 --syn -j DROP")
        tcpdump = start_tcpdump(h1, intf, CAPTURE_FILE)
        sleep(0.5)

        client_script = r'''
import socket
try:
    with socket.create_connection(("10.0.0.1", 5000), timeout=6) as s:
        print("client: connection unexpectedly succeeded", flush=True)
except Exception as exc:
    print("client: connect failed due to SYN drop:", exc, flush=True)
'''
        info(h2.cmd("python3 - <<'PY'\n%s\nPY" % client_script))
        sleep(3)
        info(f"*** Done. Capture at {CAPTURE_FILE}\n")
    finally:
        h1.cmd("iptables -w -D INPUT -p tcp --dport 5000 --syn -j DROP")
        safe_stop(tcpdump)
        if net:
            net.stop()


if __name__ == "__main__":
    setLogLevel("info")
    main()
