# Continuum Storage Node & Placement Engine

Core distributed storage node (Java 17 / Eclipse Vert.x / Netty / JGroups), Python client SDK, placement optimizer, and adaptive resource-guard modules.

## Prerequisites

- Java 17+ (OpenJDK 17 recommended)
- Python 3.10+ (`numpy`, `matplotlib`)
- Gradle (wrapper included: `./gradlew`)

## Build & Run Storage Node

1. Optionally set `DML_HOSTNAME` (defaults to `localhost`).
2. Run using Gradle:
   ```bash
   ./gradlew -p node run
   ```
3. Or build the standalone fat JAR:
   ```bash
   ./gradlew shadowJar
   ```

## Modules

- `node/` — Asynchronous Vert.x metadata & storage servers with Hermes bounded linearizable replication
- `client/` & `client-py/` — Java and Python client SDKs (`SharedBuffer`, `SharedCounter`, `SharedJson`, distributed locks)
- `optimizer-py/` — Decentralized placement and cost-latency optimizer
- `extension/` — Adaptive EWMA burst detector, Active KV token-bucket CPU guard, marginal-utility knapsack eviction, anti-thrashing hysteresis filter, and multi-tier SLA manager
