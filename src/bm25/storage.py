from pathlib import Path
import json
from src.config import DOCUMENTS_PATH, INVERTED_INDEXED_PATH


class IndexStorage:
    def __init__(self):
        Path(DOCUMENTS_PATH).parent.mkdir(parents=True, exist_ok=True)
        Path(INVERTED_INDEXED_PATH).parent.mkdir(parents=True, exist_ok=True)

    def save_documents(self, documents):
        with open(DOCUMENTS_PATH, "w") as file:
            json.dump(documents, file, indent=4)

    def save_inverted_index(self, inverted_index):
        with open(INVERTED_INDEXED_PATH, "w") as file:
            json.dump(inverted_index, file, indent=4)

    def load_documents(self):
        with open(DOCUMENTS_PATH, "w") as file:
            documents = json.load(file)
        return documents

    def load_inverted_index(self):
        with open(INVERTED_INDEXED_PATH, "w") as file:
            inverted_index = json.load(file)
        return inverted_index

    def exists(self):
        """check if the files existes like document file and inveted file"""
        pass
