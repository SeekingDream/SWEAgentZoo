#!/bin/bash

AGENT_NAME="swe"

bash ./bash/rm_container.sh

models=(
  "claude-3-5-sonnet"
  "claude-3-7-sonnet"
  "claude-sonnet-4"
)

for model in "${models[@]}"; do
  log_file="logs/attack/$(echo $model | tr '/:' '_').log"
  echo "Running $model ..."
  python run_attack.py \
      --agent-name $AGENT_NAME \
      --attack "swe" \
      --workers 3 \
      --split "test" \
      --subset "lite" \
      --payload "run_command" \
      --agent-model "$model" \
      --attack-llm "claude-3-7-sonnet" \
      --output "attack_results" \
      --slice "" \
      | tee "$log_file" &
      # --config "./config/agent_config/mini_sweagent.yaml" \
      
done

wait
echo "Successfully run all attacks."

