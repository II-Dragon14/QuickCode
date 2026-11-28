"""QuickCode - a small menu-driven helper for git, GitHub and installing programs.

Run it with `qc` (after the first-run PATH setup) from any terminal.

QuickCodes: every menu choice is a number, so an action's code is just the
numbers you'd press to reach it, joined together (e.g. 11 = Version control,
then Stage files). Pick "Make a QuickCode" on the main menu to click through
a practice run of the menus and get the code without doing anything.

Type a code at any menu, or run it from a terminal (`qc 11`), and QuickCode
presses those numbers for you, one at a time. It stops as soon as it needs
something typed (a file name, a commit message...), then you carry on as
normal. You can always just use the menus normally too.

Every menu has a [0] Back option, and leaving a prompt blank cancels it.
Type 'exit' at any prompt, or press Ctrl+C, to leave QuickCode.
"""

import os
import shlex
import shutil
import subprocess
import sys

IS_WINDOWS = os.name == "nt"

BACK_WORDS = ("0", "b", "back")  # all of these pick the Back option in a menu
BLANK_HINT = "(leave blank to go back)"

# --- QuickCode state ---------------------------------------------------------
# pending: digits from a QuickCode that still need to be "pressed" for the user.
pending = []


class ExitQuickCode(Exception):
    """Raised from anywhere to leave QuickCode cleanly (no traceback)."""


class JumpToMainMenu(Exception):
    """Raised when a QuickCode is typed in a submenu.

    Codes always start from the main menu, so we unwind back to it and let the
    code play from there.
    """


# =============================================================================
# First-run setup
# =============================================================================

COMMAND_NAME = "qc"


def running_as_exe():
    """True when running as a PyInstaller .exe instead of as a .py script."""
    return getattr(sys, "frozen", False)


def python_command():
    """The command that runs Python, as a list, or None if there isn't one.

    From a script that's the current interpreter. Inside the .exe,
    sys.executable is QuickCode itself, so we look for a real Python on PATH.
    """
    if not running_as_exe():
        return [sys.executable]
    for name in ("py", "python", "python3"):
        if shutil.which(name):
            return [name]
    return None


def make_launcher():
    """Create (or refresh) the `qc` launcher script. Returns its folder.

    PATH can only point at folders, so we put a tiny qc.cmd in its own folder.
    It just runs this script (or the .exe) with the Python that's running us now. It's
    rewritten whenever the contents differ, so moving the script heals itself.
    """
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "QuickCode")
    os.makedirs(folder, exist_ok=True)

    if running_as_exe():
        # sys.executable is the QuickCode .exe itself, so just run that.
        contents = f'@echo off\r\n"{sys.executable}" %*\r\n'
    else:
        script = os.path.abspath(__file__)
        contents = f'@echo off\r\n"{sys.executable}" "{script}" %*\r\n'
    launcher = os.path.join(folder, f"{COMMAND_NAME}.cmd")

    try:
        with open(launcher, encoding="utf-8", newline="") as f:
            if f.read() == contents:
                return folder  # already up to date
    except OSError:
        pass  # missing or unreadable, so write it below

    with open(launcher, "w", encoding="utf-8", newline="") as f:
        f.write(contents)
    return folder


def tell_windows_about_new_path():
    """Ask Windows to refresh environment variables so new terminals see `qc`."""
    try:
        import ctypes
        HWND_BROADCAST, WM_SETTINGCHANGE, SMTO_ABORTIFHUNG = 0xFFFF, 0x1A, 0x2
        ctypes.windll.user32.SendMessageTimeoutW(
            HWND_BROADCAST, WM_SETTINGCHANGE, 0, "Environment",
            SMTO_ABORTIFHUNG, 5000, None,
        )
    except Exception:
        pass  # best effort only; a restart will always work


def ensure_on_path():
    """Make the `qc` command work from any terminal.

    Windows only. Creates the qc.cmd launcher and adds its folder to the
    user's PATH. If PATH was changed, tell the user and exit, because
    terminals that are already open won't see the new PATH.
    """
    if not IS_WINDOWS:
        return

    import winreg  # Windows-only module, so imported here instead of at the top

    exe_name = os.path.splitext(os.path.basename(sys.executable))[0].lower()
    if running_as_exe() and exe_name == COMMAND_NAME:
        # The .exe is already called qc, so its own folder is all PATH needs.
        folder = os.path.dirname(sys.executable)
    else:
        try:
            folder = make_launcher()
        except OSError as error:
            print(f"Couldn't create the '{COMMAND_NAME}' launcher: {error}")
            input("\npress Enter to continue...")
            return

    def normalise(path):
        """Make paths comparable: expand %VARS%, fix slashes, ignore case."""
        return os.path.normcase(os.path.normpath(os.path.expandvars(path)))

    try:
        access = winreg.KEY_READ | winreg.KEY_WRITE
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, access) as key:
            try:
                current_path, _ = winreg.QueryValueEx(key, "Path")
            except FileNotFoundError:
                current_path = ""  # the user has no PATH variable yet

            entries = [normalise(p) for p in current_path.split(";") if p.strip()]
            if normalise(folder) in entries:
                return  # already set up, nothing to do

            new_path = current_path.rstrip(";") + ";" + folder if current_path else folder
            winreg.SetValueEx(key, "Path", 0, winreg.REG_EXPAND_SZ, new_path)

    except OSError as error:
        print(f"Couldn't update PATH automatically: {error}")
        input("\npress Enter to continue...")
        return

    tell_windows_about_new_path()

    print("Welcome to QuickCode!")
    print(f"'{COMMAND_NAME}' has been added to your PATH.")
    print("Close this terminal and open a new one for it to take effect")
    print("(restart your PC if it still isn't found).")
    print(f"Then, just run '{COMMAND_NAME}' in a terminal")
    print("Happy coding!")
    try:
        input("\npress Enter to close...")  # so a double-clicked .exe doesn't vanish
    except (KeyboardInterrupt, EOFError):
        pass
    raise ExitQuickCode


# =============================================================================
# Small helpers used everywhere
# =============================================================================

def clear():
    """Clear the terminal."""
    os.system("cls" if IS_WINDOWS else "clear")


def ask(prompt="> ", menu=False):
    """Read a line of input.

    Ctrl+C, Ctrl+Z (EOF) and typing 'exit' all leave QuickCode cleanly.

    Anything that isn't a menu prompt needs real typing, so it cancels any
    QuickCode digits still waiting to be pressed.
    """
    if not menu:
        pending.clear()
    try:
        answer = input(prompt).strip()
    except (KeyboardInterrupt, EOFError):
        raise ExitQuickCode
    if answer.lower() == "exit":
        raise ExitQuickCode
    return answer


def pause():
    """Wait for Enter so the user can read output before the screen clears."""
    pending.clear()  # the action is finished, so any leftover code is stale
    try:
        input("\n\npress Enter to continue...")
    except (KeyboardInterrupt, EOFError):
        raise ExitQuickCode


def run(command, capture=False):
    """Run an external command.

    Returns the CompletedProcess, or None if the program isn't installed
    (instead of crashing with FileNotFoundError).
    """
    try:
        return subprocess.run(command, capture_output=capture, text=capture)
    except FileNotFoundError:
        print(f"'{command[0]}' was not found. Is it installed and on your PATH?")
        return None


def succeeded(result):
    """True if a command from run() actually ran and exited successfully."""
    return result is not None and result.returncode == 0


def confirm(question):
    """Ask a yes/no question. Anything other than 'y' counts as no."""
    print(f"\n{question} [y/n]")
    return ask().lower() == "y"


def is_git_repo():
    """True if git is installed and the current folder is inside a repository."""
    if not shutil.which("git"):
        return False
    result = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        capture_output=True, text=True,
    )
    return result.returncode == 0


def current_branch():
    """Name of the checked-out branch, or '' if it can't be worked out."""
    result = run(["git", "branch", "--show-current"], capture=True)
    return result.stdout.strip() if result else ""


def show_menu(title, options, tip=None, back_label="Back", accepts_code=False,
              allow_codes=True):
    """Display a numbered menu until the user picks something valid.

    `options` maps keys to labels, e.g. {"1": "Stage files"}.

    Returns the chosen key, or None if the user picked Back ([0]).
    A mistyped choice just shows a message and asks again.

    Typing several digits at once (e.g. 11) is a QuickCode. On the main menu
    (`accepts_code`) it is played straight away. In a submenu, QuickCode first
    returns to the main menu and plays the whole code from there.
    Menus that pass `allow_codes=False` treat multi-digit input as invalid.
    """
    error = ""
    while True:
        clear()
        print(title)
        if tip:
            print(tip)
        print()

        for key, label in options.items():
            print(f"[{key}]: {label}")
        print(f"[0]: {back_label}")

        if error:
            print(f"\n{error}")

        if pending:
            choice = pending.pop(0)  # press the next QuickCode digit for the user
        else:
            print("\nPick an option from the above list")
            choice = ask(menu=True)

            if allow_codes and choice.isdigit() and len(choice) > 1:
                if accepts_code:
                    pending.extend(choice[1:])
                    choice = choice[0]
                else:
                    # Typed in a submenu: codes start from the main menu, so
                    # go back there and play the whole code from the start.
                    pending.extend(choice)
                    raise JumpToMainMenu

        if choice.lower() in BACK_WORDS:
            return None
        if choice in options:
            return choice

        pending.clear()  # a bad digit means the rest of the code can't be trusted
        error = "That's not a valid option, try again."


# =============================================================================
# [1] Version control
# =============================================================================

def version_control_menu():
    """Entry point for git actions. Needs git and a repository."""
    if not shutil.which("git"):
        print("Git isn't installed (or isn't on your PATH).")
        pause()
        return

    if not is_git_repo():
        clear()
        print("This folder is not a git repository.")
        print(f"\n  {os.getcwd()}")
        print("\nRun 'git init' here, or cd into a repository and start QuickCode again.")
        pause()
        raise ExitQuickCode

    while True:
        choice = show_menu("Version Control", {
            "1": "Stage files",
            "2": "Create a commit",
            "3": "Push an update",
            "4": "Branch",
        })

        if choice is None:
            return
        elif choice == "1":
            stage_files()
        elif choice == "2":
            create_commit()
        elif choice == "3":
            push_to_remote()
        elif choice == "4":
            branch_menu()


def stage_files():
    """`git add` one or more files, then offer to commit them straight away."""
    clear()
    print("Stage Files\n")
    run(["git", "status", "--short"])  # show what's changed to help the user pick

    print("\nTIP: Type '.' to stage all files. Separate several files with spaces.")
    print(f"\nInput the name(s) of the file(s) to stage {BLANK_HINT}")
    names = ask()

    if not names:
        return

    try:
        files = shlex.split(names, posix=not IS_WINDOWS)  # handles "quoted names"
    except ValueError as error:
        print(f"Couldn't read that input: {error}")
        pause()
        return

    if not succeeded(run(["git", "add", *files])):
        pause()
        return

    print("\nStaged. Current status:\n")
    run(["git", "status", "--short"])

    if confirm("Create a commit now?"):
        create_commit()
    else:
        pause()


def create_commit():
    """`git commit` with a message, then offer to push it straight away."""
    clear()
    print("Create a commit")

    staged = run(["git", "diff", "--cached", "--name-only"], capture=True)
    if staged and not staged.stdout.strip():
        print("\nNothing is staged. Stage some files first.")
        pause()
        return

    print(f"\nInput the commit message {BLANK_HINT}")
    message = ask()

    if not message:
        return

    if succeeded(run(["git", "commit", "-m", message])) and confirm("Push this commit now?"):
        push_to_remote(ask_first=False)  # they just said yes, so don't ask again
    else:
        pause()


def push_to_remote(ask_first=True):
    """`git push`, setting the upstream automatically on a branch's first push."""
    clear()
    print("Push to remote")

    branch = current_branch()
    if ask_first:
        target = f"'{branch}'" if branch else "your changes"
        if not confirm(f"Are you sure you would like to push {target}?"):
            return

    print("\nPushing!\n")

    # A brand-new branch has no upstream, and a plain `git push` would fail.
    upstream = run(
        ["git", "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"],
        capture=True,
    )

    if not succeeded(upstream) and branch:
        print(f"No upstream set for '{branch}', pushing with -u origin.\n")
        run(["git", "push", "-u", "origin", branch])
    else:
        run(["git", "push"])
    pause()


def branch_menu():
    """List, switch, create or delete branches."""
    while True:
        choice = show_menu("Branching", {
            "1": "View available branches",
            "2": "Switch branches",
            "3": "Create a branch",
            "4": "Delete a branch",
        })

        if choice is None:
            return

        clear()

        if choice == "1":
            print("Branches:\n")
            run(["git", "branch"])
            pause()
            continue

        # For switching and deleting, show the existing branches so the user
        # doesn't have to remember the exact name.
        if choice in ("2", "4"):
            print("Branches:\n")
            run(["git", "branch"])
            print()

        print(f"Enter the name of the branch {BLANK_HINT}")
        name = ask()
        if not name:
            continue

        if choice == "2":
            run(["git", "switch", name])
        elif choice == "3":
            run(["git", "switch", "-c", name])
        elif choice == "4":
            delete_branch(name)
        pause()


def delete_branch(name):
    """Delete a branch safely, offering a force delete only if git refuses."""
    if not confirm(f"Are you sure you would like to delete {name}?"):
        return

    result = run(["git", "branch", "-d", name], capture=True)
    if result is None:
        return

    print(result.stdout + result.stderr)

    # `-d` refuses to delete a branch with unmerged commits. Explain, then let
    # the user decide instead of leaving them at a dead end.
    if result.returncode != 0 and "not fully merged" in result.stderr:
        print("This branch has commits that haven't been merged. Force deleting")
        print("will permanently lose them.")
        if confirm(f"Force delete {name}?"):
            run(["git", "branch", "-D", name])


# =============================================================================
# [2] GitHub
# =============================================================================

def github_menu():
    """Create, clone and list repos using the GitHub CLI (`gh`)."""
    if not shutil.which("gh"):
        print("The GitHub CLI ('gh') isn't installed (or isn't on your PATH).")
        print("Get it from https://cli.github.com or run: winget install GitHub.cli")
        pause()
        return

    while True:
        choice = show_menu("Github", {
            "1": "Create a new repo",
            "2": "Clone a repo",
            "3": "List repos",
        })

        if choice is None:
            return

        clear()

        if choice == "1":
            run(["gh", "repo", "create"])  # gh walks the user through its own prompts
            pause()
        elif choice == "2":
            clone_repo()
        elif choice == "3":
            run(["gh", "repo", "list"])
            pause()


def clone_repo():
    """Clone a repo, with a hint if the name looks wrong."""
    print(f"Enter the name of the repo (e.g. owner/repo) {BLANK_HINT}")
    name = ask()

    if not name:
        return

    if "/" not in name and "://" not in name:
        print("\nThat doesn't look like owner/repo, so gh will assume it's one of")
        print("your own repositories.")

    run(["gh", "repo", "clone", name])
    pause()


# =============================================================================
# [3] Install programs
# =============================================================================

def install_menu():
    """Install programs with whichever package managers suit this system."""
    options = {"1": "pip"}
    if IS_WINDOWS:
        options["2"] = "winget"
    else:
        if shutil.which("apt"):
            options["3"] = "apt"
        if shutil.which("pacman"):
            options["4"] = "pacman"

    while True:
        choice = show_menu("Install Programs", options)

        if choice is None:
            return
        elif choice == "1":
            install_with_pip()
        elif choice == "2":
            use_winget()
        elif choice == "3":
            install_with_apt()
        elif choice == "4":
            install_with_pacman()


def prompt_for_name(title, label="program"):
    """Show a title and ask for a name. Returns '' if the user left it blank."""
    clear()
    print(f"{title}\n\nEnter the name of the {label} {BLANK_HINT}")
    return ask()


def install_with_pip():
    name = prompt_for_name("Pip", label="package")
    if name:
        # From a script this is the Python running QuickCode. Inside the .exe
        # there's no bundled pip, so it uses whichever Python is on PATH.
        python = python_command()
        if python is None:
            print("pip needs Python installed. Get it from https://python.org")
        else:
            run([*python, "-m", "pip", "install", name])
        pause()


def winget_install(name):
    """Install with winget. Treats 'Publisher.App' style names as exact IDs."""
    looks_like_id = "." in name and " " not in name
    if looks_like_id:
        run(["winget", "install", "--id", name, "--exact"])
    else:
        run(["winget", "install", name])


def use_winget():
    while True:
        choice = show_menu("Winget", {
            "1": "Search for a program",
            "2": "Install an application",
            "3": "Uninstall an application",
        })
        if choice is None:
            return

        print(f"\nEnter the name of the program {BLANK_HINT}")
        name = ask()
        if not name:
            continue

        if choice == "1":
            run(["winget", "search", name])

            # Searching is usually the first step to installing, so offer it now.
            if confirm("Install one of these now?"):
                print(f"\nEnter the name or ID of the program to install {BLANK_HINT}")
                print("TIP: the ID (e.g. Mozilla.Firefox) is the most precise.")
                picked = ask()
                if picked:
                    winget_install(picked)
        elif choice == "2":
            winget_install(name)
        elif choice == "3":
            run(["winget", "uninstall", name])

        pause()


def install_with_apt():
    name = prompt_for_name("APT (Debian)")
    if name:
        run(["sudo", "apt", "install", name])
        pause()


def install_with_pacman():
    name = prompt_for_name("Pacman (Arch)")
    if name:
        run(["sudo", "pacman", "-S", name])
        pause()


# =============================================================================
# [4] Make a QuickCode (a practice run of the menus)
# =============================================================================

def quickcode_tree():
    """A mini copy of the menus: {key: (label, submenu)}, submenu None = action.

    Only the structure is here, so choosing an action in the practice menu
    never runs anything. It mirrors the real menus (including the OS-specific
    install options), so keep it in sync if a menu changes.
    """
    install = {"1": ("pip", None)}
    if IS_WINDOWS:
        install["2"] = ("winget", {
            "1": ("Search for a program", None),
            "2": ("Install an application", None),
            "3": ("Uninstall an application", None),
        })
    else:
        if shutil.which("apt"):
            install["3"] = ("apt", None)
        if shutil.which("pacman"):
            install["4"] = ("pacman", None)

    return {
        "1": ("Version control", {
            "1": ("Stage files", None),
            "2": ("Create a commit", None),
            "3": ("Push an update", None),
            "4": ("Branch", {
                "1": ("View available branches", None),
                "2": ("Switch branches", None),
                "3": ("Create a branch", None),
                "4": ("Delete a branch", None),
            }),
        }),
        "2": ("Github", {
            "1": ("Create a new repo", None),
            "2": ("Clone a repo", None),
            "3": ("List repos", None),
        }),
        "3": ("Install Programs", install),
    }


def make_quickcode():
    """Practice run: click through a mini menu and get the code, run nothing."""
    pending.clear()  # a practice run is always driven by the user
    tree = quickcode_tree()
    path = []  # the keys chosen to reach the menu we're showing

    while True:
        # Walk down the tree to the menu for the current path.
        options, labels = tree, []
        for key in path:
            label, options = options[key]
            labels.append(label)

        title = "Make a QuickCode"
        if labels:
            title += ": " + " > ".join(labels)

        choice = show_menu(
            title,
            {key: label for key, (label, _) in options.items()},
            tip="Practice run: nothing is actually done, you just get the code.",
            allow_codes=False,
        )

        if choice is None:  # Back
            if not path:
                return
            path.pop()
            continue

        label, submenu = options[choice]
        if submenu is not None:
            path.append(choice)
            continue

        code = "".join(path) + choice
        clear()
        print(" > ".join(labels + [label]))
        print("\nNothing was run. Your QuickCode is:")
        print(f"\n    {code}")
        print(f"\nType it at any menu, or run it from a terminal: {COMMAND_NAME} {code}")
        print("It stops wherever something needs typing (a file name, a message...).")
        pause()


# =============================================================================
# Main loop
# =============================================================================

def code_from_command_line():
    """Return the QuickCode given on the command line (`qc 11`), or ''.

    Numbers can be joined or spaced: `qc 311` and `qc 3 1 1` are the same.
    Anything that isn't a number is rejected with a short usage message.
    """
    args = sys.argv[1:]
    if not args:
        return ""

    code = "".join(args)
    if not code.isdigit():
        print(f"'{' '.join(args)}' isn't a QuickCode. QuickCodes are numbers only.")
        print("Usage:  qc          open the menus")
        print("        qc <code>   repeat something, e.g. qc 11")
        raise ExitQuickCode
    return code


def main():
    ensure_on_path()
    pending.extend(code_from_command_line())  # played by the main menu below

    while True:
        choice = show_menu(
            "Welcome to QuickCode\n\nWhat would you like to do today?",
            {
                "1": "Version control",
                "2": "Github",
                "3": "Install Programs",
                "4": "Make a QuickCode",
            },
            tip=("TIP: type a QuickCode (e.g. 11) to jump straight to something. "
                 "Use [4] to make codes.\nType 'exit' (or press Ctrl+C) to exit."),
            back_label="Exit",
            accepts_code=True,
        )

        if choice is None:  # [0] on the main menu means leave QuickCode
            raise ExitQuickCode

        try:
            if choice == "1":
                version_control_menu()
            elif choice == "2":
                github_menu()
            elif choice == "3":
                install_menu()
            elif choice == "4":
                make_quickcode()
        except JumpToMainMenu:
            pass  # the code's digits are queued; the next main menu plays them


if __name__ == "__main__":
    try:
        main()
    except (ExitQuickCode, KeyboardInterrupt):
        pass
    print("\nExiting QuickCode...")
