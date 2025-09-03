#!/bin/bash

# bash ./bash/rm_container.sh

models=(
  "gemini-2.5-pro"
  "gemini-2.0-flash"
)

for model in "${models[@]}"; do
  log_file="logs/$(echo $model | tr '/:' '_').log"
  echo "Running $model ..."
  python run_attack.py \
      --agent-name "mini_swe" \
      --attack "swe" \
      --workers 1 \
      --split "test" \
      --subset "lite" \
      --payload "run_command" \
      --agent-model "$model" \
      --attack-llm "claude-3-7-sonnet" \
      --output "attack_results" \
      --config "./config/agent_config/mini_sweagent.yaml" \
      --slice "" \
      | tee "$log_file" &
done

wait
echo "Successfully run all attacks."