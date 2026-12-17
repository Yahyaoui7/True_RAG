import re

from src.config import STOP_WORDS

_CAMEL_RE = re.compile(r"([a-z0-9])([A-Z])")
_TOKEN_RE = re.compile(r"[a-zA-Z0-9_]+")


class Tokenizer:
    """Tokenize text and source code into normalized lexical terms."""

    def tokenize(self, text: str) -> list[str]:
        """Extract identifier/word tokens, split snake_case/CamelCase, and drop stop words."""
        tokens: list[str] = []
        for raw_token in _TOKEN_RE.findall(text):
            lower_token = raw_token.lower()
            if lower_token not in STOP_WORDS:
                tokens.append(lower_token)

            # Split CamelCase and snake_case so queries match both full symbols and parts.
            split_camel = _CAMEL_RE.sub(r"\1_\2", raw_token)
            parts = [p.lower() for p in split_camel.split("_") if p]
            if len(parts) > 1:
                for part in parts:
                    if part not in STOP_WORDS:
                        tokens.append(part)
        return tokens

    def remove_stop_words(self, tokens: list[str]) -> list[str]:
        """Filter configured stop words from a token list."""
        return [token for token in tokens if token not in STOP_WORDS]

    def tokenize_chunks(self, text: str) -> list[str]:
        """Tokenize text with stop words removed."""
        return self.tokenize(text)
