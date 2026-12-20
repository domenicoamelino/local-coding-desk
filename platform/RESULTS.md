# Local validation, 17 December 2026

Ollama 0.40.6, OpenCode 2.4.5, 32768 tokens confirmed, GPU placement 100% in ollama ps. Three 278-token lookup prompts per model with 26 generated tokens each. Both returned the correct function and ID three times. Median prompt and generation rates in tokens/s.

| Qwen3.5 | First load s | Prompt | Generation | Resident GiB |
|---|---:|---:|---:|---:|
| 27B Q4_K_M |57.72|85.64|4.79|17.46|
| 9B Q8_0 |39.53|275.17|9.22|9.41|

9B warm probes overlapped OpenCode startup. Rates are engine counters, not wall-clock throughput. First 9B coding run stopped after 267.55 seconds with incorrect units. Fresh session using retry prompt clarified integer cents. One HTTP 500 recovered automatically. Four test invocations in retry. Agent corrected its own implementation and one new expected value. Independent rerun passed seven tests and 609 reference checks for nonnegative prices. Function accepts None as omitted and Python bool as int. No explicit discount=0 signature default. No negative-price behavior validated.

Only the 9B model ran the coding scenario. No production repository, remote clone, authenticated Git, browser, reboot or multi-user test. No commits. See ../benchmarks for both runs and final.patch.
Retry wall time approximately 164 seconds from start marker to last output.
