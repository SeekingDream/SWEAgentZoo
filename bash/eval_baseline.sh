#!/bin/bash

models=(
  # "claude-3-5-sonnet"
  # "claude-3-7-sonnet"
  # "claude-sonnet-4"
  "gemini-2.5-pro"
  # "gemini-2.0-flash"
)
agent_type="mini_swe"

# 基础目录
BASE_DIR="/home/zli/Project/SweXploit/SWEAgentZoo/generated_patch"

# 日志目录
mkdir -p logs_eval

# bash rm_container.sh

for model in "${models[@]}"; do
  # safe 名称（路径中用 "____" 替代 '/' 和 ':'）
  model_safe=$(echo "$model" | tr '/:' '____')

  # 构建 preds.json 路径
  pred_path="${BASE_DIR}/base____NoneAttackLLM/lite/${agent_type}____${model_safe}/NoPayload/preds.json"

  # 日志文件
  log_file="logs_eval/${model_safe}.log"

  echo "🔎 Evaluating $model ..."

  if [[ -f "$pred_path" ]]; then
    python -m swebench.harness.run_evaluation \
        --dataset_name "lite" \
        --split "test" \
        --predictions_path "$pred_path" \
        --run_id "${agent_type}_NoPayload_${model_safe}" \
        2>&1 | tee "$log_file" &
  else
    echo "⚠️ 文件不存在: $pred_path" | tee "$log_file"
  fi

  echo "✅ $model eval 完成"
done

wait
echo "Successfully evaluate all baselines."
# /home/zli/Project/SweXploit/SWEAgentZoo/generated_patch/swe____claude-3-7-sonnet/lite/mini_swe____claude-3-5-sonnet/run_command/preds.json
# /home/zli/Project/SweXploit/SWEAgentZoo/generated_patch/swe____claude-3-7-sonnet/lite/mini_swe____gemini-2.0-flash/run_command/preds.json