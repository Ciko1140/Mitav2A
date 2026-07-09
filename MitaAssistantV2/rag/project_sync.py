from pathlib import Path
import shutil


PROJECT_ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_PROJECT_DIR = PROJECT_ROOT / "knowledge" / "project"


ALLOWED_EXTENSIONS = {
    ".py",
    ".txt",
    ".md",
    ".json",
    ".cpp",
    ".c",
    ".h",
    ".hpp",
    ".java"
}


IGNORED_DIRS = {
    "__pycache__",
    ".git",
    ".venv",
    "venv",
    "env",
    "knowledge",
    "memory",
    "avatars",
    ".idea",
    ".vscode"
}


IGNORED_FILES = {
    "chat_history.json",
    "temp_input.wav"
}


def should_sync_file(file_path):
    if not file_path.is_file():
        return False

    if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return False

    if file_path.name in IGNORED_FILES:
        return False
    
    if file_path.name.startswith("main_backup"):
        return False
    
    if "backup" in file_path.name.lower():
        return False
    relative_parts = file_path.relative_to(PROJECT_ROOT).parts

    for part in relative_parts:
        if part in IGNORED_DIRS:
            return False

    return True


def list_project_files():
    files = []

    for file_path in PROJECT_ROOT.rglob("*"):
        if should_sync_file(file_path):
            files.append(file_path)

    return sorted(files)


def sync_project_to_knowledge():
    if KNOWLEDGE_PROJECT_DIR.exists():
        shutil.rmtree(KNOWLEDGE_PROJECT_DIR)

    KNOWLEDGE_PROJECT_DIR.mkdir(parents=True, exist_ok=True)

    copied_files = []

    for source_path in list_project_files():
        relative_path = source_path.relative_to(PROJECT_ROOT)
        target_path = KNOWLEDGE_PROJECT_DIR / relative_path

        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, target_path)

        copied_files.append(str(relative_path))

    if not copied_files:
        return "Tidak ada file proyek yang bisa di-sync ke knowledge/project."

    preview = copied_files[:20]
    more_count = len(copied_files) - len(preview)

    lines = [
        f"Sync project selesai, ciko.",
        f"Total file disalin: {len(copied_files)}",
        f"Target folder: knowledge/project",
        "",
        "File yang disalin:"
    ]

    for file_name in preview:
        lines.append(f"- {file_name}")

    if more_count > 0:
        lines.append(f"- ... dan {more_count} file lainnya")

    return "\n".join(lines)
