from pathlib import Path


from ..models import MinimalSource


def chunk_markdown(data, max_chunk_size, path_file):
    content = []

    for start in range(0, len(data), max_chunk_size):
        end = min(start + max_chunk_size, len(data))

        content.append(
            MinimalSource(
                text=data[start:end],
                file_path=str(path_file),
                first_character_index=start,
                last_character_index=end,
            )
        )

    return content


def chunk_markdown_file(path, max_chunk_size):
    file_path = Path(path)
    if not file_path.exists():
        return []
    data = file_path.read_text(encoding="utf-8")
    return chunk_markdown(data, max_chunk_size, path)


if __name__ == "__main__":

    def printer(chunks):
        for i, chunk in enumerate(chunks):
            print(f"\n--- Chunk {i + 1} ({len(chunk.text)} chars) ---")
            print(chunk.first_character_index)
            print(chunk.last_character_index)
            print(chunk.text)

    test_file = Path("src/chunking/test.md")
    data = test_file.read_text()
    content = chunk_markdown_file(test_file, 20)
    printer(content)
