IMAGE := tcp-mininet-demo
CAPTURES := ./captures
# macOS 默认用 open -a Wireshark；若在 Linux 可改成 wireshark 或 xdg-open
WIRESHARK ?= open -a Wireshark

.PHONY: build normal syn-drop ack-drop data-loss shell clean \
	normal-open syn-drop-open ack-drop-open data-loss-open

build:
	docker build -t $(IMAGE) .

normal: build
	mkdir -p $(CAPTURES)
	docker run --rm --privileged -v "$(CAPTURES)":/captures $(IMAGE)

syn-drop: build
	mkdir -p $(CAPTURES)
	docker run --rm --privileged -v "$(CAPTURES)":/captures -e SCENARIO=syn-drop $(IMAGE)

ack-drop: build
	mkdir -p $(CAPTURES)
	docker run --rm --privileged -v "$(CAPTURES)":/captures -e SCENARIO=ack-drop $(IMAGE)

data-loss: build
	mkdir -p $(CAPTURES)
	docker run --rm --privileged -v "$(CAPTURES)":/captures -e SCENARIO=data-loss $(IMAGE)

normal-open: normal
	$(WIRESHARK) "captures/handshake.pcap"

syn-drop-open: syn-drop
	$(WIRESHARK) "captures/handshake_syn_drop.pcap"

ack-drop-open: ack-drop
	$(WIRESHARK) "captures/handshake_ack_drop.pcap"

data-loss-open: data-loss
	$(WIRESHARK) "captures/data_loss.pcap"

shell: build
	docker run --rm -it --privileged -v "$(CAPTURES)":/captures -e SHELL_MODE=1 $(IMAGE)

clean:
	rm -f captures/*.pcap
