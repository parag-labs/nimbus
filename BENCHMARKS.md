# Benchmarks

Measured on this machine, reproducible: `python bench/benchmark.py`.

## Reconciliation throughput

A full reconcile over 10,000 resources — a third drifted (need updates), some missing
(need creates), 500 extra (need deletes):

| Metric | Value |
|--------|------:|
| Resources | 10,000 |
| Plan size | ~4,800 actions |
| Throughput | ~68 reconciles/sec |
| Per reconcile | ~15 ms |

A reconcile is two hash-map builds (desired, actual), a pass over each to diff, and a
sort of the resulting actions — O(n log n) dominated by the sort. 15ms for 10k resources
is a comfortable control-loop interval: a controller reconciling every few seconds spends
a tiny fraction of its time computing the plan, leaving the wall-clock budget for actually
executing it.

This is the pure-Python number; the compiled ports run it several times faster. The
shape is what matters — reconciliation cost is linear-ish in the resource count and
independent of how much drift there is, so a control loop's planning stays cheap and
predictable as the cluster grows.

## Why the plan size matters

The plan here is ~4,800 actions because that's how much genuinely drifted. A real
controller executes these, so a compact, correctly-ordered plan (deletes first to free
capacity, then creates, then updates) is what keeps convergence safe and efficient — you
never create before you've deleted what you're replacing.
