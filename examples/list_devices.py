"""List every device. Set ACSMON_TOKEN, or ACSMON_EMAIL + ACSMON_PASSWORD."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from acsmon_client import AcsMonitorClient

api = AcsMonitorClient(
    os.environ.get("ACSMON_BASE_URL", "http://localhost"),
    os.environ.get("ACSMON_TOKEN"),
)

if not api.token:
    email = os.environ.get("ACSMON_EMAIL")
    password = os.environ.get("ACSMON_PASSWORD")
    if not (email and password):
        sys.exit("Set ACSMON_TOKEN, or both ACSMON_EMAIL and ACSMON_PASSWORD")
    api.login(email, password)
    print(f"Logged in (token: {api.token[:12]}…)", file=sys.stderr)

print(f"{'ID':<5} {'Name':<30} {'IP':<16} {'Status':<9} Last polled")
print("-" * 90)

for d in api.devices(per_page=50):
    print(
        f"{d['id']:<5} {(d.get('name') or '')[:30]:<30} {d.get('ip_address', ''):<16} "
        f"{d.get('status', 'unknown'):<9} {d.get('last_polled_at', '—')}"
    )
