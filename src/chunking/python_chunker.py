import re
from pathlib import Path

from ..models import MinimalSource


def recursive_chunking(
    data: str, max_chunk_size: int, sep: list[str], i: int = 0
) -> list[str]:
    if max_chunk_size <= 0:
        raise ValueError("max_chunk_size must be positive")

    if len(data) <= max_chunk_size:
        return [data] if data else []
    if i >= len(sep):
        return [
            data[start:start + max_chunk_size]
            for start in range(0, len(data), max_chunk_size)
        ]

    content = re.split(f"({sep[i]})", data)

    chunks = []

    for part in content:
        if not part:
            continue

        if len(part) > max_chunk_size:
            nested = recursive_chunking(part, max_chunk_size, sep, i + 1)
            chunks.extend(nested)
        else:
            chunks.append(part)

    return chunks


def merge_chunks(content: list[str], max_size: int) -> list[str]:
    if not content:
        return []

    final_content = []
    current_chunk = ""

    for part in content:
        if len(current_chunk) + len(part) <= max_size:
            current_chunk += part
        else:
            if current_chunk:
                final_content.append(current_chunk)

            current_chunk = part

    if current_chunk:
        final_content.append(current_chunk)

    return final_content


def add_meta_data(
    chunks: list[str], file_path: Path | str
) -> list[MinimalSource]:
    all_chunks = []
    start = 0
    for chunk in chunks:
        end = start + len(chunk) - 1
        all_chunks.append(
            MinimalSource(
                text=chunk,
                file_path=str(file_path),
                first_character_index=start,
                last_character_index=end,
            )
        )
        start = end + 1
    return all_chunks


def chunk_python_file(
    path: Path | str, max_chunk_size: int
) -> list[MinimalSource]:

    file_path = Path(path)
    if not file_path.exists():
        return []
    data = file_path.read_text(encoding="utf-8")
    separators_python = [
        r"\nclass\s+",
        r"\ndef\s+",
        r"\n\n",
        r"\n",
        r"\s+",
        "",
    ]
    chunks = recursive_chunking(data, max_chunk_size, separators_python)
    chunks = merge_chunks(chunks, max_chunk_size)
    return add_meta_data(chunks, file_path)
