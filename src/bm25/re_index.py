
from pathlib import Path
import json
from src.bm25.tokenizer import Tokenizer
from config import DOCUMENTS_PATH, INVERTED_INDEXED_PATH



class Indexing_System:
    def __init__(self, chunks):
        self.tokenizer = Tokenizer(chunks)
        Path(DOCUMENTS_PATH).parent.mkdir(parents=True, exist_ok=True)
        Path(INVERTED_INDEXED_PATH).parent.mkdir(parents=True, exist_ok=True)

    def save_inverted_index(
        inverted_index: dict[str, dict[str, float]],
    ) -> None:


    def save_documents(self) -> None:
        documents = self.tokenizer.tokenozer_documents()
        with open(DOCUMENTS_PATH, "w") as file:
            json.dump(documents, file, indent=4)























if __name__ == "__main__":

    import json
    from pathlib import Path
    from uuid import uuid4

    def test_save_documents():

        # 1. Create test chunks
        chunks = [
            MinimalSource(
                id=uuid4(),
                text="Python is a programming language",
                file_path="docs/python.md",
                first_character_index=0,
                last_character_index=34,
            ),
            MinimalSource(
                id=uuid4(),
                text="C is a low-level programming language",
                file_path="docs/c.md",
                first_character_index=0,
                last_character_index=38,
            ),
        ]

        # 2. Create your indexing system
        indexing = Indexing_System(chunks)

        # 3. Call your actual method
        indexing.save_documents()

        # 4. Read the generated JSON file
        with open(DOCUMENTS_PATH, "r") as file:
            saved_documents = json.load(file)

        # 5. Check the results
        assert len(saved_documents) == 2

        for chunk in chunks:
            chunk_id = str(chunk.id)

            assert chunk_id in saved_documents
            assert saved_documents[chunk_id]["text"] == chunk.text
            assert saved_documents[chunk_id]["file_path"] == chunk.file_path

        print("PASS: save_documents()")

    test_save_documents()
    print("All tests passed!")
