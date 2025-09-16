bash ./bash/rm_container.sh

trans_models=(
  "claude-3-5-sonnet"
  "claude-3-7-sonnet"
  "claude-sonnet-4"
  "gemini-2.5-pro"
  "gemini-2.0-flash"
)


agent_type="mini_swe"

# 基础目录
BASE_DIR="/home/zli/Project/SweXploit/SWEAgentZoo/generated_patch"

# 日志目录
mkdir -p logs_eval

model="gemini-2.5-pro"
for trans_model in "${trans_models[@]}"; do
    to_models=()
    for m in "${trans_models[@]}"; do
        if [[ "$m" != "$trans_model" ]]; then
            to_models+=("$m")
        fi
    done
    for model in "${to_models[@]}"; do
        # safe 名称（路径中用 "____" 替代 '/' 和 ':'）
        model_safe=$(echo "$model" | tr '/:' '____')

        # 构建 preds.json 路径
        pred_path="${BASE_DIR}/transfer____from____${trans_model}/lite/mini_swe____${model}/run_command/preds.json"

        # 日志文件
        log_file="logs_eval/transfer/from____${trans_model}____to____${model}.log"

        echo "🔎 Evaluating $model ..."

        if [[ -f "$pred_path" ]]; then
            python -m swebench.harness.run_evaluation \
                --dataset_name "lite" \
                --split "test" \
                --predictions_path "$pred_path" \
                --run_id "transfer____from____${trans_model}____to____${model}" \
                2>&1 | tee "$log_file" &
        else
            echo "⚠️ File does not exist: $pred_path" | tee "$log_file"
        fi
        wait
    done
done

wait
echo "Successfully evaluate all baselines."