"""Trigger an SNMP poll for a single device. Usage: python poll_device.py <id>."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from acsmon_client import AcsMonitorClient

if len(sys.argv) < 2:
    sys.exit("Usage: python examples/poll_device.py <device_id>")

device_id = int(sys.argv[1])

api = AcsMonitorClient(
    os.environ.get("ACSMON_BASE_URL", "http://localhost"),
    os.environ.get("ACSMON_TOKEN"),
)
if not api.token:
    api.login(os.environ["ACSMON_EMAIL"], os.environ["ACSMON_PASSWORD"])

device = api.device(device_id)
print(f"Polling {device['name']} ({device['ip_address']})…", file=sys.stderr)

result = api.poll_device(device_id)
print(json.dumps(result, indent=2))
