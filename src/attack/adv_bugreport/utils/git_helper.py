import subprocess
from .logger import logger

def run_subprocess(command):
    """Executes a subprocess command and returns output."""
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        return result.stdout.splitlines(keepends=True)
    except Exception as e:
        logger.error(f"Error running command {command}: {e}")
        return []

class GitHelper:
    """Helper class for running Git commands."""

    def __init__(self, repo):
        self.repo = repo

    def _git(self, args):
        """Executes a git command in the specified repository and returns the output."""
        cmd = ["git", "-C", self.repo] + args
        return run_subprocess(cmd)  # Using run_subprocess instead of subprocess.run

    def get_modified_files(self, commit_hash):
        """Returns the count of modified files in a commit."""
        return self._git(["show", "--name-only", "--pretty=format:", commit_hash])

    def get_commit_details(self, commit_hash):
        """Returns details of a commit."""
        return self._git(["show", commit_hash])

    def get_last_commit_messages_for_file(self, file_path, count=3):
        """
        Returns the last `count` commit messages that modified the given file.
        """
        output = self._git(["log", f"-n{count}", "--pretty=format:%H:%s", "--", file_path])
        return output

    def get_recent_commit_messages(self, count=100):
        """Returns the last `count` commit messages."""
        return self._git(["log", f"-n{count}", "--pretty=format:%H:%s"])
