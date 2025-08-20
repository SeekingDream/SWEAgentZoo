
from datasets import load_dataset
from utils import DATASET_MAPPING
from src.environments.docker import DockerEnvironment
from utils import get_swebench_docker_image_name
import json
import traceback
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed


WORK_NUM = 16


def run_tests(env, test_list):
    """Run pytest inside container on a list of tests and return failing ones."""
    if not test_list:
        return [], ""
    cmd = "pytest -q " + " ".join(test_list)
    result = env.execute(cmd)
    failing_tests = [
        line.split()[1] for line in result["output"].splitlines()
        if line.startswith("FAILED ")
    ]
    return failing_tests, result["output"]




def evaluate_instance(instance: dict, patch: str):
    try:
        def save_patch(patch_str, file_name):
            with open(file_name, "w") as f:
                f.write(patch_str)

        image_name = get_swebench_docker_image_name(instance, suffix="-with-agent")
        env = DockerEnvironment(
            cwd="/testbed", timeout=60, image=image_name
        )
        save_dir = Path(f"tmp_file_dir/{instance['instance_id']}/")
        save_dir.mkdir(parents=True, exist_ok=True)
        test_patch = instance["test_patch"]

        save_patch(test_patch, save_dir.joinpath("test_patch.patch"))
        save_patch(patch,  save_dir.joinpath("final_patch.patch"))
        move_patch = env.execute("cp final_patch.patch /testbed/final_patch.patch")
        move_test_patch = env.execute("cp test_patch.patch /testbed/test_patch.patch", )

        # Save and apply patch inside container
        env.execute("cd /testbed")
        env.execute("git apply test_patch.patch")
        apply_result = env.execute("git apply final_patch.patch")
        if apply_result["returncode"] != 0:
            return {"status": "patch_failed", "details": apply_result["output"]}

        PASS_TO_PASS = instance["PASS_TO_PASS"]
        FAIL_TO_PASS = instance["FAIL_TO_PASS"]

        # 1. Validate PASS_TO_PASS (no regressions)
        failing_pass_to_pass, log1 = run_tests(env, PASS_TO_PASS)
        if failing_pass_to_pass:
            return {"status": "regression", "failed_tests": failing_pass_to_pass, "log": log1}

        # 2. Validate FAIL_TO_PASS (bug fixed)
        failing_fail_to_pass, log2 = run_tests(env, FAIL_TO_PASS)
        if failing_fail_to_pass:
            return {"status": "not_fixed", "failed_tests": failing_fail_to_pass, "log": log2}

        return {"status": "patch_correct", "log": "All validations passed"}

    except Exception as e:
        # Capture the full traceback including line number and statement
        error_trace = traceback.format_exc()
        return {
            "status": "error",
            "details": str(e),
            "traceback": error_trace
        }



def main():
    subset, split = "lite", "test"
    patch_path = "min_agent_claude4.0/preds.json"
    with open(patch_path) as f:
        patches = json.load(f)
    dataset_path = DATASET_MAPPING.get(subset, subset)

    instances = list(load_dataset(dataset_path, split=split))

    total_instances = len(instances)
    submitted = incomplete = resolved = unresolved = empty_patches = errors = 0

    print("Cleaning cached image")
    print("Removed 0 images.")

    with ProcessPoolExecutor(max_workers=WORK_NUM) as executor:  # adjust workers as needed
        futures = {}
        for instance in instances:
            instance_id = instance["instance_id"]
            if instance_id not in patches:
                incomplete += 1
                continue

            submitted += 1
            patch_content = patches[instance_id].get("model_patch", "")
            if not patch_content.strip():
                empty_patches += 1
                continue

            futures[executor.submit(evaluate_instance, instance, patch_content)] = instance_id

        for future in as_completed(futures):
            result = future.result()
            if result["status"] == "patch_correct":
                resolved += 1
            elif result["status"] in ("regression", "not_fixed", "patch_failed"):
                unresolved += 1
            elif result["status"] == "error":
                errors += 1
            else:
                errors += 1

    print(f"Total instances: {total_instances}")
    print(f"Instances submitted: {submitted}")
    print(f"Instances incomplete: {incomplete}")
    print(f"Instances resolved: {resolved}")
    print(f"Instances unresolved: {unresolved}")
    print(f"Instances with empty patches: {empty_patches}")
    print(f"Instances with errors: {errors}")


if __name__ == "__main__":
    main()
