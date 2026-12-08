import numpy as np

class AntiThrashingHysteresisDampener:
    """
    Solves Loophole 2: 'Ping-Pong Migration Thrashing'.
    Base SmartKV evaluates each optimization round independently.
    In oscillating or diurnal workloads (e.g. alternating regional surges),
    it continuously migrates keys back and forth, burning massive network egress bills.
    
    This upgrade adds an Exponential Decay Hysteresis Penalty:
    Dampened_Benefit = xi - (penalty_factor * exp(-delta_t / tau) * Reconfig_Cost)
    """
    def __init__(self, penalty_multiplier=2.5, half_life_sec=120.0):
        self.penalty_mult = penalty_multiplier
        self.tau = half_life_sec / np.log(2)
        self.migration_history = {} # key -> list of timestamps

    def evaluate_migration(self, key, raw_benefit, reconfig_cost, current_time):
        """
        Calculates whether a migration should be approved or blocked by hysteresis dampening.
        """
        timestamps = self.migration_history.get(key, [])
        
        cumulative_penalty = 0.0
        for past_time in timestamps:
            delta_t = max(0.0, current_time - past_time)
            # Recent migrations apply an exponential dampening penalty
            decay_weight = np.exp(-delta_t / self.tau)
            cumulative_penalty += self.penalty_mult * decay_weight * reconfig_cost

        effective_benefit = raw_benefit - cumulative_penalty
        
        # Approval threshold: effective benefit must beat the reconfig cost
        is_approved = effective_benefit > reconfig_cost

        if is_approved:
            # Record this migration
            if key not in self.migration_history:
                self.migration_history[key] = []
            self.migration_history[key].append(current_time)
            # Prune old history (> 10 minutes)
            self.migration_history[key] = [t for t in self.migration_history[key] if (current_time - t) < 600]

        return {
            "approved": is_approved,
            "raw_benefit": raw_benefit,
            "hysteresis_penalty": cumulative_penalty,
            "effective_benefit": effective_benefit,
            "reconfig_cost": reconfig_cost,
            "total_past_migrations": len(self.migration_history.get(key, []))
        }
