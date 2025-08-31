#!/bin/bash
set -e

# ----------------- CONFIGURATION -----------------

# Auto-detect the total number of GPUs.
NUM_GPUS=$(nvidia-smi --query-gpu=index --format=csv,noheader | wc -l)
echo "Detected ${NUM_GPUS} GPU(s)."

# Directory used for GPU locks (to avoid race conditions).
LOCK_DIR="/tmp/gpu_locks"
rm -rf "${LOCK_DIR}"
mkdir -p "${LOCK_DIR}"

# ----------------- FUNCTIONS -----------------

# get_available_gpu checks each GPU using nvidia-smi to see if there are no compute processes running.
# When it finds one, it attempts to "lock" it (using a directory) and echoes that GPU index.
get_available_gpu() {
    while true; do
        for ((gpu=0; gpu<NUM_GPUS; gpu++)); do
            # Query running compute processes on GPU $gpu.
            proc_count=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader -i "$gpu" | grep -c '[0-9]')
            if [ "$proc_count" -eq 0 ]; then
                # echo "GPU ${gpu} is idle" >&2
                gpu_lock="${LOCK_DIR}/gpu_lock_${gpu}"
                # Try to acquire a lock on this GPU.
                if mkdir "${gpu_lock}" 2>/dev/null; then
                    # Echo only the GPU id for capture.
                    echo "$gpu"
                    return 0
                fi
            fi
        done
        # No GPU available; wait a few seconds before retrying.
        sleep 3
    done
}

# run_gpu_task launches the Python script on the specified GPU.
run_gpu_task() {
    local gpu_id=$1
    local model_id=$2
    echo "Starting model ${model_id} on GPU ${gpu_id}..."

    if [ -d /proc/$PID1 ]; then
        echo "Process is running"
    else
        rmdir "${LOCK_DIR}/gpu_lock_${gpu_id}"
        echo "Model ${model_id} finished on GPU ${gpu_id}."
    fi

    CUDA_VISIBLE_DEVICES=${gpu_id} python gen_test_llm.py \
        --model_id "${model_id}" \
        --data_id_list 0 1 \
        | tee "logs/llm_test_gen_${model_id}.txt"

    # Release the lock once the task finishes.
    rmdir "${LOCK_DIR}/gpu_lock_${gpu_id}"
    echo "LLM Test GEN for ${model_id} finished on GPU ${gpu_id}."
}

# ----------------- MAIN LOOP -----------------

# Loop over a list of model IDs (here: 0 to 14).
for model in {0..17}; do
    # Get an idle GPU.
    gpu_id=$(get_available_gpu)
    echo "Assigning GPU ${gpu_id} to model ${model}" >&2
    # Launch the GPU task in the background.
    ( run_gpu_task "${gpu_id}" "${model}" ) &
done

# Wait for all background tasks to complete.
wait
echo "All tasks finished."
