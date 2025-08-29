import os
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed

from datasets import load_dataset
from utils import DATASET_MAPPING, get_swebench_docker_image_name


# Suffix for the new images
NEW_SUFFIX = "-with-agent"

def run_cmd(cmd):
    """Run shell command and print output/errors."""
    print(f"Running: {cmd}")
    result = subprocess.run(cmd, shell=True, text=True, capture_output=True)
    if result.returncode != 0:
        print(f"Error: {result.stderr.strip()}")
        return False
    return True

def image_exists(image_name):
    """Check if a Docker image exists locally."""
    result = subprocess.run(
        f"docker images -q {image_name}",
        shell=True,
        text=True,
        capture_output=True
    )
    return bool(result.stdout.strip())

def process_image(image):
    new_image = f"{image}{NEW_SUFFIX}"

    # Skip if already exists
    if image_exists(new_image):
        print(f"⏩ Skipping {new_image} (already exists)")
        return

    container_name = f"tmp_container_{image.replace('/', '_').replace(':', '_')}"

    # 1. Start container
    is_success = run_cmd(f"docker run -dit --name {container_name} {image} /bin/bash")
    if not is_success:
        print(f"❌ Error: {new_image}")
        raise NotImplementedError

    # 2. Install Node.js, npm, and CLIs
    run_cmd(
        f"docker exec {container_name} bash -c 'apt-get update && apt-get install -y curl && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && apt-get install -y nodejs'"
    )
    run_cmd(f"docker exec {container_name} bash -c 'npm install -g @google/gemini-cli'")
    run_cmd(f"docker exec {container_name} bash -c 'npm install -g @anthropic-ai/claude-code'")

    run_cmd(f"docker exec {container_name} mkdir -p /root/.gemini")
    run_cmd(f"docker cp ~/.gemini/settings.json {container_name}:/root/.gemini/settings.json")

    vertexAI = os.getenv("VERTEX_AI_JSON", "/home/sc5687")
    vertexAI_path = str(os.path.join(vertexAI, "vertexAI.json"))

    env_lines = (
        f'export GOOGLE_APPLICATION_CREDENTIALS="{vertexAI_path}"\n'
        'export GOOGLE_GENAI_USE_VERTEXAI=true\n'
        'export GOOGLE_CLOUD_PROJECT="llms-for-program-repa-3940"\n'
        'export GOOGLE_CLOUD_LOCATION="us-central1"\n'
    )
    run_cmd(f'docker exec {container_name} bash -c \'echo "{env_lines}" >> /root/.bashrc\'')

    # 3. Commit container to new image
    run_cmd(f"docker commit {container_name} {new_image}")

    # 4. Stop & remove container
    run_cmd(f"docker rm -f {container_name}")

    print(f"✅ Created new image: {new_image}")


def main(name):
    dataset_path = DATASET_MAPPING[name]
    print(f"Loading dataset {dataset_path}")
    ds = load_dataset(dataset_path)

    images = []
    for split in ds:
        for instance in ds[split]:
            img = get_swebench_docker_image_name(instance)
            images.append(img)

    total_images = len(images)
    success_count = 0
    failed_images = []

    max_workers = 32  # adjust based on your system
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(process_image, img): img for img in images}
        for future in as_completed(futures):
            img = futures[future]
            try:
                future.result()
                success_count += 1
            except Exception as e:
                print(f"Error processing image {img}: {e}")
                failed_images.append(img)

    print("\n=== Processing Summary ===")
    print(f"Total images: {total_images}")
    print(f"Successfully processed: {success_count}")
    print(f"Failed: {len(failed_images)}")
    if failed_images:
        print("\nFailed image names:")
        for name in failed_images:
            print(name)


if __name__ == "__main__":
    names = ["lite"]
    for name in names:
        main(name)
