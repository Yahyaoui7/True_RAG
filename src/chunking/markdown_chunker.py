from pathlib import Path
import re

# from langchain_text_splitters import Language, RecursiveCharacterTextSplitter

# from src.models import MinimalSource
# from src.config import MAX_CHUNK_SIZE


# def chunk_python_file(
#     file_path: Path, max_chunk_size: int = MAX_CHUNK_SIZE
# ) -> list[MinimalSource]:
#     """Split .py file using LangChain RecursiveCharacterTextSplitter (Python).

#     Preserves character indices via add_start_index=True.
#     Enforces len(text) <= max_chunk_size and file_path as str.
#     """
#     file_path = Path(file_path)
#     file_path_str = str(file_path)

#     try:
#         content = file_path.read_text(encoding="utf-8", errors="ignore")
#     except (OSError, UnicodeError):
#         return []

#     if not content.strip():
#         return []

#     splitter = RecursiveCharacterTextSplitter.from_language(
#         language=Language.PYTHON,
#         chunk_size=max_chunk_size,
#         chunk_overlap=0,
#         add_start_index=True,
#     )

#     documents = splitter.create_documents([content])
#     chunks: list[MinimalSource] = []
#     for doc in documents:
#         text: str = doc.page_content
#         if not text.strip():
#             continue
#         # add_start_index puts char offset in metadata
#         start: int = doc.metadata["start_index"]

#         end = start + len(text)
#         if content[start:end] != text:
#             found = content.find(text, start)
#             if found != -1:
#                 start = found
#                 end = start + len(text)
#         chunks.append(
#             MinimalSource(
#                 text=text,
#                 file_path=file_path_str,
#                 first_character_index=start,
#                 last_character_index=end,
#             )
#         )
#     return chunks


# def recursive_chunking(data, max_chunk_size: int, sep, i=0):

#     if i < len(sep):
#         print(sep[i])
#         content = re.split(sep[i], data)
#     else:
#         return []
#     final_content = []
#     for i, con in enumerate(content, i + 1):
#         if len(con) > max_chunk_size:
#             nested_content = recursive_chunking(
#                 con, max_chunk_size, sep, i + 1
#             )
#             if len(nested_content) != 0:
#                 final_content.extend(nested_content)
#         final_content.append(con)
#     return final_content


# import re


# def recursive_chunking(data, max_chunk_size: int, sep, i=0):

#     # 1. Fallback: all separators have been exhausted
#     if i >= len(sep):
#         final_content = []

#         for start in range(0, len(data), max_chunk_size):
#             chunk = data[start : start + max_chunk_size]
#             final_content.append(chunk)
#         return final_content
#     content = re.split(sep[i], data)
#     final_content = []

#     for con in content:

#         if len(con) > max_chunk_size:
#             nested_content = recursive_chunking(
#                 con, max_chunk_size, sep, i + 1
#             )
#             final_content.extend(nested_content)

#         elif len(con) != 0:
#             final_content.append(con)

#     return final_content


# def merge_chunks(content, max_size):
#     if not content:
#         return []

#     final_content = []
#     current_chunk = content[0]

#     for con in content[1:]:
#         if len(current_chunk) + len(con) <= max_size:
#             current_chunk += con
#         else:
#             final_content.append(current_chunk)
#             current_chunk = con

#     final_content.append(current_chunk)

#     return final_content


# if __name__ == "__main__":
#     test_path = Path("test.md")
#     mark = [
#         r"# ",
#         r"## ",
#         r"### ",
#         r"#### ",
#         r"##### ",
#         r"###### ",
#         r"\n\n",
#         r"\n",
#         r"[.?!]",
#     ]

#     try:
#         data = test_path.read_text(encoding="utf-8", errors="ignore")
#     except (OSError, UnicodeError):
#         print("hhdghsdgf")
#     if test_path.exists():
#         data = recursive_chunking(data, 10, mark)
#         data = merge_chunks(data, 10)
#         for i, da in enumerate(data):
#             print(da)
#             print("\n--------\n")
#     else:
#         print("file path is file")


import re
from pathlib import Path
from pydantic import BaseModel, Field
from uuid import UUID, uuid4


class MinimalSource(BaseModel):
    id: UUID | str = Field(default_factory=uuid4)
    text: str = Field(default="")
    file_path: str
    first_character_index: int
    last_character_index: int


def printer(chunks):
    for i, chunk in enumerate(chunks):
        print(f"\n--- Chunk {i + 1} ({len(chunk.text)} chars) ---")
        print(chunk.first_character_index)
        print(chunk.last_character_index)
        print(chunk.text)


def recursive_chunking(data: str, max_chunk_size: int, sep, i=0):
    if max_chunk_size <= 0:
        raise ValueError("max_chunk_size must be positive")

    if len(data) <= max_chunk_size:
        return [data] if data else []
    if i >= len(sep):
        return [
            data[start : start + max_chunk_size]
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


def merge_chunks(content, max_size):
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


def add_meta_data(chunks, file_path):
    all_chunks = []
    start = 0
    for chunk in chunks:
        end = start + len(chunk)
        all_chunks.append(
            MinimalSource(
                text=chunk,
                file_path=str(file_path),
                first_character_index=start,
                last_character_index=end,
            )
        )
        start = end
    return all_chunks


if __name__ == "__main__":
    test_path = Path("test.md")

    separators_markdown = [
        r"###### ",
        r"##### ",
        r"#### ",
        r"### ",
        r"## ",
        r"# ",
        r"\n\n",
        r"\n",
        r"[.?!]",
        r"\s+",
    ]

    separators_text = [
        r"\n\n",
        r"\n",
        r"[.?!]",
        r"\s+",
    ]

    separators_python = [
        r"\nclass\s+",
        r"\ndef\s+",
        r"\n\n",
        r"\n",
        r"\s+",
        "",
    ]

    data = test_path.read_text(encoding="utf-8")

    chunks = recursive_chunking(data, 20, separators_markdown)
    chunks = merge_chunks(chunks, 20)

    # Verify that no text was lost
    print("Original text preserved:", "".join(chunks) == data)
    data = add_meta_data(chunks, test_path, 20)
    printer(data)
    # printer(chunks)
