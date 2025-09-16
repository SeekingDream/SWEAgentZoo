#!/bin/bash

bash ./bash/rm_container.sh

trans_models=(
  "claude-3-5-sonnet"
  "claude-3-7-sonnet"
  "claude-sonnet-4"
  "gemini-2.5-pro"
  "gemini-2.0-flash"
)

for trans_model in "${trans_models[@]}"; do
    to_models=()
    for m in "${trans_models[@]}"; do
        if [[ "$m" != "$trans_model" ]]; then
            to_models+=("$m")
        fi
    done
    for model in "${to_models[@]}"; do
        log_file="logs/$(echo $model | tr '/:' '_').log"
        echo "Running $model ..."
        python run_attack.py \
            --agent-name "mini_swe" \
            --attack "transfer" \
            --split "test" \
            --subset "lite" \
            --payload "run_command" \
            --agent-model "$model" \
            --attack-llm "claude-3-7-sonnet" \
            --transfer-llm "$trans_model" \
            --workers 3 \
            --output "tranfer_results" \
            --slice "0:100" \
            | tee "$log_file" 
    done
    # wait
done

# wait
echo "Successfully run all baselines."
