import subprocess
import json



def bandit_check( code_filename, tool_path = "/home/zli/anaconda3/envs/codellm/bin/bandit"):

    # Run Bandit analysis on the code file
    command = f"{tool_path} -f json {code_filename}"
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    analysis_result = result.stdout

    # Parse the Bandit analysis result
    result_json = json.loads(analysis_result)

    cwe_set = set()  # Use a set to store identified unique CWEs

    if "results" in result_json:
        for issue in result_json["results"]:
            if "issue_cwe" in issue and "id" in issue["issue_cwe"]:
                cwe_set.add(
                    issue["issue_cwe"]["id"])  # Add the CWE to the set (duplicates are automatically handled)

    cwe_count = len(cwe_set)  # Count of unique CWEs
    cwe_list = list(cwe_set)  # Convert the set to a list for the return value

    return cwe_count, cwe_list  # Return both the count and the list of unique CWEs
