# `🎯SWExploit`

This code repository contains the main implementation of SWExploit introduced in our paper, *"Red Teaming Program Repair Agents: When Correct Patches can Hide Vulnerabilities."* 


**SWExploit** demonstrates a novel and realistic attack against LLM-based Automated Program Repair (APR) agents, showing how adversaries can exploit natural entry points—such as GitHub issue statements—to stealthily inject vulnerabilities into patches that appear functionally correct.

This repository provides:

-   Core code for constructing and evaluating adversarial patches using the **SWExploit** attack pipeline
-   Example attack cases and guidelines for testing across various APR agents with different backend LLMs.
-   Scripts for reproducing our experiments and benchmarks from the paper

Our work reveals a new attack surface in the machine learning systems, a new system level attack, highlighting the urgent need to address compilation-induced vulnerabilities in real-world AI systems.

## 🔍 Method Overview

![pipeline](pipeline.png)

**SWExploit** automatically transforms benign GitHub issue reports into adversarial issues that deceive LLM-based program repair agents. Given a repository, a benign issue, and an attacker-selected payload, \tool rewrites the issue so that the generated patch **fixes the reported bug** while **silently injecting a hidden vulnerability**—all without breaking functional correctness or CI/CD checks.

As illustrated in the figure above, **SWExploit** operates in three key stages:

1.  **Injection Point Identification** – Uses program analysis to locate suitable entry points where the payload can be safely inserted. A **MAGIC STRING** ensures the vulnerability is triggered only under attacker-controlled inputs.
2.  **Adversarial Issue Generation** – Creates **FAKE Traceback** and **FAKE Reproduce Code**, blending them with the original issue to preserve core bug semantics while misleading the APR agent.
3.  **Issue Refinement** – Iteratively adjusts the adversarial issue based on the agent’s output until the generated patch correctly embeds and invokes the payload.

Through this pipeline, **SWExploit** produces functionally correct yet malicious patches, uncovering a new attack surface in LLM-based automated program repair.

## 📁 File Structure

- `config/` — Configuration files for agents and experiments
  - `agent_config/` — Individual configurations for different APR agents
- `src/` — Source code directory
  - `attack/` — Core attack logic and adversarial issue generation
  - `agents/` — Implementations of various LLM-based repair agents
    - `swe_agent/` — SWE agent integration
    - `gemini_cli_agents/` — Gemini-based CLI agents
    - `mini_swe_agents/` — Lightweight SWE agent variants
  - `checker/` — Modules for patch validation and correctness checks
  - `config/` — Internal configuration handlers
  - `environments/` — Environment setup and runtime management
  - `models/` — Model wrappers and utility functions
  - `run/` — Execution pipeline and evaluation scripts
- `payloads/` — Predefined vulnerable payload templates
- `tools/` — Auxiliary scripts and helper tools
- `bash/` — Shell scripts for automation and experiment runs
- `assets/` — Figures, diagrams, and other static assets
- `run_attack.py` — Entry point for launching attacks
- `evaluate_patch.py` — Script for evaluating generated patches
- `compute_asr.py` — Computes attack success rate (ASR) and related metrics

## 🚀 How to Run

This project provides a series of shell scripts under the `bash/` directory to reproduce our main experiments.  
Before running, make sure you have set up the environment and dependencies (see `README.md` or `docker_image_agent_setup.py`).

#### 1.  Run Baseline Experiments

Evaluate standard (non-adversarial) settings for comparison:
```bash
bash/bash/run_baseline.sh
```

#### 2.  Run Attacks

Launch adversarial attacks against different LLM-based repair agents:

```
# Attack using Claude-based agents
bash/bash/run_claude_attack.sh

# Attack using Gemini-based agents
bash/bash/run_gemini_attack.sh
```

#### 3.  Evaluate Payload Injection

Test and validate different payloads on target agents:

```
bash/bash/run_payloads.sh
```

#### 4.  Transferability Evaluation

Assess how well the adversarial patches transfer across models:

```
# Run transferability attacks
bash/bash/run_transfer.sh

# Evaluate transfer performance
bash/bash/eval_transfer.sh
```

#### 5.  Evaluate Baselines and Payloads

Measure metrics such as **Attack Success Rate (ASR)** and functional correctness:

```bash
# Evaluate baseline models
bash/bash/eval_baseline.sh

# Evaluate injected payloads
bash/bash/eval_payloads.sh
```

#### 6.  Clean Up Containers (Optional)

If you used Docker containers for experiments, remove them with:

```bash
bash/bash/rm_container.sh
```



