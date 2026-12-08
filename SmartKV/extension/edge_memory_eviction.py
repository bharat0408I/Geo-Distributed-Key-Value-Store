class EdgeMemoryEvictionManager:
    """
    Solves Loophole 1: The 'Edge Memory Full' Trap in Algorithm 1.
    Base SmartKV simply checks 'if free_memory >= key_size'. If full, it greedily
    blocks new hot keys. 
    
    This upgrade implements Marginal Utility Knapsack Eviction:
    It ranks stored keys by Utility-per-Byte (delta_U / size) and demotes
    cold/low-value replicas back to the cloud when capacity exceeds high watermark.
    """
    def __init__(self, max_capacity_bytes=8 * 1024 * 1024, high_watermark=0.85):
        self.max_capacity = max_capacity_bytes
        self.high_watermark = high_watermark * max_capacity_bytes
        self.used_memory = 0
        self.stored_keys = {} # key -> {size, utility_value, last_access}

    def allocate_or_evict(self, incoming_key, key_size, utility_gain):
        """
        Attempts to store incoming_key. If memory exceeds high watermark,
        evicts the lowest marginal-utility key(s).
        """
        required_space = (self.used_memory + key_size) - self.high_watermark
        
        evicted_keys = []
        if required_space > 0:
            # Sort existing keys by utility-per-byte in ascending order (worst first)
            sorted_candidates = sorted(
                self.stored_keys.items(),
                key=lambda item: (item[1]['utility_value'] / max(item[1]['size'], 1))
            )

            freed_space = 0
            for candidate_key, meta in sorted_candidates:
                # Do not evict if candidate has higher utility density than the incoming key!
                candidate_density = meta['utility_value'] / meta['size']
                incoming_density = utility_gain / key_size
                
                if candidate_density >= incoming_density:
                    # New key does not justify evicting remaining existing keys
                    break

                evicted_keys.append(candidate_key)
                freed_space += meta['size']
                if freed_space >= required_space:
                    break

            if freed_space < required_space and (self.used_memory + key_size > self.max_capacity):
                # Cannot accommodate without hurting higher-priority keys
                return {
                    "accepted": False,
                    "reason": "INSUFFICIENT_MARGINAL_UTILITY",
                    "evicted": []
                }

            # Commit evictions
            for ek in evicted_keys:
                self.used_memory -= self.stored_keys[ek]['size']
                del self.stored_keys[ek]

        # Allocate space for incoming key
        self.stored_keys[incoming_key] = {
            "size": key_size,
            "utility_value": utility_gain,
            "allocated_at": 1.0
        }
        self.used_memory += key_size

        return {
            "accepted": True,
            "evicted": evicted_keys,
            "used_memory_bytes": self.used_memory,
            "capacity_utilization_pct": (self.used_memory / self.max_capacity) * 100
        }
