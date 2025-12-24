#!/usr/bin/env bash
set -euo pipefail

SWITCH_MODE="${SWITCH_MODE:-linuxbridge}"

if [[ $# -gt 0 ]]; then
  exec "$@"
fi

if [[ "$SWITCH_MODE" == "ovs" ]]; then
  echo "==> SWITCH_MODE=ovs; starting Open vSwitch service..."
  service openvswitch-switch start
else
  echo "==> SWITCH_MODE=linuxbridge; skipping Open vSwitch service"
fi

if [[ ! -d /captures ]]; then
  echo "==> /captures not found, creating (mount a host dir to persist pcaps)"
  mkdir -p /captures
fi

echo "==> Cleaning any stale Mininet state"
mn -c >/dev/null 2>&1 || true

if [[ "${SHELL_MODE:-0}" == "1" ]]; then
  echo "==> SHELL_MODE=1; dropping into shell with OVS started and state cleaned"
  exec bash
fi

SCENARIO="${SCENARIO:-normal}"
case "$SCENARIO" in
  normal) SCRIPT=/opt/demo/normal_demo.py ;;
  syn-drop) SCRIPT=/opt/demo/syn_drop_demo.py ;;
  ack-drop) SCRIPT=/opt/demo/ack_drop_demo.py ;;
  data-loss) SCRIPT=/opt/demo/data_loss_demo.py ;;
  *)
    echo "Unknown SCENARIO=$SCENARIO" >&2
    exit 1
    ;;
esac

echo "==> Running scenario: $SCENARIO"
python3 "$SCRIPT"
echo "==> Scenario finished; pcaps in /captures"
