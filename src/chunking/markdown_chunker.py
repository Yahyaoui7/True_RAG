from __future__ import annotations

from pathlib import Path

from src.chunking import read_source_text, validate_chunks
from src.models import MinimalSource


def chunk_markdown(
    data: str,
    max_chunk_size: int,
    path_file: Path | str,
) -> list[MinimalSource]:
    """Split Markdown text into fixed-size character chunks."""
    if max_chunk_size <= 0:
        raise ValueError("max_chunk_size must be positive")
    if not data:
        return []

    path_str = str(path_file)
    content: list[MinimalSource] = []
    for start in range(0, len(data), max_chunk_size):
        end = min(start + max_chunk_size, len(data))
        content.append(
            MinimalSource(
                text=data[start:end],
                file_path=path_str,
                first_character_index=start,
                last_character_index=end,
            )
        )

    validate_chunks(data, content, max_chunk_size)
    return content


def chunk_markdown_file(
    path: Path | str,
    max_chunk_size: int,
) -> list[MinimalSource]:
    """Read and chunk a Markdown file into MinimalSource objects."""
    data = read_source_text(path)
    if data is None:
        return []
    return chunk_markdown(data, max_chunk_size, path)
