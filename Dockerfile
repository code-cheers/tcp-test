FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        mininet \
        openvswitch-switch \
        bridge-utils \
        ethtool \
        iptables \
        iproute2 \
        iputils-ping \
        net-tools \
        tcpdump \
        python3 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /captures /opt/demo

WORKDIR /opt/demo
COPY common.py normal_demo.py syn_drop_demo.py ack_drop_demo.py data_loss_demo.py run_demo.sh /opt/demo/
RUN chmod +x /opt/demo/run_demo.sh

ENTRYPOINT ["/opt/demo/run_demo.sh"]
