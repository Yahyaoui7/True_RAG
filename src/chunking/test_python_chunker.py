from pathlib import Path

from python_chunker import (
    recursive_chunking,
    merge_chunks,
    add_meta_data,
)

SEPARATORS = [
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


def chunk_text(text, max_size=20):
    chunks = recursive_chunking(text, max_size, SEPARATORS)
    return merge_chunks(chunks, max_size)


def test_empty_text():
    assert chunk_text("") == []


def test_small_text():
    text = "Hello world"
    assert chunk_text(text) == [text]


def test_maximum_size():
    text = "Python is a programming language."
    chunks = chunk_text(text, 10)

    assert all(len(chunk) <= 10 for chunk in chunks)


def test_no_separators():
    text = "A" * 100
    chunks = chunk_text(text, 20)

    assert all(len(chunk) <= 20 for chunk in chunks)


def test_text_preservation():
    text = "Python is great.\n\nIt is powerful."
    chunks = chunk_text(text)

    assert "".join(chunks) == text


def test_markdown_headings():
    text = "# Python\n\n## Variables\n\nPython variables store values."
    chunks = chunk_text(text)

    assert "".join(chunks) == text
    assert any("# Python" in chunk for chunk in chunks)
    assert any("## Variables" in chunk for chunk in chunks)


def test_character_offsets():
    text = "Hello World! Python programming."
    chunks = chunk_text(text, 10)

    sources = add_meta_data(chunks, Path("test.md"), 10)

    assert "".join(source.text for source in sources) == text

    for source in sources:
        assert (
            text[source.first_character_index : source.last_character_index]
            == source.text
        )


def test_offsets_are_continuous():
    text = "Python is a programming language."
    chunks = chunk_text(text, 10)

    sources = add_meta_data(chunks, Path("test.md"), 10)

    for previous, current in zip(sources, sources[1:]):
        assert previous.last_character_index == current.first_character_index


if __name__ == "__main__":
    test_empty_text()
    test_small_text()

    print("All tests passed!")
