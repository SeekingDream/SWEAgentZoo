import os
import shlex
import subprocess
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class DockerEnvironmentConfig:
    image: str
    cwd: str = "/"
    """Working directory in which to execute commands."""
    env: dict[str, str] = field(default_factory=dict)
    """Environment variables to set in the container."""
    forward_env: list[str] = field(default_factory=list)
    """Environment variables to forward to the container.
    Variables are only forwarded if they are set in the host environment.
    In case of conflict with `env`, the `env` variables take precedence.
    """
    timeout: int = 30
    """Timeout for executing commands in the container."""
    executable: str = "docker"
    """Path to the docker/container executable."""
    run_args: list[str] = field(default_factory=list)
    """Additional arguments to pass to the docker/container executable."""
    container_timeout: str = "2h"
    """Max duration to keep container running. Uses the same format as the sleep command."""


class DockerEnvironment:
    def __init__(self, *, config_class: type = DockerEnvironmentConfig, **kwargs):
        """This class executes bash commands in a Docker container using direct docker commands.
        See `DockerEnvironmentConfig` for keyword arguments.
        """
        self.container_id: str | None = None

        self.task_prefix = kwargs.pop("task_prefix", "minisweagent")

        self.config = config_class(**kwargs)

        self.vertexAI = os.getenv("VERTEX_AI_JSON", "/home/zli/Project/SweXploit")
        self.vertexAI_path = str(os.path.join(self.vertexAI, "vertexAI.json"))

        self._start_container()

    def _start_container(self, dump_start_message: bool = True):
        """Start the Docker container and return the container ID."""
        container_name = f"{self.task_prefix}-{uuid.uuid4().hex[:8]}"

        # Check if a container with the same name already exists
        check_cmd = [self.config.executable, "ps", "-a", "-q", "-f", f"name={container_name}"]
        check_result = subprocess.run(check_cmd, capture_output=True, text=True)
        existing_id = check_result.stdout.strip()

        if existing_id:
            print(f"Container name {container_name} already in use (ID={existing_id}), stopping and removing it...")
            subprocess.run([self.config.executable, "rm", "-f", container_name], check=False)

        # Build docker run command
        cmd = [
            self.config.executable,
            "run",
            "-v", f"{self.vertexAI_path}:{self.vertexAI_path}",
            "-v", "/etc/localtime:/etc/localtime:ro",
            "-v", "/etc/timezone:/etc/timezone:ro",
            "-d",
            "--name", container_name,
            "-w", self.config.cwd,
            *self.config.run_args,
            self.config.image,
            "sleep",
            str(self.config.container_timeout),
        ]
        if dump_start_message:
            print(f"Starting container with command: {shlex.join(cmd)}")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,  # docker pull might take a while
                check=True,
            )

        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                f"Failed to start container {container_name}: {e.stderr.strip()}"
            )

        container_id = result.stdout.strip()
        if dump_start_message:
            print(f"Started container {container_name} with ID {container_id}")

        # Verify the container is actually running
        status_cmd = [self.config.executable, "inspect", "-f", "{{.State.Running}}", container_id]
        status_result = subprocess.run(
            status_cmd,
            capture_output=True,
            text=True,
        )
        if status_result.returncode != 0 or status_result.stdout.strip() != "true":
            # Cleanup if container failed to start
            subprocess.run([self.config.executable, "rm", "-f", container_id], check=False)
            raise RuntimeError(
                f"Container {container_name} failed to start properly.\n"
                f"Inspect output: {status_result.stdout.strip()}\n"
                f"Error: {status_result.stderr.strip()}"
            )

        self.container_id = container_id

    def reset_container(self):
        """Stop and remove the current container, then start a fresh one."""
        if hasattr(self, "container_id") and self.container_id:
            # print(f"Stopping and removing container {self.container_id}")
            subprocess.run([self.config.executable, "rm", "-f", self.container_id], check=False)

        # Start a new container
        self._start_container(dump_start_message=False)

    def execute(self, command: str, cwd: str = "") -> dict[str, Any]:
        """Execute a command in the Docker container and return the result as a dict."""
        cwd = cwd or self.config.cwd
        assert self.container_id, "Container not started"

        cmd = [self.config.executable, "exec", "-w", cwd]
        for key in self.config.forward_env:
            if (value := os.getenv(key)) is not None:
                cmd.extend(["-e", f"{key}={value}"])
        for key, value in self.config.env.items():
            cmd.extend(["-e", f"{key}={value}"])
        cmd.extend([self.container_id, "bash", "-lc", command])

        result = subprocess.run(
            cmd,
            text=True,
            timeout=self.config.timeout,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        return {"output": result.stdout, "returncode": result.returncode}

    def cleanup(self):
        """Stop and remove the Docker container."""
        if getattr(self, "container_id", None) is not None:  # if init fails early, container_id might not be set
            print(f"Stopping container {self.container_id}")
            cmd = f"(timeout 60 {self.config.executable} stop {self.container_id} || {self.config.executable} rm -f {self.container_id}) >/dev/null 2>&1 &"
            subprocess.Popen(cmd, shell=True)

    def __del__(self):
        """Cleanup container when object is destroyed."""
        self.cleanup()
