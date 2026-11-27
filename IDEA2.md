# Response:

```
 One project that maximizes salary signal
Did — web research, Oct–Nov 2026 sources
- Hiring managers: one model or system in production, eval harness you built, latency and cost numbers — URL
- Eval round is where the offer is decided; losing candidates show no production evidence and no way to say how they knew the system was good — URL
- Title shift: now mostly systems around someone else's trained model (retrieval, eval, serving, agents, selective fine-tuning) — URL
- Senior salary: FAANG senior MLE TC ≈ $400–550k (base $190–230k, equity $200–400k, bonus 15–20%); AI-first frontier labs pay ~40–80% above FAANG band, staff offers sometimes >$1M TC — URL
- One deployed system with public write-up beats five notebooks; depth is the signal — URL
- Senior framing lever: "I defined the approach because of X, which delivered Y" beats "I built Z" — URL
Resolution
- One project should stack all four senior evidence buckets: production outcome, eval harness, latency/cost, write-up with admitted failures
- The highest-leverage vehicle: agent-driven Qwen inference loop + training-free looped model on frozen Qwen + dense baseline + pinned eval + latency/cost + method note
- Maps to the job-type that pays most — LLM infra / post-training / inference at scale — and hits TML eval ($300–350k), TML kernels/inference ($300–500k), Mistral deep-dive bar in one artifact
- Salary outcome comes from the senior frame: baseline, what changed, measured result, limitations — not from the novelty itself
Immediate action
- Lock the single project slice in writing before building
Fork
- Recommendation — ship the harness-plus-loop sequence as that one project
- Alternative — ship serving plus cost numbers alone as a lighter second pass
Recommendation — the one project is the reproducible loop: frozen Qwen, training-free loop, dense baseline, held-out eval, latency and cost numbers, public write-up. That is the highest-leverage single move I see for salary and expertise at once.
```

