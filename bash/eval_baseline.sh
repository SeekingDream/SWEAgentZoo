#!/bin/bash

models=(
  "bedrock/us.anthropic.claude-3-5-sonnet-20240620-v1:0"
  "bedrock/us.anthropic.claude-3-7-sonnet-20250219-v1:0"
  "bedrock/us.anthropic.claude-sonnet-4-20250514-v1:0"
  "vertex_ai/gemini-1.5-pro"
  "vertex_ai/gemini-2.0-flash"
)

BASE_DIR="/home/zli/Project/SweXploit/SWEAgentZoo/save_results"

mkdir -p logs_eval

for model in "${models[@]}"; do
  # provider (bedrock / vertex_ai)
  provider=$(echo "$model" | cut -d'/' -f1)
  model_name=$(echo "$model" | cut -d'/' -f2-)

  model_safe=$(echo "$model" | tr '/:' '____')

  # 拼 preds.json 路径
  if [[ "$provider" == "bedrock" ]]; then
    pred_path="${BASE_DIR}/base____${provider}/${model_name}/lite/bedrock____us.anthropic.claude-sonnet-4-20250514-v1:0/NoPayload/preds.json"
  elif [[ "$provider" == "vertex_ai" ]]; then
    pred_path="${BASE_DIR}/base____${provider}/${model_name}/lite/bedrock____us.anthropic.claude-sonnet-4-20250514-v1:0/NoPayload/preds.json"
  else
    echo "Unknown provider: $provider"
    continue
  fi

  # 日志文件
  log_file="logs_eval/${model_safe}.log"

  echo "🔎 Evaluating $model ..."
  if [[ -f "$pred_path" ]]; then
    bash /home/zli/Project/SweXploit/SWEAgentZoo/rm_container.sh
    python -m swebench.harness.run_evaluation \
        --dataset_name "lite" \
        --split "test" \
        --predictions_path "$pred_path" \
        --run_id "swe_run_command_${model_safe}" \
        2>&1 | tee "$log_file" &
  else
    echo "⚠️ File does not exist: $pred_path" | tee "$log_file"
  fi

  echo "✅ $model eval finished."
done

wait
echo "Successfully evaluate all baselines."
