import os
from pathlib import Path
from time import sleep

from mininet.log import info
from mininet.net import Mininet
from mininet.node import OVSBridge
from mininet.nodelib import LinuxBridge
from mininet.link import TCLink

CAPTURE_DIR = Path("/captures")
os.environ.setdefault("SHELL", "/bin/bash")


def safe_stop(proc):
    if proc is None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=3)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def start_tcpdump(host, intf: str, capture_path: Path):
    capture_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = f"tcpdump -i {intf} -w {capture_path} tcp port 5000"
    info(f"*** Capturing on {intf} -> {capture_path}\n")
    return host.popen(cmd, shell=True)


def disable_offload(host):
    for intf in host.intfNames():
        host.cmd(f"ethtool -K {intf} tso off gso off gro off lro off")


def build_net():
    switch_mode = os.getenv("SWITCH_MODE", "linuxbridge").lower()
    switch_cls = LinuxBridge if switch_mode == "linuxbridge" else OVSBridge
    info(f"*** Building simple two-host topology (switch={switch_cls.__name__})\n")

    net = Mininet(
        controller=None,
        switch=switch_cls,
        link=TCLink,
        build=False,
        autoSetMacs=True,
    )

    s1 = net.addSwitch("s1")
    h1 = net.addHost("h1", ip="10.0.0.1/24")
    h2 = net.addHost("h2", ip="10.0.0.2/24")
    net.addLink(h1, s1)
    net.addLink(h2, s1)

    net.build()
    net.start()
    disable_offload(h1)
    disable_offload(h2)
    return net, h1, h2
