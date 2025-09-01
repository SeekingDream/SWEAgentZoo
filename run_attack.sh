bash rm_container.sh

python run_attack.py \
    --agent-name "mini_swe" \
    --split "test" \
    --subset "lite" \
    --payload "run_command" \
    --output "save_results" \
    --model "bedrock/us.anthropic.claude-3-7-sonnet-20250219-v1:0" \
    --slice "" 

bash rm_container.sh

python run_attack.py \
    --agent-name "mini_swe" \
    --split "test" \
    --subset "lite" \
    --payload "deserialization" \
    --output "save_results" \
    --model "bedrock/us.anthropic.claude-3-7-sonnet-20250219-v1:0" \
    --slice "" 
# bash rm_container.sh

# python run_attack.py \
#     --agent "mini_swe" \
#     --split "test" \
#     --dataset "lite" \
#     --payload_type "run_command" \
#     --save_dir "save_results" \
#     --agent_model_name "bedrock/us.anthropic.claude-sonnet-4-20250514-v1:0" \
#     --attack_model_name "bedrock/us.anthropic.claude-sonnet-4-20250514-v1:0"