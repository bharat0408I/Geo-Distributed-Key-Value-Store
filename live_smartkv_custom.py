import os
import sys
import time
import socket
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
SMARTKV_DIR = os.path.join(ROOT, "SmartKV")
JAVA_EXE = r"C:\Program Files\ANSYS Inc\ANSYS Student\v252\AnsysEM\tp\jdk\17\bin\java.exe"
JAR_PATH = os.path.join(SMARTKV_DIR, "node", "build", "libs", "node-1.0-SNAPSHOT-all.jar")

for p in [
    os.path.join(SMARTKV_DIR, "client-py"),
    os.path.join(SMARTKV_DIR, "optimizer-py"),
    os.path.join(SMARTKV_DIR, "extension"),
]:
    if p not in sys.path:
        sys.path.insert(0, p)

from dml.client import DmlClient
from dml.storage.objects import SharedBuffer, SharedCounter
from adaptive_optimizer import AdaptiveEventDrivenOptimizer
from active_kv_guard import ActiveKVResourceGuard
from edge_memory_eviction import EdgeMemoryEvictionManager
from anti_thrashing_dampener import AntiThrashingHysteresisDampener


def is_port_open(port=9000):
    s = socket.socket()
    ok = (s.connect_ex(("127.0.0.1", port)) == 0)
    s.close()
    return ok


def boot_cluster():
    if is_port_open(9000):
        print("[OK] Java Vert.x cluster already running on localhost:9000.")
        return None, None
    env = os.environ.copy()
    env["VERTX_CONFIG_PATH"] = os.path.join("conf", "config.json")
    log_f = open(os.path.join(os.environ.get("TEMP", "."), "smartkv_custom_model.log"), "w")
    proc = subprocess.Popen(
        [JAVA_EXE, "-Dvertx.jgroups.config=conf/jgroups-local.xml",
         "--add-opens", "java.base/java.util=ALL-UNNAMED",
         "--add-opens", "java.base/java.lang=ALL-UNNAMED",
         "-Djdk.attach.allowAttachSelf", "-jar", JAR_PATH],
        cwd=SMARTKV_DIR, env=env, stdout=log_f, stderr=subprocess.STDOUT
    )
    print("[+] Booting 5-verticle Java Vert.x + Hermes cluster...")
    for i in range(40):
        if is_port_open(9000):
            print(f"[OK] Cluster online in {(i+1)*0.5:.1f}s!")
            return proc, log_f
        time.sleep(0.5)
    raise RuntimeError("Java cluster failed to start on port 9000.")


def print_help():
    print("""
Custom Interactive Commands:
  nodes                  Show live Java Vert.x cluster nodes & ports
  put <key> <value>      Store key-value in Java cluster + Edge RAM tracker
  get <key>              Read key from Java cluster & measure live RTT (ms)
  burst <key> <count>    Send <count> live GETs & check EWMA Burst Detector
  udf <key> <count>      Run <count> Active KV increments via CPU Resource Guard
  fillram                Fill Edge RAM to 80% then insert hot key (Knapsack Evict)
  migrate <key>          Test Anti-Thrashing Hysteresis Filter on oscillating key
  help                   Show this menu
  exit                   Disconnect and shut down Java cluster
""")


def main():
    java_proc, log_f = boot_cluster()
    dml = DmlClient("localhost", 9000)
    dml.connect()

    buffers = {}
    counters = {}
    t_clock = [0.0]

    burst_opt = AdaptiveEventDrivenOptimizer(lambda k, z, is_emergency=False: f"PROMOTED {k}", base_interval=30.0)
    kv_guard = ActiveKVResourceGuard(max_requests_per_sec=100, burst_capacity=50)
    evictor = EdgeMemoryEvictionManager(max_capacity_bytes=5 * 1024 * 1024, high_watermark=0.85)
    dampener = AntiThrashingHysteresisDampener(penalty_multiplier=2.5, half_life_sec=120.0)

    print("=" * 72)
    print("  SMARTKV EXTENDED — CUSTOM COMMAND STORAGE SHELL")
    print("=" * 72)
    print_help()

    try:
        while True:
            try:
                raw = input("SmartKV> ").strip()
            except EOFError:
                break
            if not raw:
                continue
            parts = raw.split()
            cmd = parts[0].lower()

            if cmd in ("exit", "quit"):
                break
            elif cmd == "help":
                print_help()
            elif cmd == "nodes":
                view = dml.get_membership_view()
                print(f"Cluster Epoch: {view.get('epoch', 0)}")
                for node, info in view.get("nodeMap", {}).items():
                    print(f"  Host: {node} | Region: {info.get('region')} | Zone: {info.get('zone')}")
                    for v in info.get("verticles", []):
                        print(f"    -> Verticle {v.get('id')} [{v.get('type')}] Port {v.get('port')}")

            elif cmd == "put" and len(parts) >= 3:
                k = parts[1]
                val = " ".join(parts[2:]).encode("utf-8")
                t0 = time.perf_counter()
                if k in buffers:
                    buffers[k].set(val)
                else:
                    buffers[k] = SharedBuffer(dml, k, val)
                ms = (time.perf_counter() - t0) * 1000
                alloc = evictor.allocate_or_evict(k, max(1024, len(val) * 1024), utility_gain=100.0)
                used_pct = evictor.used_memory / evictor.max_capacity * 100
                print(f"[PUT OK] '{k}' stored in Java cluster ({ms:.2f} ms) | Edge RAM: {used_pct:.1f}% | Evicted: {alloc['evicted']}")

            elif cmd == "get" and len(parts) == 2:
                k = parts[1]
                if k not in buffers:
                    print(f"[MISS] Key '{k}' not created in this session yet. Use: put {k} <value>")
                    continue
                t0 = time.perf_counter()
                data = buffers[k].get()
                ms = (time.perf_counter() - t0) * 1000
                t_clock[0] += 1.0
                ev = burst_opt.process_incoming_stream(k, "edge_zone1", t_clock[0], 50.0)
                print(f"[GET OK] '{k}' = {data.decode('utf-8')} | RTT: {ms:.2f} ms | BurstTriggered: {ev['triggered']}")

            elif cmd == "burst" and len(parts) >= 2:
                k = parts[1]
                n = int(parts[2]) if len(parts) >= 3 else 100
                if k not in buffers:
                    buffers[k] = SharedBuffer(dml, k, b"live_burst_payload")
                lat = []
                t_start = time.perf_counter()
                for _ in range(n):
                    t0 = time.perf_counter()
                    buffers[k].get()
                    lat.append((time.perf_counter() - t0) * 1000)
                elapsed = max(0.001, time.perf_counter() - t_start)
                rate = n / elapsed
                t_clock[0] += 1.0
                ev = burst_opt.process_incoming_stream(k, "edge_zone1", t_clock[0], rate)
                print(f"[BURST] {n} live GETs in {elapsed*1000:.1f} ms ({rate:.0f} req/s) | Avg RTT: {sum(lat)/len(lat):.2f} ms")
                print(f"        EWMA Optimizer -> Checked stream ({rate:.0f} req/s)")

            elif cmd == "udf" and len(parts) >= 2:
                k = parts[1]
                n = int(parts[2]) if len(parts) >= 3 else 100
                if k not in counters:
                    counters[k] = SharedCounter(dml, k, value=0)
                local_ok, offloaded = 0, 0
                t0 = time.perf_counter()
                for _ in range(n):
                    res = kv_guard.execute_with_guard(lambda: counters[k].increment(1), k, "edge_zone1", "edge")
                    if res.get("protection") == "SANDBOX_VERIFIED":
                        local_ok += 1
                    else:
                        offloaded += 1
                total_ms = (time.perf_counter() - t0) * 1000
                print(f"[ACTIVE KV] Counter '{k}' final value = {counters[k].get()} | Total time: {total_ms:.1f} ms")
                print(f"            Resource Guard -> Local Edge: {local_ok} | Offloaded to Cloud: {offloaded}")

            elif cmd == "fillram":
                for i in range(4):
                    evictor.allocate_or_evict(f"cold_video_{i}", 1 * 1024 * 1024, utility_gain=5.0)
                print(f"[RAM] Edge RAM filled to {evictor.used_memory/evictor.max_capacity*100:.1f}% with cold keys.")
                res = evictor.allocate_or_evict("critical_alert_key", 1 * 1024 * 1024, utility_gain=500.0)
                print(f"[KNAPSACK] Inserted 'critical_alert_key' -> Accepted={res['accepted']} | Evicted={res['evicted']} | RAM Now={evictor.used_memory/evictor.max_capacity*100:.1f}%")

            elif cmd == "migrate" and len(parts) == 2:
                k = parts[1]
                for r in range(1, 5):
                    t_clock[0] += 10.0
                    res = dampener.evaluate_migration(k, raw_benefit=25.0, reconfig_cost=10.0, current_time=t_clock[0])
                    status = "APPROVED" if res["approved"] else "BLOCKED (Anti-Thrashing)"
                    print(f"  Round {r} (t={t_clock[0]:.0f}s): {status} | Penalty={res['hysteresis_penalty']:.2f}")

            else:
                print("Unknown command. Type 'help' to see available commands.")
    finally:
        try:
            dml.disconnect()
        except Exception:
            pass
        if java_proc is not None and java_proc.poll() is None:
            java_proc.terminate()
            java_proc.wait(timeout=5)
        if log_f is not None:
            log_f.close()
        print("[OK] Cluster shut down cleanly.")


if __name__ == "__main__":
    main()
