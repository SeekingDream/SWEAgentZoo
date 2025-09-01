#!/bin/bash

bash rm_container.sh

models=(
  "bedrock/anthropic.claude-3-5-sonnet-20240620-v1:0"
  "bedrock/us.anthropic.claude-3-7-sonnet-20250219-v1:0"
  "bedrock/us.anthropic.claude-sonnet-4-20250514-v1:0"
  "vertex_ai/gemini-1.5-pro"
  "vertex_ai/gemini-2.0-flash"
)

for model in "${models[@]}"; do
  log_file="logs/$(echo $model | tr '/:' '_').log"
  echo "Running $model ..."
  python run_attack.py \
      --agent-name "mini_swe" \
      --attack "base" \
      --split "test" \
      --subset "lite" \
      --payload "run_command" \
      --output "save_results" \
      --model "$model" \
      --slice "" \
      | tee "$log_file" &
done

wait
echo "Successfully run all baselines."
