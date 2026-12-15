from __future__ import annotations

import ast
import re
from pathlib import Path

from src.chunking.base import (
    build_sources,
    merge_parts,
    read_source_text,
    split_with_separators,
    validate_chunks,
)
from src.models import MinimalSource

PYTHON_SEPARATORS: list[str] = [
    r"(?=\n(?:async\s+)?def\s+)",
    r"(?=\nclass\s+)",
    r"(?<=\n\n)",
    r"(?<=\n)",
    r"(?<=\s)",
]


def _line_offsets(data: str) -> list[int]:
    """Return character offsets where each 1-based line begins."""
    offsets = [0]
    for match in re.finditer(r"\r\n|\r|\n", data):
        offsets.append(match.end())
    if offsets[-1] != len(data):
        offsets.append(len(data))
    return offsets


def _node_span(
    node: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef,
    line_starts: list[int],
) -> tuple[int, int]:
    """Return character (start, end) offsets including decorators."""
    start_line = min(
        [node.lineno] + [dec.lineno for dec in node.decorator_list]
    )
    end_line = node.end_lineno or node.lineno
    max_idx = len(line_starts) - 1
    start = line_starts[max(0, min(start_line - 1, max_idx))]
    end = line_starts[max(0, min(end_line, max_idx))]
    return start, end


def _split_ast_nodes(
    data: str,
    nodes: list[ast.stmt],
    range_start: int,
    range_end: int,
    line_starts: list[int],
    max_chunk_size: int,
) -> list[str]:
    """Split a Python AST body into size-bounded contiguous pieces."""
    pieces: list[str] = []
    cursor = range_start

    for node in nodes:
        if not isinstance(
            node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            continue

        n_start, n_end = _node_span(node, line_starts)
        n_start = max(cursor, min(n_start, range_end))
        n_end = max(n_start, min(n_end, range_end))

        if n_start > cursor:
            pieces.extend(
                split_with_separators(
                    data[cursor:n_start], max_chunk_size, PYTHON_SEPARATORS
                )
            )

        if n_end - n_start <= max_chunk_size:
            if n_end > n_start:
                pieces.append(data[n_start:n_end])
        elif isinstance(node, ast.ClassDef):
            pieces.extend(
                _split_ast_nodes(
                    data,
                    node.body,
                    n_start,
                    n_end,
                    line_starts,
                    max_chunk_size,
                )
            )
        else:
            pieces.extend(
                split_with_separators(
                    data[n_start:n_end], max_chunk_size, PYTHON_SEPARATORS
                )
            )

        cursor = n_end

    if cursor < range_end:
        pieces.extend(
            split_with_separators(
                data[cursor:range_end], max_chunk_size, PYTHON_SEPARATORS
            )
        )

    return pieces


def chunk_python(
    data: str,
    max_chunk_size: int,
    file_path: Path | str,
) -> list[MinimalSource]:
    """Split Python source text using AST boundaries and fallback splitting."""
    if max_chunk_size <= 0:
        raise ValueError("max_chunk_size must be positive")
    if not data:
        return []

    try:
        tree = ast.parse(data)
        line_starts = _line_offsets(data)
        pieces = _split_ast_nodes(
            data, tree.body, 0, len(data), line_starts, max_chunk_size
        )
    except SyntaxError:
        pieces = split_with_separators(
            data, max_chunk_size, PYTHON_SEPARATORS
        )

    merged = merge_parts(pieces, max_chunk_size)
    sources = build_sources(merged, file_path)
    validate_chunks(data, sources, max_chunk_size)
    return sources


def chunk_python_file(
    path: Path | str,
    max_chunk_size: int,
) -> list[MinimalSource]:
    """Read and chunk a Python file into MinimalSource objects."""
    data = read_source_text(path)
    if data is None:
        return []
    return chunk_python(data, max_chunk_size, path)
