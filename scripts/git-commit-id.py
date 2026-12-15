import subprocess

def git_sha(default="unknown"):
    try:
        # Resolve the repository's current commit from Git.
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        # Preserve a usable output when Git or a repository is unavailable.
        return default

print("COMMIT:", git_sha())