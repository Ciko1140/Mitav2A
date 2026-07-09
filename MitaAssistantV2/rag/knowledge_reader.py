from pathlib import Path
import re
import ast
import hashlib

from config import KNOWLEDGE_PATH, MAX_KNOWLEDGE_CHARS


SUPPORTED_EXTENSIONS = {
    ".txt",
    ".md",
    ".py",
    ".json",
    ".cpp",
    ".c",
    ".h",
    ".hpp",
    ".java"
}


def ensure_knowledge_folder():
    path = Path(KNOWLEDGE_PATH)
    path.mkdir(parents=True, exist_ok=True)
    return path


def list_knowledge_files():
    folder = ensure_knowledge_folder()

    files = []

    for file_path in folder.rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append(file_path)

    return sorted(files)


def read_file_safely(file_path):
    try:
        return Path(file_path).read_text(encoding="utf-8-sig", errors="ignore")
    except Exception:
        return ""


def read_knowledge_file(file_name, max_chars=None):
    folder = ensure_knowledge_folder()
    max_chars = max_chars or MAX_KNOWLEDGE_CHARS

    file_name = file_name.strip().lower()

    for file_path in list_knowledge_files():
        relative_name = str(file_path.relative_to(folder)).lower()

        if file_path.name.lower() == file_name or relative_name == file_name:
            text = read_file_safely(file_path)

            if len(text) > max_chars:
                text = text[:max_chars] + "\n\n[Catatan: isi file dipotong karena terlalu panjang.]"

            return f"Sumber: {file_path.relative_to(folder)}\n\n{text}"

    return ""


def split_text_into_chunks(text, chunk_size=1200, overlap=200):
    text = text.strip()

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        start = end - overlap

        if start < 0:
            start = 0

        if start >= len(text):
            break

    return chunks


def split_python_code_into_chunks(text):
    lines = text.splitlines()

    try:
        tree = ast.parse(text)
    except SyntaxError:
        return split_text_into_chunks(text)

    symbols = []

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            start_line = node.lineno
            end_line = getattr(node, "end_lineno", None) or node.lineno

            if getattr(node, "decorator_list", None):
                decorator_lines = [decorator.lineno for decorator in node.decorator_list]
                start_line = min([start_line] + decorator_lines)

            kind = "class" if isinstance(node, ast.ClassDef) else "function"

            symbols.append({
                "name": node.name,
                "kind": kind,
                "start": start_line,
                "end": end_line
            })

    if not symbols:
        return split_text_into_chunks(text)

    chunks = []

    first_start = symbols[0]["start"]
    header = "\n".join(lines[:first_start - 1]).strip()

    if header:
        chunks.append("[Python module imports/global setup]\n" + header)

    last_end = 0

    for symbol in symbols:
        start = symbol["start"]
        end = symbol["end"]

        block = "\n".join(lines[start - 1:end]).strip()

        if block:
            chunks.append(
                f"[Python {symbol['kind']}: {symbol['name']}]\n"
                f"{block}"
            )

        last_end = max(last_end, end)

    tail = "\n".join(lines[last_end:]).strip()

    if tail:
        chunks.append("[Python module trailing code]\n" + tail)

    return chunks


def split_file_into_chunks(file_path, text):
    suffix = Path(file_path).suffix.lower()

    if suffix == ".py":
        return split_python_code_into_chunks(text)

    return split_text_into_chunks(text)


def normalize_words(text):
    text = text.lower()
    text = text.replace("_", " ")
    text = re.sub(r"[^a-zA-Z0-9?????????????????\s]", " ", text)
    words = text.split()

    stopwords = {
        "yang", "dan", "di", "ke", "dari", "ini", "itu", "untuk", "dengan",
        "atau", "apa", "bagaimana", "kenapa", "kok", "ya", "dong", "lah",
        "the", "a", "an", "is", "are", "to", "of", "in", "on", "for"
    }

    return [word for word in words if word not in stopwords and len(word) >= 2]


def make_chunk_signature(chunk):
    clean = chunk.lower()
    clean = re.sub(r"\s+", " ", clean).strip()
    return hashlib.md5(clean.encode("utf-8", errors="ignore")).hexdigest()


def score_chunk(query_words, chunk):
    chunk_words = normalize_words(chunk)
    chunk_text = chunk.lower().replace("_", " ")
    score = 0

    for query_word in query_words:
        score += chunk_words.count(query_word) * 3

    query_phrase = " ".join(query_words)

    if len(query_words) >= 2 and query_phrase in chunk_text:
        score += 20

    return score


def source_priority(source_name):
    source_name = source_name.replace("\\", "/").lower()

    if "project_summary" in source_name:
        return 5

    if source_name.startswith("project/"):
        return 3

    return 0


def get_relevant_knowledge(query, max_chars=None, top_k=4):
    max_chars = max_chars or MAX_KNOWLEDGE_CHARS
    query_words = normalize_words(query)

    if not query_words:
        return ""

    scored_chunks = []
    folder = ensure_knowledge_folder()

    for file_path in list_knowledge_files():
        text = read_file_safely(file_path)

        if not text.strip():
            continue

        chunks = split_file_into_chunks(file_path, text)
        source = str(file_path.relative_to(folder))
        source_name = source.lower()

        for chunk in chunks:
            score = score_chunk(query_words, chunk)

            source_words = normalize_words(
                source_name.replace("_", " ").replace(".", " ").replace("-", " ")
            )

            for word in query_words:
                if word in source_words:
                    score += 8

            score += source_priority(source_name)

            if score > 0:
                scored_chunks.append({
                    "score": score,
                    "source": source,
                    "content": chunk,
                    "signature": make_chunk_signature(chunk)
                })

    if not scored_chunks:
        return ""

    scored_chunks.sort(key=lambda item: item["score"], reverse=True)

    selected = []
    source_count = {}
    used_signatures = set()

    for item in scored_chunks:
        source = item["source"]
        signature = item["signature"]

        if signature in used_signatures:
            continue

        current_count = source_count.get(source, 0)

        if current_count >= 2:
            continue

        selected.append(item)
        used_signatures.add(signature)
        source_count[source] = current_count + 1

        if len(selected) >= top_k:
            break

    result_parts = []
    total_chars = 0

    for item in selected:
        part = (
            f"[Sumber: {item['source']}]\n"
            f"{item['content']}"
        )

        if total_chars + len(part) > max_chars:
            break

        result_parts.append(part)
        total_chars += len(part)

    return "\n\n---\n\n".join(result_parts)
