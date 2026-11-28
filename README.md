# QuickCode

A small menu-driven terminal tool for the things you do all the time: git, GitHub and installing programs. Pick options from numbered menus, or skip the menus entirely by typing a **QuickCode**, the numbers you'd press to get there, to do something instantly.

```
qc          # open the menus
qc 11       # jump straight to staging files
```

## Requirements

- Python 3.8 or newer (not needed to run the `.exe`, except for the pip install option)
- [git](https://git-scm.com) for version control
- [GitHub CLI (`gh`)](https://cli.github.com) for the GitHub menu (optional)
- A package manager for the install menu: pip (always), winget (Windows), apt or pacman (Linux, shown only if installed)

Missing tools are fine. QuickCode tells you what's missing instead of crashing.

## Setup

**Windows**

1. Run the script once:
   ```
   python quickcode.py
   ```
2. It creates a small launcher (`qc.cmd`) in `%LOCALAPPDATA%\QuickCode` and adds that folder to your user PATH.
3. Open a new terminal (restart your PC if `qc` still isn't found) and run:
   ```
   qc
   ```

The launcher points at `quickcode.py` and the Python you used. If you move the script or change Python, run it once from its new location and `qc` updates itself.

**Linux and macOS**

PATH setup is Windows-only for now. Run it with `python3 quickcode.py`, or add an alias:

```
alias qc='python3 /path/to/quickcode.py'
```

## Building an .exe

You can bundle QuickCode into a single Windows executable with [PyInstaller](https://pyinstaller.org):

```
pip install pyinstaller
pyinstaller --onefile --name qc quickcode.py
```

The result is `dist\qc.exe`. Keep the default console build (don't use `--noconsole`), since QuickCode runs in a terminal.

1. Put `qc.exe` somewhere permanent, such as `C:\Tools`.
2. Run it once. It adds its own folder to your user PATH.
3. Open a new terminal and run `qc`.

How the exe behaves:

- **Named `qc.exe`:** its folder goes on PATH directly, so there's no launcher.
- **Named anything else:** a `qc.cmd` launcher is created in `%LOCALAPPDATA%\QuickCode` that points at the exe, and that folder goes on PATH.
- **Moved the exe?** Run it once from its new location and the PATH entry or launcher is refreshed. The old PATH entry stays behind, so remove it from your environment variables if you care.
- **pip option:** the exe has no Python bundled, so it uses the `py` or `python` command from your PATH. Without Python installed it says so instead of failing.
- **Startup:** `--onefile` unpacks itself on each launch, so it starts a touch slower than `--onedir`. Both work.
- **Antivirus:** unsigned PyInstaller exes are sometimes flagged by antivirus software. If so, you may need to allow it.

## Using the menus

Run `qc` and pick a number. Every menu works the same way:

| Input | What it does |
| --- | --- |
| a number | Picks that option |
| `0`, `b` or `back` | Goes back one menu (on the main menu, exits) |
| blank (just Enter) | Cancels a prompt and returns to the menu |
| `exit` or Ctrl+C | Leaves QuickCode from anywhere |

Mistyped choices just show a message and ask again, so you never have to relaunch.

### Menu map

```
[1] Version control        (needs git and a git repository)
    [1] Stage files
    [2] Create a commit
    [3] Push an update
    [4] Branch
        [1] View available branches
        [2] Switch branches
        [3] Create a branch
        [4] Delete a branch
[2] Github                 (needs gh)
    [1] Create a new repo
    [2] Clone a repo
    [3] List repos
[3] Install Programs
    [1] pip
    [2] winget             (Windows)
        [1] Search for a program
        [2] Install an application
        [3] Uninstall an application
    [3] apt                (Linux, if installed)
    [4] pacman             (Linux, if installed)
[4] Make a QuickCode       (practice run of the menus, gives you a code)
[0] Exit
```

### Helpful follow-ups

QuickCode links related steps so you don't have to go back to the menu:

- **Stage → commit → push:** after staging it offers to commit, and after committing it offers to push (no second confirmation).
- **Push:** names the branch you're pushing, and on a new branch with no upstream it pushes with `-u origin <branch>` automatically.
- **Winget:** after a search it offers to install straight away. IDs like `Mozilla.Firefox` are installed with `--id --exact`.
- **Switch and delete branch:** show your branches first so you don't have to remember the name.
- **Delete branch:** if git refuses because the branch is unmerged, QuickCode explains why and offers a force delete after a warning.
- **Clone:** hints when the name doesn't look like `owner/repo`.

## QuickCodes

Every menu choice is a number, so the code for any action is just the numbers you'd press to reach it, joined together. For example, Version control (`1`) then Stage files (`1`) is `11`.

**Making a code:** pick **[4] Make a QuickCode** on the main menu. It's a mini version of the menus: click through to the action you want and QuickCode shows the code instead of doing it. Nothing is run, so it's safe to explore, and you can keep going to make more codes. Typing a code inside it isn't accepted, since it's only for making them.

**Using a code:**

- **From a terminal:** `qc 11`, or spaced as `qc 1 1`
- **From any menu:** type `11` and press Enter

QuickCode presses the numbers for you, one at a time, and **stops as soon as something needs typing** (a file name, a commit message, a yes/no). You carry on normally from there.

| Code | Where it takes you |
| --- | --- |
| `11` | Version control → Stage files (then asks for file names) |
| `12` | Version control → Create a commit |
| `13` | Version control → Push an update |
| `141` | Version control → Branch → View available branches |
| `22` | Github → Clone a repo |
| `31` | Install Programs → pip |
| `321` | Install Programs → winget → Search (Windows) |

Good to know:

- Nothing is saved. A code is just the menu numbers, so it works forever without any setup.
- A code is the menus you pick, not how far a flow goes, so stage → commit → push is `11`.
- The practice menu only offers options that exist on your system. On Windows, winget is `2` under Install Programs. On Linux, apt is `3` and pacman is `4`, so codes aren't portable between systems.
- A wrong digit stops the replay and shows "That's not a valid option, try again." at that menu.
- `qc hello` (anything that isn't a number) prints a short usage message.

## Notes

- **Not in a git repository?** Opening Version control in such a folder shows a message and closes QuickCode. Github and Install Programs work from any folder, so you can still clone from anywhere.
- **Missing programs:** if `git`, `gh`, `winget` or `sudo` can't be found you get a readable message instead of an error.
- **Staging** accepts several files separated by spaces, or `.` for everything.
- **Commits** need something staged and a non-empty message.
- **pip installs** go into the Python that's running QuickCode.

## Troubleshooting

**`qc` isn't recognised after setup:** open a brand-new terminal, or restart your PC. PATH changes don't reach terminals that were already open.

**`qc` points at the wrong script or exe:** run QuickCode once from its current location (`python quickcode.py`, or the `.exe`). It rewrites the launcher.

**"That's not a valid option" when using a code:** the numbers may not match your system's menus (see the note above), or the code includes a digit for a menu that doesn't exist yet in this folder or on this OS.
