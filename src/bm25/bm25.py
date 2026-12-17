from src.bm25.storage import IndexStorage
from src.bm25.tokenizer import Tokenizer
from src.config import k1, b
import math


class BM25:
    def __init__(self, tokenizer, storage):
        self.tokenizer: Tokenizer = tokenizer
        self.storage: IndexStorage = storage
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
        if avgdl == 0:
            return 1.0
        return 1 - self.b + self.b * (doc_length / avgdl)

    def _calculate_contribution(self, tf, idf, normalization):
        return idf * ((tf * (self.k1 + 1)) / (tf + self.k1 * normalization))

    # Indexing

    def build_index(self, documents):
        tokenized_docs = [
            self.tokenizer.tokenize(doc.text) for doc in documents
        ]

        num_docs = len(documents)

        avgdl = self._calculate_avgdl(tokenized_docs)
        df_values = self._calculate_df(tokenized_docs)

        tf_collection = {}
        for doc, tokens in zip(documents, tokenized_docs):
            doc_id = str(doc.id)
            tf_collection[doc_id] = self._calculate_tf(tokens)

        inverted_index = {}
        documents_by_id = {}

        for doc in documents:
            doc_id = str(doc.id)
            doc_length = len(self.tokenizer.tokenize(doc.text))
            documents_by_id[doc_id] = doc.model_dump(mode="json")

            tf_values = tf_collection[doc_id]
            normalization = self._calculate_normalization(doc_length, avgdl)

            for term, tf in tf_values.items():
                df = df_values[term]
                idf = self._calculate_idf(df, num_docs)

                contribution = self._calculate_contribution(
                    tf, idf, normalization
                )

                if term not in inverted_index:
                    inverted_index[term] = {}

                inverted_index[term][doc_id] = contribution

        self.storage.save_inverted_index(inverted_index)
        self.storage.save_documents(documents_by_id)

    def load_index(self):
        self.documents = self.storage.load_documents()
        self.invert_index = self.storage.load_inverted_index()

    def _accumulate_scores(self, query_tokens):
        docs_ids = {}

        for token in query_tokens:
            docs = self.invert_index.get(token, {})

            for doc_id, value in docs.items():
                if doc_id not in docs_ids:
                    docs_ids[doc_id] = value
                else:
                    docs_ids[doc_id] += value

        return docs_ids

    def search(self, query, top_k=10):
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
