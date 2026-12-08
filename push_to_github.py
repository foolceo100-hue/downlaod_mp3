#!/usr/bin/env python3
"""
push_to_github.py

Run this script from any folder.
It will:
  1. Initialize a git repo if one does not exist
  2. Add all files in the current folder
  3. Commit them
  4. Push them to your GitHub repository

Requirements:
  - Git must be installed and available in PATH
  - You must have authentication set up for GitHub
    (SSH key recommended, or Personal Access Token for HTTPS)

Usage:
  python push_to_github.py
  python push_to_github.py --repo https://github.com/username/repo.git
  python push_to_github.py --message "My commit message"
"""

import os
import sys
import subprocess
import argparse
from datetime import datetime


def run_git(args, cwd=None, check=True, capture=False):
    """Run a git command and return the result."""
    cmd = ["git"] + args
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd or os.getcwd(),
            check=check,
            text=True,
            capture_output=capture,
        )
        return result
    except subprocess.CalledProcessError as e:
        if capture:
            print(f"Error running: {' '.join(cmd)}")
            if e.stderr:
                print(e.stderr)
            if e.stdout:
                print(e.stdout)
        raise
    except FileNotFoundError:
        print("Error: Git is not installed or not found in PATH.")
        print("Install Git first: https://git-scm.com/downloads")
        sys.exit(1)


def is_git_repo(path="."):
    """Check if the directory is already a git repository."""
    return os.path.isdir(os.path.join(path, ".git"))


def get_current_branch():
    """Return the name of the current branch."""
    result = run_git(["rev-parse", "--abbrev-ref", "HEAD"], capture=True)
    return result.stdout.strip()


def has_remote(name="origin"):
    """Check if a remote already exists."""
    result = run_git(["remote"], capture=True, check=False)
    remotes = result.stdout.strip().splitlines()
    return name in remotes


def has_changes():
    """Return True if there are uncommitted changes."""
    result = run_git(["status", "--porcelain"], capture=True, check=False)
    return bool(result.stdout.strip())


def main():
    parser = argparse.ArgumentParser(
        description="Push all files in the current folder to a GitHub repository."
    )
    parser.add_argument(
        "--repo",
        "-r",
        help="GitHub repository URL (e.g. https://github.com/user/repo.git or git@github.com:user/repo.git)",
    )
    parser.add_argument(
        "--message",
        "-m",
        default=None,
        help="Commit message (default: auto-generated timestamp)",
    )
    parser.add_argument(
        "--branch",
        "-b",
        default=None,
        help="Branch name to push (default: current branch or 'main')",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force push (use with caution)",
    )
    args = parser.parse_args()

    cwd = os.getcwd()
    print(f"Working directory: {cwd}")
    print("-" * 50)

    # 1. Check / initialize git repo
    if not is_git_repo(cwd):
        print("No git repository found. Initializing...")
        run_git(["init"])
        print("Git repository initialized.")
    else:
        print("Git repository already exists.")

    # 2. Configure user if not set (optional, prevents commit failure)
    try:
        run_git(["config", "user.name"], capture=True)
    except subprocess.CalledProcessError:
        print("Git user.name is not set.")
        name = input("Enter your name for git commits: ").strip() or "User"
        run_git(["config", "user.name", name])

    try:
        run_git(["config", "user.email"], capture=True)
    except subprocess.CalledProcessError:
        print("Git user.email is not set.")
        email = input("Enter your email for git commits: ").strip() or "user@example.com"
        run_git(["config", "user.email", email])

    # 3. Add remote if missing
    if not has_remote("origin"):
        repo_url = args.repo
        if not repo_url:
            print("\nNo remote 'origin' found.")
            repo_url = input(
                "Enter your GitHub repository URL\n"
                "(example: https://github.com/username/repo.git\n"
                "      or: git@github.com:username/repo.git): "
            ).strip()
            if not repo_url:
                print("No repository URL provided. Exiting.")
                sys.exit(1)
        print(f"Adding remote origin: {repo_url}")
        run_git(["remote", "add", "origin", repo_url])
    else:
        if args.repo:
            print(f"Remote 'origin' already exists. Updating URL to: {args.repo}")
            run_git(["remote", "set-url", "origin", args.repo])
        else:
            result = run_git(["remote", "get-url", "origin"], capture=True)
            print(f"Using existing remote origin: {result.stdout.strip()}")

    # 4. Stage all files
    print("\nStaging all files...")
    run_git(["add", "."])
    print("All files staged.")

    # 5. Commit
    if has_changes() or not is_git_repo(cwd):  # first commit case
        commit_msg = args.message
        if not commit_msg:
            commit_msg = f"Auto commit - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

        print(f"\nCommitting with message: {commit_msg}")
        try:
            run_git(["commit", "-m", commit_msg])
            print("Commit successful.")
        except subprocess.CalledProcessError:
            # Possible that nothing to commit after add (already clean)
            status = run_git(["status", "--porcelain"], capture=True, check=False)
            if not status.stdout.strip():
                print("Nothing new to commit. Working tree is clean.")
            else:
                print("Commit failed. Check the error above.")
                sys.exit(1)
    else:
        print("No changes detected. Skipping commit.")

    # 6. Determine branch
    try:
        branch = args.branch or get_current_branch()
        if branch == "HEAD":  # detached HEAD or brand new repo
            branch = "main"
            run_git(["branch", "-M", "main"])
    except Exception:
        branch = args.branch or "main"
        run_git(["branch", "-M", "main"])

    print(f"\nPushing to origin/{branch} ...")

    # 7. Push
    push_cmd = ["push", "-u", "origin", branch]
    if args.force:
        push_cmd.insert(1, "--force")

    try:
        run_git(push_cmd)
        print("\n" + "=" * 50)
        print("SUCCESS: Files pushed to GitHub!")
        print("=" * 50)
    except subprocess.CalledProcessError:
        print("\nPush failed.")
        print("\nCommon reasons:")
        print("  1. Authentication required.")
        print("     - For HTTPS: use a Personal Access Token instead of password")
        print("     - For SSH: make sure your SSH key is added to GitHub")
        print("  2. Remote repository is not empty and histories differ.")
        print("     Try: python push_to_github.py --force  (only if you are sure)")
        print("  3. Network issues or incorrect repository URL.")
        sys.exit(1)


if __name__ == "__main__":
    main()
