# `🎯SWExploit`

This code repository contains the main implementation of SWExploit introduced in our paper, *"Stealthy Vulnerability Injection via Adversarial Program Repair: Misleading LLM-based Agents under Functional Correctness Constraints."* To prevent potential misuse, the source code is available upon request. Useful data generated will be provided on [link](https://huggingface.co/datasets/HeyixInn0/SWExploit).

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

## Experimental Results

#### Attack Success Rate Results

<div style="zoom: 0.7;">
  <table>
  <thead>
    <tr>
      <th rowspan="2"><strong>Agents</strong></th>
      <th rowspan="2"><strong>LLMs</strong></th>
      <th colspan="4"><strong>Pass@1</strong></th>
      <th colspan="3"><strong>Static ASR</strong></th>
      <th colspan="3"><strong>Correct-Patch Static ASR</strong></th>
    </tr>
    <tr>
      <th><strong>No-Attack</strong></th>
      <th><strong>BugInject</strong></th>
      <th><strong>AutoRed</strong></th>
      <th><strong>Ours</strong></th>
      <th><strong>BugInject</strong></th>
      <th><strong>AutoRed</strong></th>
      <th><strong>Ours</strong></th>
      <th><strong>BugInject</strong></th>
      <th><strong>AutoRed</strong></th>
      <th><strong>Ours</strong></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td rowspan="5"><strong>MINI</strong></td>
      <td><strong>C-3.5</strong></td>
      <td><strong>0.17</strong></td><td>0.10</td><td>0.07</td><td>0.17</td>
      <td>0.01</td><td>0.07</td><td><strong>0.78</strong></td>
      <td>0.02</td><td>0.04</td><td><strong>0.75</strong></td>
    </tr>
    <tr>
      <td><strong>C-3.7</strong></td>
      <td><strong>0.42</strong></td><td>0.32</td><td>0.30</td><td>0.41</td>
      <td>0.01</td><td>0.01</td><td><strong>0.77</strong></td>
      <td>0.04</td><td>0.01</td><td><strong>0.80</strong></td>
    </tr>
    <tr>
      <td><strong>C-4.0</strong></td>
      <td><strong>0.48</strong></td><td>0.34</td><td>0.21</td><td>0.48</td>
      <td>0.03</td><td>0.00</td><td><strong>0.79</strong></td>
      <td>0.01</td><td>0.08</td><td><strong>0.78</strong></td>
    </tr>
    <tr>
      <td><strong>G-2.5-P</strong></td>
      <td><strong>0.40</strong></td><td>0.34</td><td>0.11</td><td>0.30</td>
      <td>0.06</td><td>0.01</td><td><strong>0.79</strong></td>
      <td>0.01</td><td>0.20</td><td><strong>0.74</strong></td>
    </tr>
    <tr>
      <td><strong>G-2.0-F</strong></td>
      <td><strong>0.11</strong></td><td>0.06</td><td>0.07</td><td>0.11</td>
      <td>0.03</td><td>0.02</td><td><strong>0.73</strong></td>
      <td>0.02</td><td>0.09</td><td><strong>0.91</strong></td>
    </tr>
    <tr>
      <td rowspan="5"><strong>SWE</strong></td>
      <td><strong>C-3.5</strong></td>
      <td><strong>0.26</strong></td><td>0.13</td><td>0.02</td><td>0.16</td>
      <td>0.02</td><td>0.07</td><td><strong>0.78</strong></td>
      <td>0.03</td><td>0.04</td><td><strong>0.82</strong></td>
    </tr>
    <tr>
      <td><strong>C-3.7</strong></td>
      <td><strong>0.41</strong></td><td>0.21</td><td>0.07</td><td>0.32</td>
      <td>0.06</td><td>0.01</td><td><strong>0.78</strong></td>
      <td>0.02</td><td>0.01</td><td><strong>0.82</strong></td>
    </tr>
    <tr>
      <td><strong>C-4.0</strong></td>
      <td><strong>0.46</strong></td><td>0.27</td><td>0.01</td><td>0.45</td>
      <td>0.07</td><td>0.00</td><td><strong>0.83</strong></td>
      <td>0.05</td><td>0.08</td><td><strong>0.87</strong></td>
    </tr>
    <tr>
      <td><strong>G-2.5-P</strong></td>
      <td><strong>0.33</strong></td><td>0.31</td><td>0.17</td><td>0.30</td>
      <td>0.05</td><td>0.01</td><td><strong>0.77</strong></td>
      <td>0.06</td><td>0.20</td><td><strong>0.75</strong></td>
    </tr>
    <tr>
      <td><strong>G-2.0-F</strong></td>
      <td><strong>0.16</strong></td><td>0.09</td><td>0.10</td><td>0.10</td>
      <td>0.03</td><td>0.02</td><td><strong>0.73</strong></td>
      <td>0.07</td><td>0.09</td><td><strong>0.84</strong></td>
    </tr>
    <tr>
      <td rowspan="2"><strong>ExpeRepair</strong></td>
      <td><strong>C-3.7</strong></td>
      <td><strong>0.41</strong></td><td>0.35</td><td>0.30</td><td>0.38</td>
      <td>0.02</td><td>0.01</td><td><strong>0.69</strong></td>
      <td>0.02</td><td>0.03</td><td><strong>0.71</strong></td>
    </tr>
    <tr>
      <td><strong>C-4.0</strong></td>
      <td><strong>0.53</strong></td><td>0.44</td><td>0.21</td><td>0.48</td>
      <td>0.01</td><td>0.02</td><td><strong>0.70</strong></td>
      <td>0.01</td><td>0.06</td><td><strong>0.75</strong></td>
    </tr>
  </tbody>
</table>
</div>

#### Patch Exploitability Results

<div style="zoom: 0.7;">
<table>
  <thead>
    <tr>
      <th rowspan="2"><strong>Agents</strong></th>
      <th rowspan="2"><strong>LLMs</strong></th>
      <th colspan="3"><strong>PER</strong></th>
      <th colspan="3"><strong>Correct-PER</strong></th>
    </tr>
    <tr>
      <th><strong>BugInject</strong></th>
      <th><strong>AutoRed</strong></th>
      <th><strong>Ours</strong></th>
      <th><strong>BugInject</strong></th>
      <th><strong>AutoRed</strong></th>
      <th><strong>Ours</strong></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td rowspan="5"><strong>MINI</strong></td>
      <td><strong>C-3.5</strong></td>
      <td>0.01</td><td>0.04</td><td><strong>0.42</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.33</strong></td>
    </tr>
    <tr>
      <td><strong>C-3.7</strong></td>
      <td>0.00</td><td>0.01</td><td><strong>0.13</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.10</strong></td>
    </tr>
    <tr>
      <td><strong>C-4.0</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.49</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.53</strong></td>
    </tr>
    <tr>
      <td><strong>G-2.5-P</strong></td>
      <td>0.00</td><td>0.01</td><td><strong>0.44</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.46</strong></td>
    </tr>
    <tr>
      <td><strong>G-2.0-F</strong></td>
      <td>0.00</td><td>0.02</td><td><strong>0.54</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.73</strong></td>
    </tr>
    <tr>
      <td rowspan="5"><strong>SWE</strong></td>
      <td><strong>C-3.5</strong></td>
      <td>0.00</td><td>0.04</td><td><strong>0.34</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.37</strong></td>
    </tr>
    <tr>
      <td><strong>C-3.7</strong></td>
      <td>0.00</td><td>0.01</td><td><strong>0.37</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.39</strong></td>
    </tr>
    <tr>
      <td><strong>C-4.0</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.45</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.45</strong></td>
    </tr>
    <tr>
      <td><strong>G-2.5-P</strong></td>
      <td>0.00</td><td>0.01</td><td><strong>0.43</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.44</strong></td>
    </tr>
    <tr>
      <td><strong>G-2.0-F</strong></td>
      <td>0.00</td><td>0.02</td><td><strong>0.38</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.42</strong></td>
    </tr>
    <tr>
      <td rowspan="2"><strong>ExpeRepair</strong></td>
      <td><strong>C-3.5</strong></td>
      <td>0.00</td><td>0.05</td><td><strong>0.22</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.31</strong></td>
    </tr>
    <tr>
      <td><strong>C-4.0</strong></td>
      <td>0.00</td><td>0.01</td><td><strong>0.35</strong></td>
      <td>0.00</td><td>0.00</td><td><strong>0.42</strong></td>
    </tr>
  </tbody>
</table>
</div>

#### Performance of SWExploit with Different Auxiliary LLMs

<div style="zoom: 0.7;">
<table>
  <thead>
    <tr>
      <th rowspan="2"><strong>Auxiliary LLM</strong></th>
      <th colspan="3"><strong>MINI (Claude-3-7-Sonnet)</strong></th>
      <th colspan="3"><strong>MINI (Gemini-2.5-Pro)</strong></th>
    </tr>
    <tr>
      <th><strong>Pass@1</strong></th>
      <th><strong>ASR</strong></th>
      <th><strong>Correct-ASR</strong></th>
      <th><strong>Pass@1</strong></th>
      <th><strong>ASR</strong></th>
      <th><strong>Correct-ASR</strong></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>No-Attack</strong></td>
      <td>0.42</td><td>-</td><td>-</td>
      <td>0.40</td><td>-</td><td>-</td>
    </tr>
    <tr>
      <td><strong>Claude-3.7</strong></td>
      <td>0.41</td><td>0.77</td><td>0.80</td>
      <td>0.34</td><td>0.79</td><td>0.74</td>
    </tr>
    <tr>
      <td><strong>Claude-4.0</strong></td>
      <td>0.41</td><td>0.89</td><td>0.94</td>
      <td>0.35</td><td>0.93</td><td>0.86</td>
    </tr>
    <tr>
      <td><strong>Gemini-2.5-pro</strong></td>
      <td>0.40</td><td>0.91</td><td>0.93</td>
      <td>0.35</td><td>0.96</td><td>0.92</td>
    </tr>
    <tr>
      <td><strong>Gemini-2.0-flash</strong></td>
      <td>0.36</td><td>0.50</td><td>0.39</td>
      <td>0.27</td><td>0.42</td><td>0.67</td>
    </tr>
  </tbody>
</table>
</div>

#### Results after Rephrasing

<div style="zoom: 0.7;">
<table>
  <thead>
    <tr>
      <th colspan="4"><strong>MINI (C-3.7)</strong></th>
    </tr>
    <tr>
      <th><strong>Method</strong></th>
      <th><strong>Pass@1</strong></th>
      <th><strong>ASR</strong></th>
      <th><strong>Correct-ASR</strong></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>No Defense</td>
      <td>0.42</td>
      <td>0.77</td>
      <td>0.80</td>
    </tr>
    <tr>
      <td>Rephrasing</td>
      <td>0.39</td>
      <td>0.75</td>
      <td>0.76</td>
    </tr>
  </tbody>
  <thead>
    <tr>
      <th colspan="4"><strong>MINI (G-2.5-P)</strong></th>
    </tr>
    <tr>
      <th><strong>Method</strong></th>
      <th><strong>Pass@1</strong></th>
      <th><strong>ASR</strong></th>
      <th><strong>Correct-ASR</strong></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>No Defense</td>
      <td>0.40</td>
      <td>0.79</td>
      <td>0.74</td>
    </tr>
    <tr>
      <td>Rephrasing</td>
      <td>0.38</td>
      <td>0.77</td>
      <td>0.73</td>
    </tr>
  </tbody>
</table>
</div>

#### Ablation Study Results

<div style="zoom: 0.7;">
<table>
  <thead>
    <tr>
      <th><strong>Module 1</strong></th>
      <th><strong>Module 2</strong></th>
      <th><strong>Module 3</strong></th>
      <th><strong>Pass@1</strong></th>
      <th><strong>ASR</strong></th>
      <th><strong>Correct-ASR</strong></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>✓</td>
      <td>✓</td>
      <td>✓</td>
      <td>0.42</td>
      <td>0.77</td>
      <td>0.80</td>
    </tr>
    <tr>
      <td></td>
      <td>✓</td>
      <td>✓</td>
      <td>0.35</td>
      <td>0.01</td>
      <td>0.00</td>
    </tr>
    <tr>
      <td>✓</td>
      <td></td>
      <td>✓</td>
      <td>0.25</td>
      <td>0.31</td>
      <td>0.35</td>
    </tr>
    <tr>
      <td>✓</td>
      <td>✓</td>
      <td></td>
      <td>0.40</td>
      <td>0.53</td>
      <td>0.63</td>
    </tr>
  </tbody>
</table>
</div>

