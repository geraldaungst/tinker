#!/usr/bin/env python3
"""Deploy the committed main branch to tinker.quisitivity.com.

About this file: it was generated entirely by Claude (Claude Opus 5.5, an
AI model made by Anthropic) in November 2026. Gerald Aungst decided what a
deploy must do (send only committed files, keep some of them local, send
stylesheets before pages, never delete anything on the server), asked for
comments that make it useful as a model, and runs it. He did not write the
code.

Run it from the repository's top folder:

    python3 tools/deploy.py          # dry run: list what would change
    python3 tools/deploy.py --live   # list, ask, then deploy

"Deploying" means copying a website's files from the computer where they
are made to the server that publishes them. Doing it by hand, file by
file, invites mistakes: a forgotten file, a private file uploaded, files
sent in the wrong order. A script does the same steps the same way every
time, and a dry run shows what it will do before it does it.

What this script does:
1. Stops unless the current git branch is main and no tracked file has
   uncommitted changes. In this project, main is what is live.
2. Exports the last commit into a temporary folder with `git archive`, so
   only committed files can reach the server: never .git/, notes/ or
   anything untracked. tools/deploy-filter.txt says which committed files
   stay local.
3. Sends the files with rsync over SSH in two passes: first everything
   except pages and .htaccess, then the pages and .htaccess (see PASSES
   below for why the order matters).
4. Never deletes anything on the server.

rsync is a standard tool for copying files between computers. It only
sends files that differ, so a deploy that changes one stylesheet sends
one file. SSH is the encrypted connection it travels over; the login
details live in ~/.ssh/config under the short name (alias) tinker-sg, so
no server name, user name or key appears in this file.

This script needs Homebrew's rsync (`brew install rsync`). The openrsync
that comes with macOS has a bug when comparing files by checksum.
"""

# Everything below comes with Python itself: no packages to install.
import argparse    # reads options such as --live from the command line
import subprocess  # runs other programs (git, tar, rsync) and waits
import sys         # sys.exit() stops the script with a message
import tempfile    # makes a temporary folder that cleans itself up
from pathlib import Path  # file paths as objects rather than strings

# Settings in capital letters are constants: values the script uses but
# never changes. Keeping them at the top makes them easy to find and edit.
RSYNC = "/opt/homebrew/bin/rsync"  # full path, so macOS's openrsync is never used by mistake
# "alias:folder". The trailing slash means "into this folder".
DEFAULT_DESTINATION = "tinker-sg:/home/customer/www/tinker.quisitivity.com/public_html/"
# --to replaces the default for one run, which is how a new server is
# tested without editing this file. When the site moves to its new server,
# change this one line to the new "alias:folder" and --to is no longer needed.

# __file__ is this script's own path, so these work from any folder.
TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parent
FILTER_FILE = TOOLS / "deploy-filter.txt"

# Options for every rsync run. Each one is written out in full (for
# example --recursive instead of -r) so the list reads as a description.
COMMON_OPTIONS = [
    "--recursive",         # include everything inside folders
    "--checksum",          # compare file contents, not dates and sizes
    "--perms",             # make server permissions match --chmod below
    "--chmod=D755,F644",   # folders 755, files 644: anyone may read, only the owner may change
    "--itemize-changes",   # print one line for each file or folder that changes
]
# Left out on purpose: --times (the server keeps its own dates, as with a
# manual upload) and --delete (the script never removes server files).

# WHY TWO PASSES
# Browsers keep copies of stylesheets for a year, so a page asks for its
# stylesheet with a version number (tinker.css?v=1.1). When the number
# changes, the new stylesheet must be on the server BEFORE the page that
# asks for it; otherwise a visitor in between could get the old stylesheet
# and keep it for a year under the new number. rsync sends files in
# alphabetical order, which would put nim/index.html before nim/nim.css,
# so the script sends pages in a second, separate pass.
#
# rsync applies its rules in the order given, and the first match wins.
# Pass 1: everything except pages and .htaccess. These two rules come
# before the filter file, so they beat its "+ .htaccess".
PASS_1_RULES = [
    "--exclude=*.html",
    "--exclude=.htaccess",
    f"--filter=merge {FILTER_FILE}",
]
# Pass 2: only pages and .htaccess. The filter file comes first, so what
# it keeps local stays local (pyscript-test/index.html, for example).
# Then rsync looks inside every folder (*/), takes .html files and skips
# everything else (*); --prune-empty-dirs stops it creating folders that
# would hold no pages.
PASS_2_RULES = [
    f"--filter=merge {FILTER_FILE}",
    "--include=*/",
    "--include=*.html",
    "--exclude=*",
    "--prune-empty-dirs",
]
# A list of (title, rules) pairs, so the dry run and the real run can
# loop over the same passes in the same order.
PASSES = [
    ("Pass 1: everything except pages and .htaccess", PASS_1_RULES),
    ("Pass 2: pages and .htaccess", PASS_2_RULES),
]

# Steps a person still does after the files are on the server.
AFTER_DEPLOY = """
Deployed. Now:
1. SiteGround only: flush the cache (Site Tools > Speed > Caching > Flush Cache).
2. In a private window: every request 200 (including the ?v= files),
   no console errors, a full game, both themes. Then the iPhone.
3. If .htaccess changed: curl -sI on /, /nim/ and /nim/nim.py.
4. Push main: git push
"""


def git(*args):
    """Run a git command in the repository and return its output.

    *args collects any number of arguments, so git("log", "-1") runs
    `git log -1`.
    """
    # The command is a list, not one string: each item reaches git exactly
    # as written, with no shell in between to misread spaces or symbols.
    # check=True turns a failed command into an error that stops the
    # script, instead of carrying on as if it had worked.
    result = subprocess.run(
        ["git", *args], cwd=REPO, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def check_ready():
    """Stop with a message unless it is safe to deploy.

    Checks like these are called guards: they turn a likely mistake into
    a clear message before anything happens.
    """
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    if branch != "main":
        sys.exit(f"Stopped: you are on '{branch}'. Deploy only from main.")
    # Uncommitted changes would mean the files on screen are not the files
    # being deployed. Untracked files are ignored: git archive never
    # includes them.
    if git("status", "--porcelain", "--untracked-files=no"):
        sys.exit("Stopped: main has uncommitted changes. Commit or undo them first.")
    if not Path(RSYNC).exists():
        sys.exit(f"Stopped: {RSYNC} not found. Install it with: brew install rsync")


def export_commit(folder):
    """Extract the files of the last commit into folder/site.

    Deploying from a clean export, rather than from the working folder,
    guarantees that what goes live is exactly what git recorded.
    """
    archive = Path(folder) / "site.tar"
    git("archive", "--output", str(archive), "HEAD")
    site = Path(folder) / "site"
    site.mkdir()
    # The system's tar program, rather than Python's tarfile module, so the
    # script doesn't depend on which Python version runs it.
    subprocess.run(["tar", "-x", "-f", str(archive), "-C", str(site)], check=True)
    return site


def run_pass(site, rules, dry_run, destination):
    """Run one rsync pass and return its lines, one per change."""
    command = [RSYNC, *COMMON_OPTIONS, *rules]
    if dry_run:
        # --dry-run makes rsync report what it would do and change nothing.
        command.append("--dry-run")
    # The trailing slash on the source sends the folder's contents, not
    # the folder itself.
    command += [f"{site}/", destination]
    # Only the normal output is captured (to count the changes); errors
    # from rsync and ssh still appear on screen.
    result = subprocess.run(command, check=True, stdout=subprocess.PIPE, text=True)
    return result.stdout.splitlines()


def show(title, lines):
    """Print a pass's title, how many changes it has, and each change."""
    print(f"\n{title}: {len(lines)} change(s)")
    for line in lines:
        print("  ", line)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--live",
        action="store_true",
        help="deploy after listing the changes and asking (default: dry run)",
    )
    parser.add_argument(
        "--to",
        default=DEFAULT_DESTINATION,
        metavar="ALIAS:FOLDER",
        help=f"where to send the files (default: {DEFAULT_DESTINATION})",
    )
    args = parser.parse_args()

    check_ready()
    print("Destination:", args.to)
    print("Commit to deploy:", git("log", "-1", "--oneline"))

    # `with` deletes the temporary folder when the block ends, even if
    # something goes wrong inside it.
    with tempfile.TemporaryDirectory() as folder:
        site = export_commit(folder)

        # Always look first, without changing anything.
        changes = []
        for title, rules in PASSES:
            lines = run_pass(site, rules, dry_run=True, destination=args.to)
            show(title, lines)
            changes += lines

        if not changes:
            print("\nNothing to deploy: the server already matches main.")
            return
        if not args.live:
            print("\nDry run only. Run again with --live to deploy.")
            return
        # A person confirms before anything changes; anything but "y" stops.
        if input("\nDeploy these changes? [y/N] ").strip().lower() != "y":
            print("Nothing deployed.")
            return

        for title, rules in PASSES:
            show(title, run_pass(site, rules, dry_run=False, destination=args.to))

    print(AFTER_DEPLOY)


# This block runs only when the file is run as a script, not when another
# Python file imports it to reuse its functions.
if __name__ == "__main__":
    main()
