from typing import Any
import math

from src.bm25.storage import IndexStorage
from src.bm25.tokenizer import Tokenizer
from src.config import k1, b
from src.models import MinimalSource


class BM25:
    def __init__(self, tokenizer: Tokenizer, storage: IndexStorage) -> None:
        self.tokenizer: Tokenizer = tokenizer
        self.storage: IndexStorage = storage
        self.k1 = k1
        self.b = b
        self.documents: dict[str, MinimalSource] = {}
        self.invert_index: dict[str, dict[str, float]] = {}

    # Statistics
    def _calculate_tf(self, tokens: list[str]) -> dict[str, int]:
        tf_value: dict[str, int] = {}
        for token in tokens:
            if token not in tf_value:
                tf_value[token] = 1
            else:
                tf_value[token] += 1
        return tf_value

    def _calculate_df(
        self, tokenized_docs: list[list[str]]
    ) -> dict[str, int]:
        df_value: dict[str, int] = {}
        for doc in tokenized_docs:
            for token in set(doc):
                if token not in df_value:
                    df_value[token] = 1
                else:
                    df_value[token] += 1
        return df_value

    def _calculate_avgdl(self, documents: list[list[str]]) -> float:
        if len(documents) == 0:
            return 0.0
        lenghts = 0
        for doc in documents:
            lenghts += len(doc)
        return lenghts / len(documents)

    # BM25 scoring
    def _calculate_idf(self, df: int, num_docs: int) -> float:
        return math.log(((num_docs - df + 0.5) / (df + 0.5)) + 1)

    def _calculate_normalization(self, doc_length: int, avgdl: float) -> float:
        if avgdl == 0:
            return 1.0
        return 1 - self.b + self.b * (doc_length / avgdl)

    def _calculate_contribution(
        self, tf: int, idf: float, normalization: float
    ) -> float:
        return idf * ((tf * (self.k1 + 1)) / (tf + self.k1 * normalization))

    # Indexing

    def build_index(self, documents: list[MinimalSource]) -> None:
        tokenized_docs = [
            self.tokenizer.tokenize(f"{doc.file_path} {doc.text}")
            for doc in documents
        ]

        num_docs = len(documents)

        avgdl = self._calculate_avgdl(tokenized_docs)
        df_values = self._calculate_df(tokenized_docs)
        idf_values = {
            term: self._calculate_idf(df, num_docs)
            for term, df in df_values.items()
        }

        inverted_index: dict[str, dict[str, float]] = {}
        documents_by_id: dict[str, dict[str, Any]] = {}

        for doc, tokens in zip(documents, tokenized_docs):
            doc_id = str(doc.id)
            doc_length = len(tokens)
            documents_by_id[doc_id] = doc.model_dump(mode="json")

            tf_values = self._calculate_tf(tokens)
            normalization = self._calculate_normalization(doc_length, avgdl)

            for term, tf in tf_values.items():
                idf = idf_values[term]
                contribution = self._calculate_contribution(
                    tf, idf, normalization
                )

                if term not in inverted_index:
                    inverted_index[term] = {}

                inverted_index[term][doc_id] = contribution

        self.storage.save_inverted_index(inverted_index)
        self.storage.save_documents(documents_by_id)

    def load_index(self) -> None:
        self.documents = self.storage.load_documents()
        self.invert_index = self.storage.load_inverted_index()

    def _accumulate_scores(self, query_tokens: list[str]) -> dict[str, float]:
        docs_ids: dict[str, float] = {}

        for token in query_tokens:
            docs = self.invert_index.get(token, {})

            for doc_id, value in docs.items():
                if doc_id not in docs_ids:
                    docs_ids[doc_id] = value
                else:
                    docs_ids[doc_id] += value

        return docs_ids

    def search(self, query: str, top_k: int = 10) -> list[dict[str, Any]]:
        if top_k <= 0:
            return []

        query_tokens = self.tokenizer.tokenize(query)

        docs_ids = self._accumulate_scores(query_tokens)

        docs_sorted = sorted(
            docs_ids.items(), key=lambda item: item[1], reverse=True
        )
        return [
            {
                "id": str(id),
                "score": float(score),
                "chunk": self.documents[id],
            }
            for id, score in docs_sorted[:top_k]
        ]

    # def search_with_scores(self, query, top_k=10):
    #     pass


if __name__ == "__main__":
    from uuid import uuid4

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
    tokenizer = Tokenizer()
    storage = IndexStorage()
    bm = BM25(tokenizer, storage)

    token_chunks = [tokenizer.tokenize(c.text) for c in chunks]
    print(bm._calculate_df(token_chunks))
    print("\n\n")
    for chunk in token_chunks:
        print("\n---------------\n")
        print(chunk)
        print(bm._calculate_tf(chunk))
        print("\n---------------\n")
