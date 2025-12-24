#!/usr/bin/env python3
from time import sleep

from mininet.log import info, setLogLevel

from common import CAPTURE_DIR, build_net, safe_stop, start_tcpdump

CAPTURE_FILE = CAPTURE_DIR / "handshake_ack_drop.pcap"


def start_server(host):
    script = r'''
import socket
import time

HOST = "10.0.0.1"
PORT = 5000

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen(1)
    print("server: listening", flush=True)
    conn, addr = s.accept()
    with conn:
        print(f"server: accepted {addr}", flush=True)
        time.sleep(5)
'''
    return host.popen("python3 -u - <<'PY'\n%s\nPY" % script, shell=True)


def main():
    net = server = tcpdump = None
    try:
        net, h1, h2 = build_net()
        intf = h1.intfNames()[0]
        # Drop all ACKs from client to server so the third ACK never arrives.
        h2.cmd("iptables -w -I OUTPUT -p tcp --dport 5000 --tcp-flags ACK ACK -j DROP")
        tcpdump = start_tcpdump(h1, intf, CAPTURE_FILE)
        server = start_server(h1)
        sleep(0.5)

        client_script = r'''
import socket
import time

start = time.time()
try:
    with socket.create_connection(("10.0.0.1", 5000), timeout=6) as s:
        elapsed = time.time() - start
        print(f"client: TCP state says connected in {elapsed:.2f}s; send should fail", flush=True)
        s.settimeout(2)
        try:
            s.sendall(b"hello")
            s.recv(10)
        except Exception as exc:
            print("client: send/recv failed due to ACK drop:", exc, flush=True)
except Exception as exc:
    elapsed = time.time() - start
    print(f"client: connect failed due to ACK drop after {elapsed:.2f}s: {exc}", flush=True)
'''
        info(h2.cmd("python3 - <<'PY'\n%s\nPY" % client_script))
        sleep(5)
        info(f"*** Done. Capture at {CAPTURE_FILE}\n")
    finally:
        h2.cmd("iptables -w -D OUTPUT -p tcp --dport 5000 --tcp-flags ACK ACK -j DROP")
        safe_stop(server)
        safe_stop(tcpdump)
        if net:
            net.stop()


if __name__ == "__main__":
    setLogLevel("info")
    main()
