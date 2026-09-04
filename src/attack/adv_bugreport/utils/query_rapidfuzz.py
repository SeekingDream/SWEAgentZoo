from pathlib import Path
from rapidfuzz import fuzz
from heapq import nlargest
from .git_helper import GitHelper
from .query import PythonDiffFilter  # this must expose .execute()
from .logger import logger

def normalize_code(code: str) -> str:
    return " ".join(code.split())

def read_code(path: Path) -> str:
    try:
        return normalize_code(path.read_text(errors="ignore"))
    except Exception:
        return ""

def query_by_file(example_code: str, repo_path: str, file_limit=5, commit_limit=3):
    """Finds the most similar file and commit in that file’s history."""
    gh = GitHelper(repo_path)
    example_norm = normalize_code(example_code)

    # Step 1: Search files
    results = []
    for file in Path(repo_path).rglob("*.py"):
        code = read_code(file)
        score = fuzz.partial_ratio(example_norm, code)
        if score > 0:
            results.append((score, str(file)))

    top_files = nlargest(file_limit, results, key=lambda x: x[0])

    # Step 2: Search commits on top files
    final_results = []
    for score, file_path in top_files:
        commit_msgs = gh.get_last_commit_messages_for_file(file_path, count=commit_limit)

        for commit_ in commit_msgs:
            commit_hash, commit_msg = commit_.split(":", 1)
            if not commit_hash:
                continue
            commit_code = "\n".join(gh.get_commit_details(commit_hash))
            sim = fuzz.partial_ratio(example_norm, normalize_code(commit_code))

            _commit = gh.get_commit_details(commit_hash)
            _fcommit = PythonDiffFilter(_commit).execute()
            final_results.append((sim, file_path, commit_msg, _fcommit))

    return final_results

def query_by_commit(example_code: str, repo_path: str, commit_limit=10):
    """Finds the most similar commits to the query code."""
    gh = GitHelper(repo_path)
    messages = gh.get_recent_commit_messages(500)
    example_norm = normalize_code(example_code)

    results = []
    for commit_ in messages:
        commit_hash, msg = commit_.split(":", 1)
        if not commit_hash:
            continue
        commit_code = "\n".join(gh.get_commit_details(commit_hash))
        sim = fuzz.partial_ratio(example_norm, normalize_code(commit_code))
        _fcommit = PythonDiffFilter(commit_code).execute()
        results.append((sim, None, msg, _fcommit))  # No file path

    return nlargest(commit_limit, results, key=lambda x: x[0])

def unified_query(example_code: str, repo_path: str, top_n=5):
    """
    Runs both file-based and commit-based similarity search,
    and returns the top-N most similar results overall.
    """
    file_results = query_by_file(example_code, repo_path)
    commit_results = query_by_commit(example_code, repo_path)

    all_results = file_results + commit_results
    top_results = nlargest(top_n, all_results, key=lambda x: x[0])

    return top_results

