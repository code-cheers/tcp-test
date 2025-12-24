#!/usr/bin/env python3
import subprocess
from time import sleep

from mininet.log import info, setLogLevel

from common import CAPTURE_DIR, build_net, safe_stop, start_tcpdump

CAPTURE_FILE = CAPTURE_DIR / "data_loss.pcap"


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
        conn.settimeout(2.0)
        start = time.time()
        received = 0
        while time.time() - start < 30:
            try:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                received += len(chunk)
            except socket.timeout:
                continue
        print(f"server: total received {received} bytes", flush=True)
'''
    return host.popen("python3 -u - <<'PY'\n%s\nPY" % script, shell=True)


def main():
    net = server = tcpdump = None
    h2 = None
    try:
        net, h1, h2 = build_net()
        intf = h1.intfNames()[0]
        tcpdump = start_tcpdump(h1, intf, CAPTURE_FILE)
        server = start_server(h1)
        sleep(0.5)

        client_script = r'''
import socket
import time

payload = b"c" * 50000
start = time.time()
with socket.create_connection(("10.0.0.1", 5000), timeout=5) as s:
    s.settimeout(3)
    # Send a tiny probe first, then pause so drop rule can be armed.
    s.sendall(b"ping")
    time.sleep(0.5)
    try:
        s.sendall(payload)
    except Exception as exc:
        print("client: sendall failed (expected under loss):", exc, flush=True)
    try:
        data = s.recv(len(payload) + 16)
        print("client: received", data[:32], "... total", len(data), flush=True)
    except Exception as exc:
        print("client: recv failed (expected under loss):", exc, flush=True)
elapsed = time.time() - start
print(f"client: finished in {elapsed:.2f}s", flush=True)
# Keep the socket open to allow retransmissions.
time.sleep(25)
'''
        client_proc = h2.popen(
            "python3 - <<'PY'\n%s\nPY" % client_script,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        # After the connection is up, start dropping client->server packets on h1.
        sleep(0.25)
        drop_rule = (
            "iptables -w -I INPUT -p tcp --dport 5000 "
            "-m conntrack --ctstate ESTABLISHED -j DROP"
        )
        info("*** Dropping established client->server data on h1\n")
        h1.cmd(drop_rule)
        client_output, _ = client_proc.communicate()
        info(client_output)
        info(f"*** Done. Capture at {CAPTURE_FILE}\n")
    finally:
        if h2:
            h1.cmd(
                "iptables -w -D INPUT -p tcp --dport 5000 "
                "-m conntrack --ctstate ESTABLISHED -j DROP"
            )
        safe_stop(server)
        safe_stop(tcpdump)
        if net:
            net.stop()


if __name__ == "__main__":
    setLogLevel("info")
    main()
