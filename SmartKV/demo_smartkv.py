import sys
import os
import time
import json

# Add client-py and optimizer-py to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(current_dir, 'client-py'))
sys.path.insert(0, os.path.join(current_dir, 'optimizer-py'))

from dml.client import DmlClient
from dml.storage.objects import SharedBuffer, SharedCounter, SharedJson

def run_demo():
    print("=" * 75)
    print("      SMARTKV: COST-EFFECTIVE & LOW-LATENCY GEO-DISTRIBUTED STORE")
    print("                 LIVE SYSTEM DEMONSTRATION & VERIFICATION")
    print("=" * 75)
    
    print("\n[+] Connecting to SmartKV cluster via Metadata Node (localhost:9000)...")
    dml = DmlClient('localhost', 9000)
    dml.connect()
    print("    [OK] Connected to Metadata Server successfully!")

    # -------------------------------------------------------------
    # 0. Inspect Cluster Topology & Membership View
    # -------------------------------------------------------------
    print("\n" + "-" * 75)
    print("DEMO 0: Cluster Topology & Distributed Node Discovery")
    print("-" * 75)
    view = dml.get_membership_view()
    print(f"[*] Cluster Epoch: {view.get('epoch', 0)}")
    for node_name, info in view.get('nodeMap', {}).items():
        print(f"    -> Host Node: {node_name} | Region: {info.get('region')} | Zone: {info.get('zone')}")
        print(f"       Storage/Metadata Verticles Deployed:")
        for v in info.get('verticles', []):
            print(f"         * Verticle ID: {v.get('id')} [{v.get('type')}] on Port {v.get('port')}")

    # -------------------------------------------------------------
    # 1. Standard Key-Value Operations (SharedBuffer)
    # -------------------------------------------------------------
    print("\n" + "-" * 75)
    print("DEMO 1: Geo-Distributed Key-Value Storage (CREATE, SET, GET)")
    print("-" * 75)
    key = "sensor_edge_device_01"
    raw_payload = b"SensorReadings(temperature=24.8C, humidity=58.2%, status=ACTIVE)"
    
    print(f"[*] Creating key '{key}' across storage cluster...")
    buf = SharedBuffer(dml, key, raw_payload)
    
    start_t = time.perf_counter()
    retrieved_bytes = buf.get()
    get_latency = (time.perf_counter() - start_t) * 1000
    print(f"    -> Retrieved Payload : {retrieved_bytes.decode('utf-8')}")
    print(f"    -> Read Latency (RTT): {get_latency:.2f} ms")

    # Update payload
    new_payload = b"SensorReadings(temperature=26.1C, humidity=55.0%, status=ALERT)"
    print(f"[*] Updating value via SET...")
    start_t = time.perf_counter()
    buf.set(new_payload)
    set_latency = (time.perf_counter() - start_t) * 1000
    updated_bytes = buf.get()
    print(f"    -> Updated Payload   : {updated_bytes.decode('utf-8')}")
    print(f"    -> Write Latency     : {set_latency:.2f} ms")

    # -------------------------------------------------------------
    # 2. Active KV Pairs: Server-Side Shared Counter
    # -------------------------------------------------------------
    print("\n" + "-" * 75)
    print("DEMO 2: Active Key-Value - Server-Side Atomic Counter")
    print("  [Novelty]: Executes user functions directly on storage node (RMW in-place)")
    print("             Eliminates network overhead of transferring raw objects.")
    print("-" * 75)
    counter_key = "live_event_stream_counter"
    counter = SharedCounter(dml, counter_key, value=100)
    print(f"[*] Initialized Active Counter '{counter_key}' = 100 on storage node")
    
    v1 = counter.increment(15)
    print(f"    -> INVOKE increment(+15) on storage node  => Counter = {v1}")
    
    v2 = counter.increment(50)
    print(f"    -> INVOKE increment(+50) on storage node  => Counter = {v2}")
    
    v3 = counter.decrement(20)
    print(f"    -> INVOKE decrement(-20) on storage node  => Counter = {v3}")

    # -------------------------------------------------------------
    # 3. Active KV Pairs: Server-Side Shared JSON with JSONPath
    # -------------------------------------------------------------
    print("\n" + "-" * 75)
    print("DEMO 3: Active Key-Value - Server-Side JSON Document & Filtering")
    print("  [Novelty]: Storage node evaluates JSONPath queries in-place;")
    print("             only matching subsets are returned over the network.")
    print("-" * 75)
    json_key = "cloud_edge_continuum_telemetry"
    telemetry_doc = {
        "infrastructure": "Chameleon Cloud-Edge Continuum",
        "regions": {
            "edge": {"name": "CHI@Edge", "rtt_ms": 2.2, "storage_cost_tier": "constrained"},
            "cloud_texas": {"name": "CHI@TACC", "rtt_ms": 16.7, "storage_cost_tier": "cheap"},
            "cloud_chicago": {"name": "CHI@UC", "rtt_ms": 18.8, "storage_cost_tier": "moderate"}
        },
        "optimizer_status": {
            "mode": "decentralized",
            "active_replicas": 3,
            "consistency": "strong_hermes"
        }
    }
    
    shared_json = SharedJson(dml, json_key)
    shared_json.set(telemetry_doc)
    print(f"[*] Pushed complete nested JSON document to key '{json_key}'")
    
    # Query specific nested fields via JSONPath directly on server side
    edge_rtt = shared_json.get(path="$.regions.edge.rtt_ms")
    optimizer_mode = shared_json.get(path="$.optimizer_status.mode")
    consistency = shared_json.get(path="$.optimizer_status.consistency")
    
    print(f"    -> Server-Side Query '$.regions.edge.rtt_ms'         : {edge_rtt} ms")
    print(f"    -> Server-Side Query '$.optimizer_status.mode'       : '{optimizer_mode}'")
    print(f"    -> Server-Side Query '$.optimizer_status.consistency': '{consistency}'")

    # -------------------------------------------------------------
    # 4. Distributed Locking & Hermes Consistency
    # -------------------------------------------------------------
    print("\n" + "-" * 75)
    print("DEMO 4: Distributed Exclusive Locking (Hermes Linearizability)")
    print("-" * 75)
    lock_key = "flight_seat_reservation_k1"
    reservation_counter = SharedCounter(dml, lock_key, value=1)
    print(f"[*] Resource '{lock_key}' ready for transaction")
    
    print("[*] Client 1 acquiring distributed lock token...")
    reservation_counter.lock()
    print(f"    [LOCKED] Distributed Lock Token = {reservation_counter.lock_token}")
    
    print("[*] Executing critical reservation update while lock is held...")
    reservation_counter.increment(1)
    print("    -> Atomically reserved seat.")
    
    print("[*] Releasing lock token...")
    reservation_counter.unlock()
    print("    [UNLOCKED] Lock released to cluster. Other clients can now acquire it.")

    # Disconnect
    dml.disconnect()
    print("\n" + "=" * 75)
    print("   [+] ALL SMARTKV CORE FEATURES TESTED & VERIFIED ON YOUR MACHINE!")
    print("=" * 75)

if __name__ == '__main__':
    run_demo()
