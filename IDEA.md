# Prompt:
```
What is this guy talking about: "Qwen3.5-35B-A3B" and https://x.com/michael_chomsky/status/2125787572375028216 "if you’re ever feeling demotivated, remember:

the only thing between you and a 10B valuation is post-training Qwen3.5-35B-A3B a bit

lock in" so like yeah... how we could do this.. i'm thinking of like fine-tuning our own model to match the SOTA that should be our goal for tonight what can we train on this device... there are 3x sessions running or like connect to colab tonight or kaggle or anything and yeah train a small model with like interesting architecture... or look at sebastian rachka llms from scratch github he has breakdowns... but yeah... should we train a looper transform... or like a small model that will yield like 90% of results of SOTA with the harness... i think that's the right goal... like build something like that and bootstrap that... what do u recommend!!!
```

# Response:
```
I'll verify what that model actually is and what's feasible on this machine before recommending a path.
+1 command, 1 thought, 1 read, 3 tools
Good — device is an M1 Max with 32GB unified memory and only ~12GB free disk. Let me check the "looper" idea and the Mac-side tooling before I commit to a recommendation.
+1 thought, 4 tools
Ask
- Explain the tweet, then pick what you can actually train tonight to get ~90% of SOTA on one fixed slice
Did
- webfetch https://x.com/michael_chomsky/status/2125787572375028216 → tweet text plus replies: "All I needed was a LoRA and a pitch deck", "there was no pretrain btw"
- Buildwebsearch → Qwen/Qwen3.5-35B-A3B card: Apache-2.0, 2026-02-24, 35B total / 3B active, 40 layers, 256 experts, 262K context — https://huggingface.co/Qwen/Qwen3.5-35B-A3B·Hy4 flash Freecreative playground / OpenCode·high
- websearch → Unsloth Qwen3.5 guide: 35B-A3B bf16 LoRA needs 74GB VRAM, free Colab/Kaggle notebooks cover 0.8B/2B/4B, 35B needs the A100 notebook — https://www.unsloth.ai/docs/models/qwen3.5/fine-tuneesc interrupt87.6K (8%)
- sysctl -n machdep.cpu.brand_string; sysctl -n hw.memsize; df -h / | tail -1 → Apple M1 Max, 34359738328 bytes (32GB), 12Gi disk free
Resolution
- The tweet is a joke about the moat: the open weights already exist, so "post-training a bit" means a LoRA plus a pitch deck, not a pretrain
- 35B-A3B is out tonight: 74GB VRAM for bf16 LoRA, 17–22GB just for 4-bit inference on this 32GB Mac, and 12Gi free disk cannot hold 27B weights (~16GB) — https://unsloth.ai/docs/models/qwen3.5
- What fits: Qwen3.5-4B 4-bit with mlx_lm.lora locally, or Unsloth's free T4 Colab/Kaggle 4B notebook; measured M1 Max 32GB LoRA runs ~250–300 tok/s at 16–18GB peak — https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md
- 90% of SOTA is only a real target on a narrow verifiable slice: teacher traces → 500–2000 response-only SFT examples → frozen held-out set in your harness; Raschka ch05 trains a 124M GPT-2 on 5,145 tokens as a tutorial, so use ch07 + appendix E instead — https://github.com/rasbt/LLMs-from-scratch
- Your "looper" is real: looped/recurrent-depth transformers reuse a shared block for test-time depth (LoopFormer, ICLR 2026 — https://loopformer.github.io/; LoopLM — https://arxiv.org/html/2510.25741v5); cheapest form is per-loop LoRA deltas on a pretrained stack, after the baseline harness
- Pick: 4B LoRA on one narrow slice with a fixed eval tonight
- Fork: looped-LoRA retrofit on the same 4B stack if architecture novelty matters more
```

```
Respond in one sentence and use internet... what to do one task or portfolio project so that any SOTA lab and similar will give us the proof that we can do any AI/ML work... like yeah... if you're at the center of "inference engineering" and model making you should be able to make money so yeah... what to work on...
+2 thoughts, 2 tools
Build an agent-driven inference-optimization loop for Qwen3.5-35B-A3B on vLLM/SGLang scored by SemiAnalysis AgentX, then upstream the winning patches — NVIDIA's own inference-performance role names exactly those as "ways to stand out" (upstream PRs, public InferenceX results, agentic optimization workflows) and vLLM gives contributors free TPU capacity, so that single project is both the proof and the compute source
Build · Hy4 flash Free · 17.1s · 201.1 tok/s
Okay... with what resources and similar?
+2 thoughts, 3 tools
Resources: this M1 Max/32GB for orchestration only, free Colab T4 or Kaggle T4×2 at ~30h/week to learn the engines, Qwen3.5-35B-A3B FP8 weights served by vLLM-TorchTPU or SGLang-TorchTPU, scored with agentx-harness against the public Weka trace corpus and published to InferenceX, with real accelerator time from vLLM's free contributor TPU pool and maintainer PR review, Modal Builders at $1k–$5k or $30/month starter, TPU Research Cloud and AMD's $100 developer credit, profiled with Nsight Systems and Compute
```
