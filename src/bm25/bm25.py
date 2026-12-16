from src.bm25.storage import IndexStorage
from src.bm25.tokenizer import Tokenizer
from src.config import k1, b
import math


class BM25:
    def __init__(self, tokenizer, storage):
        self.tokenizer = tokenizer
        self.storage = storage
        self.k1 = k1
        self.b = b

    # Statistics
    def _calculate_tf(self, tokens):
        tf_value = {}
        for token in tokens:
            if token not in tf_value:
                tf_value[token] = 1
            else:
                tf_value[token] += 1
        return tf_value

    def _calculate_df(self, tokenized_docs):
        df_value = {}
        for doc in tokenized_docs:
            for token in set(doc):
                if token not in df_value:
                    df_value[token] = 1
                else:
                    df_value[token] += 1
        return df_value

    def _calculate_avgdl(self, documents):
        if len(documents) == 0:
            return 0
        lenghts = 0
        for doc in documents:
            lenghts += len(doc)
        return lenghts / len(documents)

    # BM25 scoring
    def _calculate_idf(self, df, num_docs):
        return math.log(((num_docs - df + 0.5) / (df + 0.5)) + 1)

    def _calculate_normalization(self, doc_length, avgdl):
        return 1 - b + b * (doc_length / avgdl)

    def _calculate_contribution(self, tf, idf, normalization):
        return idf * ((tf * (self.k1 + 1)) / (tf + self.k1 * normalization))

    # Indexing
    def build_index(self, documents):
        pass

    # Retrieval
    def load_index(self):
        pass

    def _accumulate_scores(self, query_tokens):
        pass

    def search(self, query, top_k=10):
        pass

    def search_with_scores(self, query, top_k=10):
        pass


if __name__ == "__main__":
    from pydantic import BaseModel, Field
    import json
    from pathlib import Path
    from uuid import uuid4, UUID
    from src.bm25.storage import IndexStorage

    class MinimalSource(BaseModel):
        id: UUID | str = Field(default_factory=uuid4)
        text: str = Field(default="")
        file_path: str
        first_character_index: int
        last_character_index: int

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
    tokenizer = Tokenizer(chunks)
    storage = IndexStorage()
    bm = BM25(tokenizer, storage)

    token_chunks = tokenizer.tokenize_documents()
    print(bm._calculate_df(token_chunks))
    print("\n\n")
    for chunk in token_chunks:
        print("\n---------------\n")
        print(chunk)
        print(bm._calculate_tf(chunk))
        print("\n---------------\n")
