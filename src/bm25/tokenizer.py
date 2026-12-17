from src.models import MinimalSource
from src.config import STOP_WORDS


class Tokenizer:

    def tokenize(self, text: str) -> list[str]:
        return text.lower().split()

    def remove_stop_words(self, tokens: list[str]) -> list[str]:
        return [token for token in tokens if token not in STOP_WORDS]

    def tokenize_chunks(self, text) -> list[list[str]]:
        tokens = self.tokenize(text)
        return self.remove_stop_words(tokens)
