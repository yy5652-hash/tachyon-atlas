"""Toy deterministic computation (a sanity object, not a solution to anything): seeded linear congruential
sequence and its running mean, written to out/result.json."""
import json, os
seed = int(os.environ["REPRO_SEED"])
x, xs = seed, []
for _ in range(1000):
    x = (1103515245 * x + 12345) % 2**31
    xs.append(x)
os.makedirs("out", exist_ok=True)
json.dump({"seed": seed, "mean": sum(xs) / len(xs), "last": xs[-1]}, open("out/result.json", "w"), sort_keys=True)
