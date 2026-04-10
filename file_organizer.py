"""
╔══════════════════════════════════════════════════════════════════╗
║                  📁 FILE ORGANIZER - v1.0                       ║
║      Automatically sorts files by type into named folders       ║
╚══════════════════════════════════════════════════════════════════╝

Uses only Python standard libraries: os, shutil, pathlib
"""

import os
import shutil
from pathlib import Path


# ──────────────────────────────────────────────────────────────────
# CONFIGURATION: Map folder names → file extensions
# Add or modify entries here to customize organization rules.
# ──────────────────────────────────────────────────────────────────
FOLDER_RULES = {
    "Images":     {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg",
                   ".webp", ".tiff", ".ico", ".heic"},
    "Videos":     {".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv",
                   ".webm", ".m4v", ".3gp"},
    "Audio":      {".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a",
                   ".wma", ".aiff"},
    "Documents":  {".pdf", ".docx", ".doc", ".txt", ".rtf", ".odt",
                   ".md", ".tex", ".pages"},
    "Spreadsheets": {".xlsx", ".xls", ".csv", ".ods", ".numbers"},
    "Presentations": {".pptx", ".ppt", ".odp", ".key"},
    "Archives":   {".zip", ".tar", ".gz", ".rar", ".7z", ".bz2",
                   ".xz", ".iso"},
    "Code":       {".py", ".js", ".ts", ".html", ".css", ".java",
                   ".c", ".cpp", ".cs", ".go", ".rb", ".php",
                   ".swift", ".kt", ".sh", ".json", ".xml", ".yaml",
                   ".yml", ".sql", ".r"},
    "Executables": {".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm",
                    ".apk"},
    "Fonts":      {".ttf", ".otf", ".woff", ".woff2", ".eot"},
}

# Files that match none of the above go here
OTHERS_FOLDER = "Others"


# ──────────────────────────────────────────────────────────────────
# HELPER FUNCTIONS
# ──────────────────────────────────────────────────────────────────

def get_destination_folder(extension: str) -> str:
    """
    Look up which folder a file extension belongs to.
    Returns the folder name, or 'Others' if not found.
    """
    ext_lower = extension.lower()
    for folder_name, extensions in FOLDER_RULES.items():
        if ext_lower in extensions:
            return folder_name
    return OTHERS_FOLDER


def resolve_duplicate(destination: Path) -> Path:
    """
    If a file already exists at 'destination', append a number
    to the stem until a free name is found.

    Example: 'photo.jpg' → 'photo_2.jpg' → 'photo_3.jpg' ...
    """
    if not destination.exists():
        return destination  # No conflict — use as-is

    stem = destination.stem
    suffix = destination.suffix
    parent = destination.parent
    counter = 2

    while True:
        new_name = parent / f"{stem}_{counter}{suffix}"
        if not new_name.exists():
            return new_name
        counter += 1


def collect_files(directory: Path, recursive: bool) -> list[Path]:
    """
    Return a flat list of all files inside 'directory'.
    If recursive=True, walks all subdirectories too.
    Only files are returned — folders are ignored.
    """
    if recursive:
        # rglob("*") yields every item under the tree
        return [p for p in directory.rglob("*") if p.is_file()]
    else:
        # iterdir() yields only the immediate children
        return [p for p in directory.iterdir() if p.is_file()]


def print_separator(char: str = "─", width: int = 60) -> None:
    """Print a visual separator line."""
    print(char * width)


# ──────────────────────────────────────────────────────────────────
# CORE ORGANIZER FUNCTION
# ──────────────────────────────────────────────────────────────────

def organize_files(target_dir: Path, recursive: bool = False) -> None:
    """
    Main logic:
      1. Collect all files in the target directory.
      2. Determine the correct subfolder for each file.
      3. Create the subfolder if it doesn't exist.
      4. Move the file, resolving any name collisions.
      5. Print a summary when done.
    """

    # Gather all files to process
    all_files = collect_files(target_dir, recursive)

    if not all_files:
        print("\n⚠️  No files found in the selected directory.")
        return

    print(f"\n📂 Found {len(all_files)} file(s) to organize...\n")
    print_separator()

    # Track results for the summary
    moved_count = 0
    skipped_count = 0
    error_count = 0
    summary: dict[str, list[str]] = {}   # folder → list of filenames moved

    for file_path in all_files:

        # ── Skip files that are already inside one of our named folders ──
        # (prevents double-moving on re-runs or in recursive mode)
        relative_parts = file_path.relative_to(target_dir).parts
        if len(relative_parts) > 1:
            parent_folder = relative_parts[0]
            managed_folders = set(FOLDER_RULES.keys()) | {OTHERS_FOLDER}
            if parent_folder in managed_folders:
                print(f"  ⏭  Skipping (already organized): {file_path.name}")
                skipped_count += 1
                continue

        # ── Determine destination folder based on extension ──
        extension = file_path.suffix           # e.g. ".jpg"
        folder_name = get_destination_folder(extension)

        dest_folder = target_dir / folder_name  # e.g. ~/Downloads/Images

        # ── Create the folder if it doesn't exist yet ──
        dest_folder.mkdir(parents=True, exist_ok=True)

        # ── Build the full destination path and resolve duplicates ──
        dest_path = resolve_duplicate(dest_folder / file_path.name)

        # ── Move the file ──
        try:
            shutil.move(str(file_path), str(dest_path))

            # Record in summary
            summary.setdefault(folder_name, []).append(dest_path.name)
            moved_count += 1

            # Visual indicator — rename notice if name changed
            renamed = dest_path.name != file_path.name
            tag = f"→ renamed to '{dest_path.name}'" if renamed else ""
            print(f"  ✅ {file_path.name}  →  {folder_name}/  {tag}")

        except PermissionError:
            print(f"  ❌ Permission denied: {file_path.name}")
            error_count += 1
        except Exception as exc:
            print(f"  ❌ Error moving '{file_path.name}': {exc}")
            error_count += 1

    # ── Print Summary ─────────────────────────────────────────────
    print_separator()
    print("\n📊  SUMMARY\n")
    print_separator("─", 40)

    if summary:
        for folder, files in sorted(summary.items()):
            print(f"  📁 {folder}/  ({len(files)} file(s))")
            for fname in files:
                print(f"       • {fname}")
        print()

    print(f"  ✅ Moved   : {moved_count}")
    print(f"  ⏭  Skipped : {skipped_count}")
    print(f"  ❌ Errors  : {error_count}")
    print_separator()


# ──────────────────────────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────────────────────────

def main() -> None:
    print("╔══════════════════════════════════════════════╗")
    print("║          📁  FILE ORGANIZER  v1.0            ║")
    print("╚══════════════════════════════════════════════╝\n")

    # ── Step 1: Ask user for a directory path ──
    raw_input = input("📂 Enter the full path of the directory to organize:\n> ").strip()

    # Remove surrounding quotes (common when dragging folders into terminal)
    raw_input = raw_input.strip("'\"")

    target_dir = Path(raw_input).expanduser().resolve()

    # ── Step 2: Validate the path ──
    if not target_dir.exists():
        print(f"\n❌ Error: Path does not exist → {target_dir}")
        return

    if not target_dir.is_dir():
        print(f"\n❌ Error: Path is not a directory → {target_dir}")
        return

    if not os.access(target_dir, os.R_OK | os.W_OK):
        print(f"\n❌ Error: No read/write permission for → {target_dir}")
        return

    print(f"\n✅ Directory confirmed: {target_dir}")

    # ── Step 3: Ask about recursive mode ──
    recursive_input = input("\n🔁 Organize files in subdirectories too? (yes/no) [no]: ").strip().lower()
    recursive = recursive_input in {"yes", "y"}

    if recursive:
        print("   Mode: Recursive (subdirectories included)")
    else:
        print("   Mode: Top-level files only")

    # ── Step 4: Confirm before proceeding ──
    confirm = input(f"\n⚠️  This will move files inside:\n   {target_dir}\nProceed? (yes/no): ").strip().lower()
    if confirm not in {"yes", "y"}:
        print("\n🚫 Operation cancelled.")
        return

    # ── Step 5: Run the organizer ──
    organize_files(target_dir, recursive=recursive)

    print("\n🎉 Done! Your files have been organized.\n")


if __name__ == "__main__":
    main()
