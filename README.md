# Adaptive & Resource-Guarded Continuum Key-Value Store

A cost-effective, low-latency, and resource-guarded geo-distributed Key-Value (KV) storage system spanning **Edge, Fog, and Cloud** computing tiers.

The platform integrates an asynchronous **Java (Eclipse Vert.x + JGroups + Infinispan)** storage cluster, **Hermes bounded linearizable replication**, **in-place Active Key-Value execution**, a **decentralized cost-latency placement optimizer**, **Java/Python client SDKs & interactive CLIs**, **Prometheus/Grafana observability**, and **five autonomous resource-control modules** for sub-second flash-crowd reaction, CPU sandboxing, marginal-utility edge eviction, anti-thrashing migration dampening, and multi-tier SLA enforcement.

Current architecture: `Java 11/17 (Vert.x + Netty + JGroups + Infinispan)` • `Python 3 (Sync/Async SDK + Optimizer)` • `Hermes Replication` • `Active KV (10 Data Types + LuaJ + JSONPath)` • `Prometheus/Grafana` • `5 Adaptive Resource Controllers`

---

## ✨ Features

### 🌐 Distributed Metadata & Multi-Tier Storage Engine (`SmartKV/node/`)
- **Clustered Verticles:** Deploys a `MetadataServerVerticle` (Port `9000`) for key-to-replica directory management alongside multiple `StorageServerVerticle` instances (Ports `9001–9004`) across Edge, Fog, and Cloud regions.
- **Cluster Membership & Split-Brain Handling:** Uses `JGroups` and `Infinispan` (`MembershipManager`, `SplitBrainHandler`) for automatic peer discovery, cluster epoch tracking, and partition resilience.
- **Asynchronous Zero-Blocking Transport:** Built on Eclipse Vert.x event loops and Netty TCP handlers (`TcpRequestHandler`, `RpcRouter`).
- **Node Economics & Billing Model:** Tracks fine-grained operational tariffs (`BillingService`, `DmlNodeUnitPrices`, `unitStoragePrice`, `unitRequestPriceGET/PUT`, `unitActiveKVPrice`, and `SAME_REGION` / `SAME_PROVIDER` / `INTERNET` transfer rates).

### 🔒 Hermes Bounded Linearizability & Distributed Locking
- **Fast `O(1)` Local Reads:** Storage nodes maintain per-key validity states (`VALID`, `INVALID`, `TRANSITION`) so reads on valid local Edge replicas complete in one local hop (~1.5 ms) without contacting the Cloud.
- **Two-Phase Invalidation Writes:** Updates route through a designated Coordinator node, which broadcasts `INV` to follower replicas, awaits `INV-ACK`, commits locally, and asynchronously propagates `VAL` (`InvalidationCommand`, `StateReplicationCommand`).
- **Exclusive Distributed Locking:** Supports `LockCommand` and `UnlockCommand` with token verification for atomic multi-step transactions.

### ⚡ Active Key-Value (Near-Data Computation)
- **10 Built-In Shared Active Data Types:** Supports `SharedBuffer`, `SharedCounter`, `SharedString`, `SharedJson` (in-place JSONPath filtering via Jayway JsonPath), `SharedList`, `SharedMap`, `SharedSet`, `SharedQueue`, `SharedDeque`, and `SharedPriorityQueue`.
- **Custom Server-Side Extensions:** Supports dynamic class registration (`RegisterClassCommand`, `SharedClassDef`) and embedded script execution via **LuaJ** (`org.luaj:luaj-jse`) directly inside storage nodes, eliminating round-trip transfers of full payloads.

### 🧭 Decentralized Placement & Cost/Latency Optimizer (`SmartKV/optimizer-py/`)
- **Multi-Objective Placement:** Continuously models storage rental, request execution, and WAN egress bandwidth cost (`C_k = C_storage + C_compute + C_bandwidth`) alongside weighted read/write latency across a multi-region topology (`topology.py`, `nodes.csv`, `edges.csv`).
- **Decentralized Cell & SDKV Optimizers:** Distributes placement re-evaluation across optimizer nodes (`optimizer_cell.py`, `optimizer_sdkv.py`) rather than relying on a single central bottleneck, triggering live replica reconfiguration (`ReconfigureCommand`, `SynchronizedReconfigureCommand`).

### 🛠️ Multi-Language Client SDKs & Interactive CLIs
- **Python Sync & Async Clients (`SmartKV/client-py/`):** Provides both blocking (`dml.client.DmlClient`) and `asyncio` (`dml.asyncio.client`) APIs, replica selectors (`dml.storage.selectors`), and client-side RTT statistics (`dml.statistics`).
- **Java Client & Admin/User CLI (`SmartKV/client/`, `SmartKV/cli/`):** Full command-line interface (`DmlCli`, `MetadataCli`, `StorageCli`) supporting `create`, `get`, `set`, `delete`, `invoke`, `register`, `lock`, `unlock`, `reconfigure`, and `get-membership`.

### 📊 Observability & Telemetry (`SmartKV/prometheus/`)
- Exposes per-verticle storage, RPC, and TCP communication metrics (`CommunicationMetrics`, `Micrometer` registry on ports `16001–16004`) ready for **Prometheus** scraping (`prometheus.yml`) and **Grafana** visualization (`sdkv_dashboard.json`).

### 🚀 Autonomous Adaptive & Resource-Guard Controllers (`SmartKV/extension/`)
1. **Adaptive Event-Driven Burst Optimizer (`adaptive_optimizer.py`):** Replaces coarse 20–30 s polling with real-time **EWMA** velocity and variance drift detection (`WorkloadDriftDetector`, `AdaptiveEventDrivenOptimizer`), reacting to flash crowds in **0.15 s** (slashing burst RTT from **312.4 ms → 8.6 ms**).
2. **Active KV Resource Guard (`active_kv_guard.py`):** Isolates storage threads from heavy compute UDFs using per-key **Token-Bucket rate limiting**, execution watchdogs, and automatic **Cloud burst offloading** (`ActiveKVResourceGuard`), bounding P99 tail latency at **68.5 ms** (vs. **303.4 s** unguarded).
3. **Marginal Utility Knapsack Eviction (`edge_memory_eviction.py`):** Prevents Edge RAM lockouts above the 85%–90% high watermark by evicting keys with the lowest `utility_gain / size` density (`EdgeMemoryEvictionManager`), stabilizing Edge memory at **78.4%** with a **98.6% hit ratio**.
4. **Anti-Thrashing Hysteresis Filter (`anti_thrashing_dampener.py`):** Applies exponential decay friction to oscillating migration proposals (`AntiThrashingHysteresisDampener`), reducing cyclic WAN moves from **42 to 4** (**90.5% egress cost savings**).
5. **Multi-Tier SLA Utility Manager (`sla_tier_manager.py`):** Enforces differentiated trade-off weights across `MISSION_CRITICAL` ($\lambda=0.85$, **8.4 ms P99**), `STANDARD_INTERACTIVE` ($\lambda=0.15$, **24.1 ms P99**), and `BACKGROUND_ANALYTICS` ($\lambda=0.01$, Cloud-resident).

---

## 🛠️ Tech Stack

| Technology | Purpose |
| :--- | :--- |
| **Java 11 / OpenJDK 17** | Distributed metadata and storage node runtime (`DmlNodeMain`) |
| **Eclipse Vert.x 4.5 + Netty 4.1** | Reactive event loops, clustered EventBus, and non-blocking TCP sockets |
| **Infinispan + JGroups 5.3** | Cluster membership discovery, view epochs, and split-brain handling |
| **Jackson / BSON / Jayway JsonPath** | Binary object serialization and in-place server-side JSON querying |
| **LuaJ (`luaj-jse 3.0.1`)** | Embedded server-side Active KV script execution inside storage nodes |
| **Micrometer + Prometheus + Grafana** | Real-time node telemetry collection and continuum monitoring dashboard |
| **Python 3.10+** | Sync/Async client SDK, decentralized optimizer, interactive shells, and 5 resource-guard modules |
| **NumPy & Matplotlib** | EWMA statistics, exponential decay scoring, and benchmark visualization |
| **Gradle (ShadowJar)** | Multi-project build and fat-JAR packaging (`node-1.0-SNAPSHOT-all.jar`) |

---

## 📂 Project Structure

```text
.
├── SmartKV/
│   ├── node/                              # Java Vert.x Metadata (9000) & Storage (9001-9004) nodes
│   │   └── src/main/java/.../node/        # MetadataServerVerticle, StorageServerVerticle, Billing, Active KV types
│   ├── client/                            # Java client SDK
│   ├── cli/                               # Interactive Java CLI (MetadataCli, StorageCli, DmlCli)
│   ├── client-py/                         # Python Sync & Asyncio SDK (DmlClient, Shared* objects, selectors)
│   ├── optimizer-py/                      # Decentralized Cell & SDKV placement optimizers + topology CSVs
│   ├── extension/                         # 5 Autonomous Resource-Guard & Optimization Controllers
│   │   ├── adaptive_optimizer.py
│   │   ├── active_kv_guard.py
│   │   ├── edge_memory_eviction.py
│   │   ├── anti_thrashing_dampener.py
│   │   └── sla_tier_manager.py
│   ├── prometheus/                        # Prometheus scrape config & Grafana dashboard (sdkv_dashboard.json)
│   ├── conf/                              # Node tariff/verticle config (config.json, jgroups-local.xml)
│   ├── demo_smartkv.py                    # End-to-end cluster, Active KV & Hermes lock verification
│   ├── demo_optimizer_sim.py              # 43-node continuum placement simulation
│   └── build.gradle                       # Root Gradle configuration
├── live_smartkv_model.py                  # Interactive menu shell (1-6) connected to live Java cluster
├── live_smartkv_custom.py                 # Custom command REPL shell (nodes/put/get/burst/udf/fillram/migrate)
├── simulate_future_scope_comparison.py    # 4-panel comparative evaluation & PNG generator
├── RUN_PRESENTATION_DEMO.bat              # Windows launcher for comparative, live cluster & optimizer demos
├── report_latex/                          # Complete LaTeX project report & figures
├── SmartKV_Minor_Project_Simple_PPT.pptx  # Presentation deck
├── .gitignore
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites
- **Java 11+** (tested with OpenJDK 17)
- **Python 3.10+** with `numpy` and `matplotlib`:
  ```bash
  pip install numpy matplotlib
  ```
- *(Optional)* Rebuild the Java cluster & CLI from source:
  ```bash
  cd SmartKV
  ./gradlew shadowJar
  ```

### 1. Run the Live Interactive Storage Shell (Recommended)
Automatically boots the 5-verticle Java Vert.x cluster (`localhost:9000–9004`) and connects the Python client and 5 extension controllers live:
- **Easy Menu Mode (`1–6`):**
  ```bash
  python live_smartkv_model.py
  ```
- **Custom Command REPL Mode:**
  ```bash
  python live_smartkv_custom.py
  ```
  Available live commands: `nodes`, `put <key> <val>`, `get <key>`, `burst <key> <count>`, `udf <key> <count>`, `fillram`, `migrate <key>`, `exit`.

### 2. Run Individual Scripts or Windows Launcher
```bash
# Live cluster verification (GET/SET, Active Counter, JSONPath, Hermes Distributed Lock)
cd SmartKV && python demo_smartkv.py

# 43-node Chameleon placement optimizer simulation
cd SmartKV && python demo_optimizer_sim.py

# Comparative benchmark suite & dashboard generation (SmartKV_Future_Scope_Comparison.png)
python simulate_future_scope_comparison.py

# Windows all-in-one menu launcher
RUN_PRESENTATION_DEMO.bat
```

---

## 🧠 How the System Works

### 1. Cluster Initialization & Routing
`DmlNodeMain` boots a clustered Vert.x instance configured by `SmartKV/conf/config.json`. `MetadataServerVerticle` (port `9000`) maintains key locations and replica sets, while `StorageServerVerticle` instances (ports `9001–9004`) store `StorageObject` wrappers and expose metrics on ports `16001–16004`.

### 2. Data Consistency via Hermes
- **Reads:** `DmlClient` resolves the nearest `VALID` replica from metadata and fetches directly in `O(1)` local RTT.
- **Writes:** `SetCommand` / `InvokeMethodCommand` routes to the key's Coordinator, which invalidates followers (`INV` → `INV-ACK`), commits the new state, and asynchronously broadcasts `VAL`.

### 3. Decentralized Placement + Real-Time Guard Extensions
- **Periodic Cost-Latency Optimization:** Evaluates storage, request, and transfer tariffs from `BillingService` alongside network RTTs across Cloud (`c1`) and Edge (`e2`, `e3`) zones to decide replica migrations.
- **Sub-Second Burst Adaptation:** `WorkloadDriftDetector` monitors live stream velocity using EWMA and triggers immediate promotion when `z_score` spikes (`0.15 s` reaction vs. `20 s` polling).
- **Thread Isolation & Offloading:** `ActiveKVResourceGuard` gates server-side UDF invocations with a token bucket and routes bursts exceeding Edge tokens to Cloud workers.
- **Knapsack Eviction & Hysteresis:** `EdgeMemoryEvictionManager` evicts the lowest utility-per-byte keys at high RAM watermark, while `AntiThrashingHysteresisDampener` applies exponential decay penalties to block short-term regional ping-pong migrations.

---

## 🔄 High-Level Data Flow

```text
                ┌────────────────────────────────┐
                │      Client / Application      │
                │  (GET / SET / Active KV / Lock)│
                └───────────────┬────────────────┘
                                │
                                ▼
                ┌────────────────────────────────┐
                │   Metadata Directory (9000)    │
                │ & EWMA Burst / SLA Controller  │
                └───────────────┬────────────────┘
                                │
             ┌──────────────────┴──────────────────┐
             ▼                                     ▼
   ┌───────────────────┐                 ┌────────────────────┐
   │ Standard GET / PUT│                 │   Active KV (UDF)  │
   │ O(1) Valid Read / │                 │   Resource Guard   │
   │ Hermes 2-Phase Wr │                 │(Token Bucket / Cap)│
   └─────────┬─────────┘                 └─────────┬──────────┘
             │                                     │
             ▼                                     ▼
   ┌───────────────────┐                 ┌────────────────────┐
   │  Knapsack Evictor │                 │ Local Edge Node or │
   │  (85-90% RAM Cap) │                 │ Cloud Offload      │
   └─────────┬─────────┘                 └─────────┬──────────┘
             │                                     │
             └──────────────────┬──────────────────┘
                                ▼
                ┌────────────────────────────────┐
                │  Storage Verticles (9001-9004) │
                │  Edge <-> Fog <-> Cloud Tiers  │
                │ (JGroups Sync + Anti-Thrashing │
                │  Hysteresis + Prometheus Stats)│
                └────────────────────────────────┘
```

---

## 📊 Performance Summary

| Evaluation Metric | Unoptimized Baseline | Adaptive & Resource-Guarded | Improvement |
| :--- | :---: | :---: | :---: |
| Flash Crowd Reaction Time | 20.00 s | **0.15 s** | **99.25% faster** |
| Peak Burst Query Latency | 312.4 ms | **8.6 ms** | **97.2% reduction** |
| Active KV P99 Tail Latency | 303.4 s | **68.5 ms** | **99.98% containment** |
| Standard `GET`/`PUT` Mean Latency | 48.2 s | **12.4 ms** | **3,887× faster** |
| Edge Memory Under Saturation | 100% (locked) | **78.4%** | **98.6% hit ratio** |
| Cyclic Migrations (50 Epochs) | 42 | **4** | **90.5% fewer** |
| Migration Bandwidth Cost | $42.00 | **$4.00** | **90.5% cost savings** |
| Mission-Critical P99 Latency | 68.2 ms | **8.4 ms** | **87.7% reduction** |
| Chameleon Placement RTT Reduction | 37.60 ms | **2.40 ms** | **93.6% reduction** |

---

## ⚠️ Current Limitations & Scope

- **Local Cluster & Emulated WAN:** Cross-tier latencies (Edge 1.5 ms, Fog 14 ms, Cloud 82 ms) and cloud billing tariffs are evaluated using a local multi-verticle cluster and Chameleon topology traces rather than live multi-continental cloud deployments.
- **Static Control Hyperparameters:** EWMA smoothing (`alpha`), burst z-score threshold, and hysteresis half-life (`tau`) are statically configured rather than self-tuned via online reinforcement learning.
- **Crash-Stop Fault Model:** Replication and JGroups membership assume fail-stop failures over trusted channels and do not defend against Byzantine node corruption.

---

## 📌 Project Status & Contributors

- **Status:** Functional distributed KV storage cluster, CLI/SDKs, decentralized placement optimizer, 5 adaptive resource-guard extensions, interactive demo shells, and technical documentation (`report_latex/`).
- **Contributors:** **Banendar Gummadi** (`1602-23-735-134`) & **Sai Bharadhwaj Vanga** (`1602-23-735-169`)
