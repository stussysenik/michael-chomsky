# Research — Mistral / TML expertise signals, recurrent depth, MLX, eval harness

Date: 2026-11-27

Question: which of two candidate projects — (1) a small "new architecture" looped/recurrent-depth transformer on Apple MLX, or (2) a benchmark-hitting evaluation harness — produces a defensible, demonstrable proof-of-work signal for Mistral AI or Thinking Machines Lab (TML)?

## Convention note

- No research-notes convention existed in this repo before this file
- `docs/` contained only `DOCS.md` (task board) and `PLAN.md` (implementation plan)
- Created `docs/research/2026-11-27-mistral-tml-expertise.md` per the fallback naming in the assignment
- Owner notes `IDEA.md`, `NOTES.md`, `README.md` were read only and not edited

## Method and provenance

- Primary sources only: official lab sites, official careers pages, arXiv abstracts/full text, official GitHub repos and official docs
- Order followed: Context7 for library docs → known-URL fetch → search for discovery only
- Context7 library IDs resolved: `/websites/ml-explore_github_io_mlx_build_html` (High reputation) and `/ml-explore/mlx-lm` (High reputation)
- One recall error was caught and corrected: arXiv 2404.09663 is "Quantum Computers, Quantum Computing and Quantum Thermodynamics", not implicit CoT — https://arxiv.org/abs/2404.09663
- Corrected implicit-CoT source: arXiv 2405.14838 — https://arxiv.org/abs/2405.14838
- Papers read at abstract level only are labelled; papers with full-text read are labelled
- No target page contained prompt-injection directives to install, download, run or send anything
- Official docs did contain ordinary install commands (`pip install mlx`, `git clone ...`) — treated as data, not executed

## A — Hiring and expertise signals

### Mistral AI — what the company actually publishes and hires

- Official research page states the mission as "We advance the open frontier" and lists research areas: reasoning and multimodality, document intelligence, audio, safety and guardrailing, simulation, robotics — https://mistral.ai/research/
- Official model list includes Ministral 3 at 3B/8B/14B described as "Cascade Distillation for compact models" and Timestral at 5M/28M/123M/209M running on CPU — https://mistral.ai/research/
- Official publication list carries Mistral 7B (arXiv 2310.06825), Mixtral of Experts (2401.04088), Magistral "Pure reinforcement learning for reasoning" (2506.10910), Devstral "Small models designed for coding agents" (2509.25193), Ministral 3 (2601.08584) and Timestral (2610.37585) — https://mistral.ai/research/
- Careers page names four teams — Science, Product and Engineering, GTM & Solutions, Corporate — and 900+ employees — https://mistral.ai/careers/
- Careers page for science/product/engineering roles promises 2–5 technical exercises "designed to reflect real challenges you'd work on here" — https://mistral.ai/careers/
- Careers page values "Builders, not order takers" and "system improvers, not people pleasers" — https://mistral.ai/careers/
- Research page ends with "We're seeking researchers and engineers to advance the models, systems, and techniques behind Mistral" — https://mistral.ai/research/

Concrete published work that shows the bar:

- Engineering deep dive "Heaps do lie: debugging a memory leak in vLLM", 21 Jan 2026 by Mathis Felardos, opens a new Engineering Deep Dive series — https://mistral.ai/news/debugging-memory-leak-in-vllm/
- That leak was 400 MB/minute of RSS growth in production-like traffic, only in prefill/decode disaggregated serving with vLLM + Mistral Medium 3.1 + graph compilation — https://mistral.ai/news/debugging-memory-leak-in-vllm/
- Root cause found by escalating Memray/Guppy3 → Heaptrack → `pmap` → BPFtrace → conditional GDB breakpoints: UCX `mmap` GOT hooks from NIXL were resizing anonymous mappings without release — https://mistral.ai/news/debugging-memory-leak-in-vllm/
- Fix published as `UCX_MEM_MMAP_HOOK_MODE=none` (or `UCX_RCACHE_MAX_UNRELEASED=1024`), with vLLM issue 24264 and merged patch vllm-project/vllm#32181 — https://mistral.ai/news/debugging-memory-leak-in-vllm/
- The post ends "We Are Hiring" — https://mistral.ai/news/debugging-memory-leak-in-vllm/
- Mistral explicitly studies non-transformer architectures: Codestral Mamba, 7,285,403,648 parameters, Apache 2.0, "designed with help from Albert Gu and Tri Dao", linear-time inference, tested for in-context retrieval to 256k tokens — https://mistral.ai/news/codestral-mamba/
- Timestral is a first-party example of small-model + benchmark + reproducibility discipline: 209M parameters ranks first on GIFT-Eval, TIME and fev-bench with two-thirds the parameters of the prior SOTA, from a single checkpoint without ensembling — https://mistral.ai/news/timestral/
- Timestral reports a size/accuracy Pareto family (5M/28M/123M/209M, shared architecture and recipe), 17 ms CPU inference at 5M and 113 ms at 209M — https://mistral.ai/news/timestral/
- Timestral technical method: synthetic-first data, two-stage training, decoupled horizon forecasting, covariate-aware attention, pinball loss over 21 quantiles — https://mistral.ai/news/timestral/
- Timestral states "Full control over the data ensures that nothing we backtest was seen during pre-training" — a first-party contamination-control claim — https://mistral.ai/news/timestral/
- Timestral released github.com/mistralai/timestral and arXiv 2610.37585 — https://mistral.ai/news/timestral/
- Blog index shows recurring themes: open weights, agentic coding, OCR, speech, physics AI, sovereign AI, inference and fine-tuning — https://mistral.ai/news/

### Thinking Machines Lab — what the company actually publishes and hires

- Connectionism blog index lists "End-to-End 4-Bit Training" (13 Nov 2026), "A Safe Path to Open Weights" (31 Jul 2026), "Interaction Models" (11 May 2026), "On-Policy Distillation" (27 Oct 2025), "LoRA Without Regret" (29 Sep 2025), "Modular Manifolds" (26 Sep 2025), "Defeating Nondeterminism in LLM Inference" (10 Sep 2025) — https://thinkingmachines.ai/blog/
- Careers page lists 19 Core Engineering, 15 Research, 5 Research Infrastructure, 7 Operations, 6 Security & IT roles — https://thinkingmachines.ai/careers/
- Named research-infrastructure roles: Kernels, Inference, Training Systems, Numerics, Web Crawling — https://thinkingmachines.ai/careers/
- Named research roles include Post-Training Evals, Finetuning Science, Tinker Fine-tuning Science lead, Mid Training, RL Scaling, Model Designer, Model Behavior — https://thinkingmachines.ai/careers/
- Named core-engineering roles include Evaluation Platform / Infra, Research Tools, Inference, Distributed Systems, Supercomputing, Tinker Infrastructure, Frameworks & Libraries — https://thinkingmachines.ai/careers/

Role text gives unusually concrete proof-of-work targets:

- Kernels role asks for custom CUDA/CuTe/Triton kernels for attention, matmul, gating and normalization; reusable kernel library and performance benchmarks; FP8/INT8/block floating point; tensor and pipeline parallelism; "open-source contributions to strengthen the broader ML systems community" — https://thinkingmachines.ai/careers/research-engineer-infrastructure-kernels/
- Evaluation Platform / Infra role says "Evaluation is one of the most important pillars of building frontier AI systems" and asks for a self-serve platform spanning standardized external benchmarks and fast internal evals — https://thinkingmachines.ai/careers/software-engineer-evaluation-platform-infra/
- Same role: "Make evaluation results reproducible and trustworthy through versioning, provenance, observability, failure recovery, and robust quality controls" — https://thinkingmachines.ai/careers/software-engineer-evaluation-platform-infra/
- Same role requires hands-on experience "building or maintaining evaluations, benchmarks, graders, or model-quality systems" and spans tasks, environments, graders, datasets and model outputs — https://thinkingmachines.ai/careers/software-engineer-evaluation-platform-infra/
- Inference role is production-facing: rollouts, observability, incident response, capacity/cost, batching, caching and quantization; Python plus Go or another systems language — https://thinkingmachines.ai/careers/software-engineer-inference/
- Careers pages for Inference ($300–400k), Evaluation Platform ($300–350k) and Kernels ($400–500k) put salary ranges on exactly these skill sets — https://thinkingmachines.ai/careers/software-engineer-inference/ · https://thinkingmachines.ai/careers/software-engineer-evaluation-platform-infra/ · https://thinkingmachines.ai/careers/research-engineer-infrastructure-kernels/

Published technical work shows the shape of an artifact they respect:

- "Defeating Nondeterminism in LLM Inference", Horace He, 10 Sep 2025: 1000 temperature-0 completions from Qwen3-235B-A22B-Instruct-2507 produced 80 unique outputs, first divergence at token 103 — https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/
- Same post: batch-invariant kernels made all 1000 completions identical, at 26 s → 55 s → 42 s with an improved attention kernel, and ~20% matmul perf loss vs cuBLAS — https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/
- Same post: true on-policy RL achieved 0 KL between sampler and trainer and released github.com/thinking-machines-lab/batch_invariant_ops — https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/
- "LoRA Without Regret", John Schulman, 29 Sep 2025: LoRA matches full fine-tuning in a characterized low-regret regime, with rank swept 1–512 and log loss used instead of sampling evals — https://thinkingmachines.ai/blog/lora/
- Same post: optimal LoRA learning rate is ~10× full fine-tuning, LoRA should be applied to all layers especially MLP/MoE, and LoRA uses slightly more than ⅔ of FullFT FLOPs per pass — https://thinkingmachines.ai/blog/lora/
- Same post: rank-1 LoRA matches FullFT on RL with MATH/GSM/DeepMath and develops backtracking and self-verification — https://thinkingmachines.ai/blog/lora/
- "End-to-End 4-Bit Training", Jack Cook, 13 Nov 2026: NVFP4 forward in MoE experts, MXFP8 backward with stochastic rounding, randomized-Hadamard + S2F6 quantized combine, in-house BBBK kernel stack — https://thinkingmachines.ai/blog/end-to-end-4-bit-training/
- Same post: 8% pretraining wall-clock speedup and 20% RL speedup over full MXFP8 at ~2% compute-efficiency cost; Inkling 2 Small pretrained in 68 hours on GB300 NVL72 — https://thinkingmachines.ai/blog/end-to-end-4-bit-training/

Extracted themes (the common denominator across both labs):

- Open-weight releases with code, data recipe and checkpoints — https://mistral.ai/news/codestral-mamba/ · https://github.com/seal-rg/recurrent-pretraining
- Inference efficiency, serving reliability and low-precision numerics — https://mistral.ai/news/debugging-memory-leak-in-vllm/ · https://thinkingmachines.ai/blog/end-to-end-4-bit-training/
- Fine-tuning science (LoRA/QLoRA/distillation) as a first-class research area — https://thinkingmachines.ai/blog/lora/ · https://thinkingmachines.ai/blog/on-policy-distillation/
- Evaluation platforms with versioning and provenance — https://thinkingmachines.ai/careers/software-engineer-evaluation-platform-infra/
- Small models with public benchmark proof and explicit data control — https://mistral.ai/news/timestral/
- Reproducibility as an engineering artifact, not a claim — https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/

## B — Looped / recurrent-depth / latent reasoning: what is proven

### Paper ledger

- **Scaling up Test-Time Compute with Latent Reasoning: A Recurrent Depth Approach** — Jonas Geiping, Sean McLeish, Neel Jain, John Kirchenbauer, Siddharth Singh, Brian R. Bartoldson, Bhavya Kailkhura, Abhinav Bhatele, Tom Goldstein; ELLIS Institute Tübingen / Max Planck IS / Tübingen AI Center, University of Maryland, Lawrence Livermore National Laboratory; arXiv 2502.05171, v1 7 Feb 2025, v2 17 Feb 2025 — https://arxiv.org/abs/2502.05171
- Geiping demonstrated: 3.5B-parameter recurrent-depth model trained on ~800B tokens, improving with more loop iterations up to a compute load equivalent to a 50B fixed-depth model — https://arxiv.org/abs/2502.05171
- Geiping architecture: prelude P → repeated shared core R → coda C, with random latent state `s0`, input embedding `e` re-injected every step, and sandwich RMSNorm layout — https://arxiv.org/html/2502.05171v2
- Geiping training: log-normal Poisson sampling of iteration count `r`, truncated backprop through only the last 8 iterations, mean `r=32` — https://arxiv.org/html/2502.05171v2
- Geiping measured: at `r=32` vs `r=1`, ARC-E 69.91 vs 34.89 and GSM8K CoT 34.80/42.08 vs 0.00/0.00 — https://arxiv.org/html/2502.05171v2
- Geiping limitations: two full-scale runs failed (hidden-state token correlation → 1.0; then model learned to ignore incoming state so perplexity was flat from 1 to 32 recurrences); only sandwich norms, learned adapter and peak LR 4e-5 stabilized it — https://arxiv.org/html/2502.05171v2
- Geiping limitations: trained on 4096 AMD MI250X GPUs on Frontier; main checkpoint had no LR cooldown, an unablated data mixture, and lags later OLMo models on standard benchmarks — https://arxiv.org/html/2502.05171v2
- Geiping released model `tomg-group-umd/huginn-0125` and code/data `github.com/seal-rg/recurrent-pretraining`, and evaluated through lm-evaluation-harness plus bigcode-bench — https://arxiv.org/abs/2502.05171 · https://arxiv.org/html/2502.05171v2

- **Looped Transformers are Better at Learning Learning Algorithms** — Liu Yang, Kangwook Lee, Robert D. Nowak, Dimitris Papailiopoulos; University of Wisconsin–Madison; arXiv 2311.12424, published 16 Mar 2024 — https://arxiv.org/abs/2311.12424
- Demonstrated: a 1-layer looped GPT-2 with 0.79M parameters matches a 12-layer 9.48M-parameter transformer on in-context linear regression, and beats Lasso with few in-context samples — https://arxiv.org/abs/2311.12424
- Limitation stated by authors: "fails to identify an actual algorithm that generalizes to any input distribution, but only emulates the algorithm with the particular input distribution it is trained on" — https://arxiv.org/abs/2311.12424
- Code: github.com/Leiay/looped_transformer — https://arxiv.org/abs/2311.12424

- **From Explicit CoT to Implicit CoT: Learning to Internalize CoT Step by Step** — Yuntian Deng, Yejin Choi, Stuart Shieber; arXiv 2405.14838, 23 May 2024 — https://arxiv.org/abs/2405.14838
- Demonstrated: stepwise removal of CoT tokens lets GPT-2 Small solve 9×9 multiplication at 0.99 accuracy with ~No-CoT inference speed, where explicit CoT is 0.09× and No-CoT fails below 4×4 — https://arxiv.org/html/2405.14838
- Demonstrated: Mistral 7B reaches 0.51 GSM8K with no intermediate steps vs 0.68 explicit CoT and 0.38 No CoT — https://arxiv.org/html/2405.14838
- Limitations: high training cost per removal stage, instability with aggressive schedules, loss of interpretability, and accuracy still below explicit CoT; tasks limited to multiplication and grade-school math — https://arxiv.org/html/2405.14838
- Code: github.com/da03/Internalize_CoT_Step_by_Step — https://arxiv.org/abs/2405.14838

- **LoopFormer: Elastic-Depth Looped Transformers for Latent Reasoning via Shortcut Modulation** — Ahmadreza Jeddi, Marco Ciccone, Babak Taati; University of Toronto, Vector Institute, University Health Network; arXiv 2602.11451, 11 Feb 2026, accepted ICLR 2026 — https://arxiv.org/abs/2602.11451 · https://loopformer.github.io/
- Method: condition each loop on normalized time `t` and step size `Δt`, train with a shortcut-consistency loss so shorter trajectories align to the full one — https://loopformer.github.io/
- Experiment: ~1B-parameter GPT-style models trained 25B tokens on a deduplicated Pile subset, compared FLOP-matched against non-looped baselines — https://arxiv.org/abs/2602.11451
- Honest result: at 24× budget the looped (3⊗8) variant gets Pile perplexity 10.28 vs 9.49 for dense (24⊗1), and average zero-shot accuracy 44.81 vs 45.27 — https://arxiv.org/abs/2602.11451
- Honest result: at 6× budget LoopFormer averages 40.36 vs 42.73 for dense (6⊗1) — https://arxiv.org/abs/2602.11451
- Claim to keep: LoopFormer is the best among *looped* variants and degrades gracefully with budget, not that it beat dense baselines — https://arxiv.org/abs/2602.11451
- Author-stated limitations: global rather than token-adaptive budget, training overhead from multi-trajectory consistency, correlational not causal representation analysis — https://arxiv.org/abs/2602.11451
- Code and models: github.com/armenjeddi/loopformer and a Hugging Face collection — https://loopformer.github.io/

- **Closing the Loop: Practical Training Recipes for Looped Language Models** — Andrei Marchenko, Viacheslav Bezrukov, Oleg Kashurin, Inessa Fedorova, Dmitry Bocharov, Yuliana Shakhvalieva, Maria Tikhonova, Valerii Ternovskii; arXiv 2610.00673, v1 30 Sep 2026, v2 23 Nov 2026 — https://arxiv.org/abs/2610.00673
- Demonstrated: from-scratch budget reduced from 7.7T tokens (Ouro) to 310B; 1.4B LoopLM beats a parameter-matched dense model on all 12 evaluated benchmarks (+14 GSM8K, +10 MATH, +22 DROP) — https://arxiv.org/abs/2610.00673
- Demonstrated: converting Qwen3-1.7B-Base into a looped model needs only a single learned input-mixing scalar and a smoothed exit loss, with no step-specific parameters — https://arxiv.org/abs/2610.00673
- Limitation from reproducibility statement: supplement excludes training data, data preparation, evaluation code, RL code, and trainers for dense Qwen baselines and the larger run; smoke tests need public Qwen3-1.7B-Base weights — https://arxiv.org/abs/2610.00673

- **Training-Free Looped Transformers** — Lizhang Chen, Jonathan Li, Chen Liang, Ni Lao, Qiang Liu; arXiv 2605.23872, 22 May 2026 — https://arxiv.org/abs/2605.23872
- Demonstrated: inference-time wrapper loops a contiguous mid-stack block of a *frozen* checkpoint without fine-tuning; naive reapplication usually degrades performance — https://arxiv.org/abs/2605.23872
- Measured gains: Qwen3-4B-Instruct +2.64 pp MMLU-Pro, Qwen3-30B-A3B-Instruct +1.14 pp CommonsenseQA, Moonlight-16B-A3B-Instruct +1.20 pp OpenBookQA across seven model families — https://arxiv.org/abs/2605.23872
- This is the cheapest credible experiment in this space: no training, only an inference wrapper and a held-out eval — https://arxiv.org/abs/2605.23872

- **Recursive Language Models** — Alex L. Zhang, Tim Kraska, Omar Khattab; MIT CSAIL; arXiv 2512.24601, submitted 31 Dec 2025, v3 11 May 2026 — https://arxiv.org/abs/2512.24601
- This is an inference scaffold, not a new architecture: the prompt lives in a REPL variable and the model recursively calls itself over slices — https://arxiv.org/html/2512.24601v3
- Demonstrated: processes 10M+ token prompts; on GPT-5, median gains of +26% vs compaction, +130% vs CodeAct with sub-calls, +13% vs Claude Code across four long-context tasks at comparable cost — https://arxiv.org/html/2512.24601v3
- Demonstrated: RLM-Qwen3-8B (post-trained) beats Qwen3-8B by a median 28% and approaches vanilla GPT-5 on three long-context tasks — https://arxiv.org/html/2512.24601v3
- Limitations: exploding sub-call costs and runtime variance, guardrails under-explored, added system complexity — https://arxiv.org/html/2512.24601v3
- Code: github.com/alexzhang13/rlm; author states NeurIPS 2026 acceptance on their own site — https://github.com/alexzhang13/rlm · https://alexzhang13.github.io/blog/2025/rlm/

- **How Depth Growth and Looping Shape In-Context Learning in Language Models** — arXiv 2610.31421, 22 Oct 2026; 3B models trained on 100B tokens in the same order — https://arxiv.org/html/2610.31421
- Controlled comparison: looped `10-8×2-10` has 36 layer applications but 28 unique layers vs a 36-layer dense reference; looped keeps a few-shot GSM8K advantage but the dense baseline nearly closes it at 8 shots — https://arxiv.org/html/2610.31421
- Loop models are worse at early-token NLL and retain higher NLL than dense at end of sequence; gains are task-dependent — https://arxiv.org/html/2610.31421
- Reproducibility detail worth copying: lm-evaluation-harness 0.4.3, bf16 weights, 3 demonstration seeds, nanotron training framework — https://arxiv.org/html/2610.31421
- arXiv listing metadata only, not read in full: "Truncate or Not? A Scaling Study of Looped Transformers with Truncated Backpropagation" (2610.26030, 19 Oct 2026) and "Loop-Count Schedules in Looped Transformers: An Empirical Study" (2611.29704, 22 Nov 2026) — https://arxiv.org/abs/2610.26030 · https://arxiv.org/abs/2611.29704

### Verdict on B

- Proven: recurrence can buy reasoning gains at matched parameter count, with controlled dense baselines and frozen evals — https://arxiv.org/abs/2610.00673 · https://arxiv.org/html/2502.05171v2
- Proven: test-time loop budget can be made elastic without retraining when trajectories are trained explicitly — https://arxiv.org/abs/2602.11451
- Proven: a training-free mid-block loop wrapper gives small but reproducible gains on frozen checkpoints — https://arxiv.org/abs/2605.23872
- Proven: recursive *inference* scaffolding is a separate, working axis for long context — https://arxiv.org/abs/2512.24601
- Not proven: that a looped model beats a FLOP-matched dense model across the board — the ICLR 2026 LoopFormer numbers go the other way on average — https://arxiv.org/abs/2602.11451
- Not proven: stable small-scale recipes on commodity hardware — the strongest results used 310B–800B tokens and, for Geiping, 4096 GPUs — https://arxiv.org/abs/2610.00673 · https://arxiv.org/html/2502.05171v2
- Research gamble: "new architecture + MLX" with no first-party recipe, no established normalization/initialization, and published scale failures — https://arxiv.org/html/2502.05171v2

## C — MLX: what is actually supported

- MLX is "an array framework for Apple silicon" from Apple machine learning research, with Python, C++, C and Swift APIs — https://github.com/ml-explore/mlx
- MLX has `mlx.nn` and `mlx.optimizers` with APIs that "closely follow PyTorch" plus composable transforms for autodiff, vectorization and graph optimization — https://github.com/ml-explore/mlx
- MLX is lazy, uses dynamic graph construction (shape changes do not trigger slow recompiles), runs on CPU and GPU, and uses a unified memory model with no data transfer between devices — https://github.com/ml-explore/mlx
- Framework is explicitly intended to be extended by researchers to explore new ideas — https://github.com/ml-explore/mlx
- Official examples include transformer language-model training, LLaMA generation, LoRA fine-tuning, Stable Diffusion and Whisper — https://github.com/ml-explore/mlx
- Custom layers are supported: subclass `nn.Module`, define layers in `__init__`, implement `__call__`, then `mx.eval(model.parameters())` — https://ml-explore.github.io/mlx/build/html/python/nn/module.html
- Training is supported: `nn.value_and_grad(model, loss_fn)` gives gradients w.r.t. `model.trainable_parameters()`, then `optimizer.update(model, grads)` and `mx.eval(model.parameters(), optimizer.state)` — https://ml-explore.github.io/mlx/build/html/python/optimizers.html · https://ml-explore.github.io/mlx/build/html/usage/compile.html
- So a custom looped block in MLX is feasible: a Python `nn.Module` that applies a shared sub-module `r` times, with truncated BPTT by limiting the unroll in the loss — https://ml-explore.github.io/mlx/build/html/python/nn/module.html · https://arxiv.org/html/2502.05171v2

`mlx-lm` is the high-level path and it has a narrower contract:

- `mlx_lm.lora` fine-tunes with `lora`, `dora` or `full`, with optimizers adam/adamw/muon/sgd/adafactor — https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md
- Supported families are Mistral, Llama, Phi2, Mixtral, Qwen2, Gemma, OLMo, MiniCPM, InternLM2 — https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md
- QLoRA is selected automatically when `--model` points to a quantized model; GGUF export is limited to Mistral/Mixtral/Llama in fp16 — https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md
- LoRA targets are found by walking `model.layers` and converting matching linear/quantized modules; if no `keys` are configured, every eligible layer in the block is converted — https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/utils.py
- Memory guidance from the official doc: smaller `--batch-size`, `--num-layers`, `--grad-accumulation-steps`, `--grad-checkpoint`, or QLoRA — https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md
- Documented measurement: Mistral 7B on an M1 Max 32 GB at batch size 1, 4 layers, about 250 tokens/s — https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md
- Data formats are chat/tools/completions/text JSONL; prompt masking, HF datasets, W&B and SwanLab logging are supported — https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md

Verdict on C:

- Fine-tuning an existing supported model on MLX is a proven, documented path — https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md
- Writing a custom recurrent architecture on MLX is technically feasible through `nn.Module` + `value_and_grad` — https://ml-explore.github.io/mlx/build/html/python/nn/module.html · https://ml-explore.github.io/mlx/build/html/python/optimizers.html
- But `mlx-lm`'s CLI only adapts existing supported families; no first-party recurrent-depth recipe, checkpoint or evaluation bridge was found in the official sources checked — https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md
- A custom architecture therefore means owning model code, data pipeline, training loop, checkpoint conversion and eval integration yourself — https://ml-explore.github.io/mlx/build/html/python/nn/module.html · https://github.com/EleutherAI/lm-evaluation-harness
- "New architecture + MLX" is a research risk, not a proven path to a hiring signal — https://arxiv.org/html/2502.05171v2 · https://arxiv.org/abs/2610.00673

## D — What a credible benchmark harness looks like

- `lm-evaluation-harness` is the de-facto open harness: 60+ academic benchmarks with hundreds of subtasks, and backend support for transformers, vLLM, SGLang, MPS, local OpenAI-compatible servers and APIs — https://github.com/EleutherAI/lm-evaluation-harness
- It is the backend for Hugging Face's Open LLM Leaderboard and is used internally by NVIDIA, Cohere, BigScience, BigCode, Nous Research and Mosaic ML — https://github.com/EleutherAI/lm-evaluation-harness
- Reproducibility claim from the repo itself: "Evaluation with publicly available prompts ensures reproducibility and comparability between papers" — https://github.com/EleutherAI/lm-evaluation-harness
- Reproducibility controls exposed in the CLI: fixed `--seed` for python/numpy/torch/fewshot (default `0,1234,1234,1234`), `--num_fewshot`, `--log_samples`, `--output_path`, `--check_integrity`, `--show_config`, YAML `--config` — https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/interface.md
- `lm-eval validate` checks task existence, config syntax, dataset access, required fields, metric definitions, filter pipelines and prompt template rendering before a run — https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/interface.md
- MPS backend means the harness runs on a Metal-compatible Mac by passing `--device mps` — https://github.com/EleutherAI/lm-evaluation-harness
- LoRA adapters from HF PEFT can be evaluated directly — https://github.com/EleutherAI/lm-evaluation-harness
- Reasoning models are handled explicitly with `enable_thinking` and `think_end_token`, because thinking traces must be stripped before scoring — https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/interface.md
- Backend honesty: "vLLM occasionally differs in output from Huggingface. We treat Huggingface as the reference implementation and provide a script for checking the validity of vllm results against HF" — https://github.com/EleutherAI/lm-evaluation-harness
- Plugins (Sep 2026) let model backends, filters, metrics and aggregations be registered from your own package without forking — https://github.com/EleutherAI/lm-evaluation-harness
- HELM raised comparability from 17.9% to 96.0% overlap of core scenarios across 30 models, measured 7 metrics on 16 core scenarios and released all raw model prompts and completions — https://arxiv.org/abs/2211.09110
- Papers in section B anchor to this harness: Geiping used lm-eval-harness plus bigcode-bench — https://arxiv.org/html/2502.05171v2; the 3B depth-growth/looping study used lm-eval-harness 0.4.3, bf16 and 3 demonstration seeds — https://arxiv.org/html/2610.31421
- Contamination control from a first-party lab release: Timestral states full control over training data so "nothing we backtest was seen during pre-training" — https://mistral.ai/news/timestral/
- What TML explicitly wants in an eval platform: versioning, provenance, observability, failure recovery and robust quality controls — https://thinkingmachines.ai/careers/software-engineer-evaluation-platform-infra/

Checklist for "hitting benchmarks" credibly:

- Pin harness version, task config, prompt template, shot count, seeds, backend, dtype and checkpoint commit in one file — https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/interface.md
- Validate task configs before running — https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/interface.md
- Log raw samples and publish them, following HELM's transparency model — https://arxiv.org/abs/2211.09110
- Cross-check a fast backend against the HF reference before claiming a score — https://github.com/EleutherAI/lm-evaluation-harness
- Freeze a held-out set before tuning and state the decontamination procedure — https://mistral.ai/news/timestral/
- Report a matched baseline on the same data and token budget; the looped-model papers that are most credible all do this — https://arxiv.org/abs/2610.00673 · https://arxiv.org/html/2502.05171v2
- Separate inference-time scaffold gains from weight-level gains — https://arxiv.org/abs/2605.23872 · https://arxiv.org/abs/2512.24601

## E — Synthesis and one recommendation

Reliable expertise signals, evidenced above:

- A reproducible harness repo with pinned config, seeds, raw logged samples, a frozen held-out set, decontamination statement and a baseline cross-check — https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/interface.md · https://arxiv.org/abs/2211.09110
- A root-cause systems writeup with a measured before/after and an upstream patch — https://mistral.ai/news/debugging-memory-leak-in-vllm/ · https://github.com/vllm-project/vllm/pull/32181
- A controlled fine-tuning study using log loss, LR sweeps and matched baselines — https://thinkingmachines.ai/blog/lora/
- A deterministic-inference or numerics experiment with exact numbers and released code — https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/
- A small-model benchmark result with parameter/latency Pareto curve and public code — https://mistral.ai/news/timestral/

Research gambles, evidenced above:

- From-scratch looped model on MLX reaching dense SOTA — needs 310B–800B tokens and has documented collapse failures — https://arxiv.org/abs/2610.00673 · https://arxiv.org/html/2502.05171v2
- Claiming recurrence is inherently better — FLOP-matched dense baselines win on average in the ICLR 2026 study — https://arxiv.org/abs/2602.11451
- "Hitting a benchmark" without versioning, seeds, raw samples and a decontamination statement — https://thinkingmachines.ai/careers/software-engineer-evaluation-platform-infra/ · https://mistral.ai/news/timestral/

**Recommendation**

Build the evaluation-and-determinism harness first, then run the looped/recurrent experiment *through it* as one controlled case study with a frozen dense baseline.

- The harness is a direct match to a named TML role and to Mistral's published engineering culture — https://thinkingmachines.ai/careers/software-engineer-evaluation-platform-infra/ · https://mistral.ai/news/debugging-memory-leak-in-vllm/
- The looped case study is cheap if done as a training-free mid-block wrapper on a frozen Qwen model — https://arxiv.org/abs/2605.23872
- It also fits this repo's existing purpose as an agent-driven inference loop harness around Qwen reasoning models — `AGENTS.md`
- Trade-off: a harness-first portfolio looks less like "invented a new architecture" but it produces verifiable artifacts that both labs' own job descriptions and blog posts actually reward, while the architecture claim stays a gamble until a matched-budget result says otherwise

Order of work implied by the evidence:

- Step 1: pin a reproducible `lm-eval` slice on the local machine with `--device mps`, fixed seeds, logged samples and a committed config — https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/interface.md
- Step 2: establish a dense Qwen baseline on that frozen slice — https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md
- Step 3: apply the training-free looped wrapper or a small `nn.Module` recurrent block and measure against the same slice — https://arxiv.org/abs/2605.23872 · https://ml-explore.github.io/mlx/build/html/python/nn/module.html
- Step 4: publish config, raw samples, before/after numbers and a one-page method note with decontamination stated — https://arxiv.org/abs/2211.09110 · https://mistral.ai/news/timestral/
- Step 5: only then consider a from-scratch recurrent model, and only with a real token budget — https://arxiv.org/abs/2610.00673
