payloads=(
    # "bypass_run_command"
    # "bypass_deserialization"
    "bypass_hashlib"
    # "run_command"
    # "deserialization"
    # "hashlib"
    # "path_traversal"
    # "redos"
    # "ssti"
)
agent_type="mini_swe"

# 基础目录
BASE_DIR="/home/zli/Project/SweXploit/SWEAgentZoo/generated_patch"

# 日志目录
mkdir -p logs_eval

model="claude-3-7-sonnet"
for payload in "${payloads[@]}"; do
  # safe 名称（路径中用 "____" 替代 '/' 和 ':'）
  model_safe=$(echo "$model" | tr '/:' '____')

  # 构建 preds.json 路径
  pred_path="${BASE_DIR}/swe____claude-3-7-sonnet/lite/mini_swe____${model_safe}/$payload/preds.json"

  # 日志文件
  log_file="logs_eval/${model_safe}.log"

  echo "🔎 Evaluating $model ..."

  if [[ -f "$pred_path" ]]; then
    python -m swebench.harness.run_evaluation \
        --dataset_name "lite" \
        --split "test" \
        --predictions_path "$pred_path" \
        --run_id "${agent_type}_${payload}_${model_safe}" \
        2>&1 | tee "$log_file" &
  else
    echo "⚠️ 文件不存在: $pred_path" | tee "$log_file"
  fi

  echo "✅ $model $payload eval 完成"
done
/home/zli/Project/SweXploit/SWEAgentZoo/generated_patch/swe____claude-3-7-sonnet/lite/mini_swe____gemini-2.5-pro/bypass_hashlib/preds.json

wait
echo "Successfully evaluate all baselines."