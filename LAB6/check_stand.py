import urllib.request
import urllib.error
from datetime import datetime, timezone
import docker

URL = "http://127.0.0.1:8080/"
CONTAINERS = ["proxy", "lab-docker-app-1", "lab-docker-app-2", "db"]

now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
print(f"\n[{now}] === ПЕРЕВІРКА СТЕНДА ===")

client = docker.from_env()
for name in CONTAINERS:
    try:
        c = client.containers.get(name)
        print(f"  Docker SDK | {name:18s} -> {c.status}")
    except docker.errors.NotFound:
        print(f"  Docker SDK | {name:18s} -> not found")

try:
    with urllib.request.urlopen(URL, timeout=5) as resp:
        body = resp.read().decode("utf-8", errors="replace").strip()
        print(f"  HTTP Check | {URL} -> HTTP {resp.status} | Body: {body}")
except urllib.error.HTTPError as e:
    print(f"  HTTP Check | {URL} -> HTTP {e.code} ({e.reason})")
except Exception as e:
    print(f"  HTTP Check | {URL} -> Connection Error: {e}")
