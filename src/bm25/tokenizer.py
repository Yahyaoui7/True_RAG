from src.models import MinimalSource
from src.config import STOP_WORDS


class Tokenizer:
    def __init__(self, chunks: list[MinimalSource]):
        self.chunks = chunks
        self.chunks_after_token = self.tokenize_chunks()

    def tokenize(self, text: str) -> list[str]:
        return text.lower().split()

    def remove_stop_words(self, tokens: list[str]) -> list[str]:
        return [token for token in tokens if token not in STOP_WORDS]

    def tokenize_chunks(self) -> list[list[str]]:
        result = []

        for chunk in self.chunks:
            tokens = self.tokenize(chunk.text)
            tokens = self.remove_stop_words(tokens)
            result.append(tokens)

        return result

    def tokenize_documents(self):
        return self.chunks_after_token
