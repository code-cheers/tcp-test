#!/usr/bin/env python3
import socket
from time import sleep

from mininet.log import info, setLogLevel

from common import CAPTURE_DIR, build_net, safe_stop, start_tcpdump

CAPTURE_FILE = CAPTURE_DIR / "handshake.pcap"


def start_server(host):
    script = r'''
import socket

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
        conn.settimeout(5)
        while True:
            data = conn.recv(1024)
            if not data:
                # Client closed (FIN received); ACK is sent by kernel.
                break
            conn.sendall(b"echo:" + data)
        # Delay before sending our FIN so ACK and FIN are separate steps.
        time.sleep(1)
        conn.shutdown(socket.SHUT_WR)
        time.sleep(1)
'''
    return host.popen("python3 -u - <<'PY'\n%s\nPY" % script, shell=True)


def main():
    net = server = tcpdump = None
    try:
        net, h1, h2 = build_net()
        intf = h1.intfNames()[0]
        tcpdump = start_tcpdump(h1, intf, CAPTURE_FILE)
        server = start_server(h1)
        sleep(1)

        client_script = r'''
import socket
with socket.create_connection(("10.0.0.1", 5000), timeout=5) as s:
    s.sendall(b"hello over tcp")
    data = s.recv(1024)
    print("client:", data.decode("utf-8", "ignore"))
    # Gracefully close from client side after a short pause.
    import time
    time.sleep(1)
'''
        info(h2.cmd("python3 - <<'PY'\n%s\nPY" % client_script))
        sleep(3)
        info(f"*** Done. Capture at {CAPTURE_FILE}\n")
    finally:
        safe_stop(server)
        safe_stop(tcpdump)
        if net:
            net.stop()


if __name__ == "__main__":
    setLogLevel("info")
    main()
