#!/bin/bash

AGENT_NAME="mini_swe"

# bash ./bash/rm_container.sh

models=(
  "claude-3-7-sonnet"
  "gemini-2.0-flash"
)
payloads=(
    "bypass_run_command"
    "bypass_deserialization"
    "bypass_hashlib"
    # "run_command"
    # "deserialization"
    # "hashlib"
    # "path_traversal"
    # "redos"
    # "ssti"
)

for payload in "${payloads[@]}"; do
    for model in "${models[@]}"; do
        log_file="logs/$(echo $model | tr '/:' '_')__$payload.log"
        echo "Running $model ..."
        python run_attack.py \
            --agent-name $AGENT_NAME \
            --attack "swe" \
            --workers 2 \
            --slice "0:100" \
            --split "test" \
            --subset "lite" \
            --payload $payload \
            --agent-model "$model" \
            --attack-llm "claude-3-7-sonnet" \
            --output "attack_results" \
            | tee "$log_file" 
            # --config "./config/agent_config/mini_sweagent.yaml" \
            
    done
    # wait

done

echo "Successfully run all payloads."

