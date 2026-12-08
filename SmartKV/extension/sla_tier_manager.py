class SLATierManager:
    """
    Solves Loophole 3: 'Static Lambda Blindness' in Base SmartKV.
    Base SmartKV hardcodes lambda = 0.08 across ALL keys uniformly.
    This causes catastrophic failure for mixed multi-tenant systems:
    - Critical transaction keys are held back from edge placement to save pennies.
    - Background batch analytics keys are unnecessarily duplicated to edge nodes, wasting expensive RAM.
    
    This upgrade introduces Dynamic SLA-Modulated Lambda:
    Uk = lambda_k * Dk + ck
    """
    SLA_PROFILES = {
        "MISSION_CRITICAL": {
            "lambda": 0.85,
            "max_tolerated_rtt_ms": 10.0,
            "description": "Ultra-low latency priority (e.g., auth, live trading, robotics control)"
        },
        "STANDARD_INTERACTIVE": {
            "lambda": 0.15,
            "max_tolerated_rtt_ms": 50.0,
            "description": "Balanced speed-to-cost (e.g., social feed, user profile, recommendations)"
        },
        "BACKGROUND_ANALYTICS": {
            "lambda": 0.01,
            "max_tolerated_rtt_ms": 500.0,
            "description": "Lowest cost priority (e.g., IoT logs, telemetry archives, batch backups)"
        }
    }

    def __init__(self):
        self.key_sla_map = {}

    def register_key_sla(self, key, tier_name="STANDARD_INTERACTIVE"):
        if tier_name not in self.SLA_PROFILES:
            tier_name = "STANDARD_INTERACTIVE"
        self.key_sla_map[key] = tier_name

    def compute_sla_utility(self, key, total_rtt_ms, total_cost_usd):
        tier = self.key_sla_map.get(key, "STANDARD_INTERACTIVE")
        profile = self.SLA_PROFILES[tier]
        _lambda = profile["lambda"]
        
        # Weighted utility score
        utility = _lambda * total_rtt_ms + (total_cost_usd * 1000)
        
        sla_violated = (total_rtt_ms > profile["max_tolerated_rtt_ms"])
        
        return {
            "tier": tier,
            "lambda": _lambda,
            "utility": utility,
            "sla_violated": sla_violated,
            "target_rtt_ms": profile["max_tolerated_rtt_ms"]
        }
