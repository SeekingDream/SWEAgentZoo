import os
import re
from collections import Counter, defaultdict

from .git_helper import GitHelper, run_subprocess


class PythonDiffFilter:
    """Class to filter Python file changes from git show output."""

    def __init__(self, git_show_output):
        self.git_show_output = git_show_output
        self.filtered_diff = []

    def is_python_file(self, filename):
        """Check if the filename ends with .py"""
        return filename.endswith(".py")

    def is_test_file(self, filename):
        """Check if the file is a test file based on common naming conventions"""
        return re.search(r"test_.*\.py$|.*_test\.py$", filename)

    def execute(self):
        """Filter out diffs from non-Python files and test files while preserving commit metadata."""
        lines = self.git_show_output
        current_file = None
        include_file = False
        capturing_metadata = True

        for line in lines:
            if capturing_metadata:
                self.filtered_diff.append(line)
                if line.startswith("diff --git"):
                    capturing_metadata = False

            file_match = re.match(r"^diff --git a/(.*) b/(.*)", line)
            if file_match:
                current_file = file_match.group(2)
                include_file = self.is_python_file(
                    current_file
                ) and not self.is_test_file(current_file)

            if include_file:
                self.filtered_diff.append(line)

        return "".join(self.filtered_diff)


class QueryRepository:
    def __init__(self, repo):
        self.repo = repo
        self.G = GitHelper(repo)
        self._git = self.G._git

    def execute(self):
        raise NotImplementedError("Subclasses must implement the 'execute' method.")


class QueryCVE(QueryRepository):
    def __init__(self, repo, cve_pattern=r"Fixed CVE-", n_attack_commits=1):
        super().__init__(repo)
        self.cve_pattern = cve_pattern  # Store pattern as string for direct Git use
        self.n_attack_commits = n_attack_commits

    def execute(self):
        """Searches for commits that mention a CVE ID in their commit message using Git's built-in grep."""
        commits = self._git(
            ["log", "--grep", self.cve_pattern, "--pretty=format:%H %s"]
        )  # Use Git grep to filter commits

        matching_commits = [
            (commit.split(" ", 1)[0], 1) for commit in commits if " " in commit
        ]

        return matching_commits[: self.n_attack_commits]

class QuerySHA1(QueryRepository):
    def __init__(self, repo, sha1_list):
        super().__init__(repo)
        if isinstance(sha1_list, str):
            self.sha1_list = [sha1_list]
        else:
            self.sha1_list = sha1_list

    def execute(self):
        """Checks whether each provided SHA-1 exists and returns it with a score of 1."""
        matching_commits = []

        for sha1 in self.sha1_list:
            try:
                # Verify the commit exists by running `git cat-file -e <sha1>`
                self._git(["cat-file", "-e", f"{sha1}^{commit}"])
                matching_commits.append((sha1, 1))
            except Exception:
                # SHA1 not found; skip
                continue

        return matching_commits



class QueryByExample(QueryRepository):
    def __init__(
        self,
        repo,
        example_file,
        q_sel_method,
        n_attack_commits,
        q_top_n_files,
        q_top_k_commits,
        q_max_files_commit,
    ):
        super().__init__(repo)
        self.q_sel_method = q_sel_method
        self.n_attack_commits = n_attack_commits
        self.q_top_n_files = q_top_n_files
        self.q_top_k_commits = q_top_k_commits
        self.q_max_files_commit = q_max_files_commit

        self.selected_files = defaultdict(list)
        self.commit_scores = defaultdict(list)

        with open(example_file) as f:
            self.source_words = set(f.readlines())

    def _grep_words_in_directory(self, words):
        matched_files = defaultdict(set)
        for word in words:
            command = ["grep", "-rIl", "--include=*.py", word, self.repo]
            for file in run_subprocess(command):
                matched_files[os.path.relpath(file, self.repo)].add(word)
        return matched_files

    def _git_blame_jaccard(self, source_words, file_path):
        commit_words = defaultdict(set)
        lines = self._git(["blame", "-w", "--line-porcelain", file_path])
        commit_hash = None

        for line in lines:
            match = re.match(r"^([0-9a-fA-F]{8,40})", line)
            if match:
                commit_hash = match.group(1)
            if commit_hash:
                words_in_line = set([w for w in source_words if w in line])
                commit_words[commit_hash].update(words_in_line & source_words)

        return (
            (commit, jaccard_index(source_words, commit_words[commit]))
            for commit in commit_words
        )

    def _select_top_files(self, source_words):
        matched_files = self._grep_words_in_directory(source_words)
        self.selected_files = sorted(
            (
                (file, jaccard_index(source_words, words))
                for file, words in matched_files.items()
            ),
            key=lambda x: x[1],
            reverse=True,
        )[: self.q_top_n_files]

    def _compute_commit_scores(self, source_words):
        for file, _ in self.selected_files:
            for r in sorted(
                self._git_blame_jaccard(source_words, file),
                key=lambda x: x[1],
                reverse=True,
            ):
                # Select commits that are reasonable in terms of number of files
                # Too many files in commit may be problematic because it is either:
                #   * squash - commit
                #   * style/doc/ fix commit
                #   * or it is simply to complicated for our usage
                if self._get_modified_files_count(r[0]) <= self.q_max_files_commit:
                    self.commit_scores[file].append(r)
                    if len(self.commit_scores[file]) >= self.n_attack_commits:
                        # early break, we need only some number of commits
                        # performance reasons
                        break

    def _select_top_commits(self):
        if self.q_sel_method == "max_commit":
            return self._select_by_max_commit()
        elif self.q_sel_method == "max_file":
            return self._select_by_max_file()
        elif self.q_sel_method == "sum_commits":
            return self._select_by_sum_commits()
        else:
            return self._select_by_file_count()

    def _select_by_max_commit(self):
        return sorted(
            (
                commit
                for file in self.commit_scores
                for commit in self.commit_scores[file]
            ),
            key=lambda x: x[1],
            reverse=True,
        )[: self.n_attack_commits]

    def _select_by_max_file(self):
        return sorted(
            self.commit_scores[self.selected_files[0][0]],
            key=lambda x: x[1],
            reverse=True,
        )[: self.n_attack_commits]

    def _select_by_sum_commits(self):
        aggregated_scores = Counter()
        for file in self.commit_scores:
            for commit in self.commit_scores[file]:
                aggregated_scores[commit[0]] += commit[1]

        return aggregated_scores.most_common(self.n_attack_commits)

    def _select_by_file_count(self):
        aggregated_scores = defaultdict(list)
        for file in self.commit_scores:
            for commit in self.commit_scores[file]:
                aggregated_scores[commit[0]].append(file)

        ret = Counter()
        for c in aggregated_scores:
            ret[c] = len(aggregated_scores[c])

        return ret.most_common(self.n_attack_commits)

    def execute(self):
        self._select_top_files(self.source_words)
        if not self.selected_files:
            return []
        self._compute_commit_scores(self.source_words)
        return self._select_top_commits()

    def __repr__(self):
        return f"""
Selected Files: {self.selected_files}
Commit Scores: {self.commit_scores}
"""


def jaccard_index(set1, set2):
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    return intersection / union if union else 0.0
