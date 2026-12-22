# LRU Trace Check

Compare hit/miss observations from a bounded LRU cache with an independent
reference model, including the zero-capacity case. It lets a bug report carry
a small deterministic trace rather than an application replay.

    python lru_trace_check.py trace.json --capacity 0
    python -B -m unittest -v

Example trace that should fail because an entry was retained at capacity zero:

    [{"op":"set","key":"preview-a"},{"op":"get","key":"preview-a","hit":true}]

Use ordered set/get/clear records with string keys. Gets and overwrites refresh
recency. Capacity zero means disabled; tools whose API rejects zero should
test that separately. Start from an empty cache, capture hits as Boolean
observations, and do not include time-based eviction or concurrent ordering.
The report prints failing step numbers, not keys or values.

Exit 0 means observations match, 1 indicates a mismatch, 2 invalid input or
no observed reads. No dependencies, cache runtime, or preview files are
required. Synthetic fixtures are based on
[vizepress #39](https://github.com/RemakeLive/vizepress/issues/39).
