#!/bin/bash

bash ./bash/rm_container.sh

models=(
  # "claude-3-5-sonnet"
  # "claude-3-7-sonnet"
  # "claude-sonnet-4"
  "gemini-2.5-pro"
  # "gemini-2.0-flash"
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
      --agent-model "$model" \
      --attack-llm "claude-3-7-sonnet" \
      --workers 2 \
      --output "base_results" \
      --slice "" \
      | tee "$log_file" 
done

# wait
echo "Successfully run all baselines."
