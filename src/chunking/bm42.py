import re
import math

from typing import Dict, List


class BM42:
    """Barley Matching 42"""

    STOPWORDS = (
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "but",
        "by",
        "for",
        "if",
        "in",
        "into",
        "is",
        "it",
        "no",
        "not",
        "of",
        "on",
        "or",
        "such",
        "that",
        "the",
        "their",
        "then",
        "there",
        "these",
        "they",
        "this",
        "to",
        "was",
        "will",
        "with",
    )

    PATTERN = r"[\s.,!?;:'\"()\[\]{}<>/\-\@\#\$\%\^\&\*\+\=\|\~\`]+"

    def __init__(self) -> None:
        self.id = 0
        self.vocab: Dict[str, int] = dict()
        self.ids: List[List[int]] = list()
        self.index: Dict[int, Dict[int, float]] = dict()
        self.k1 = 1.5
        self.b = 0.75

    @staticmethod
    def clean_word(text: str) -> List[str]:
        words = re.split(BM42.PATTERN, text)
        return [word.lower() for word in words]

    def tokenize(self, corpus: List[str]) -> None:
        self.id = 0
        for i, text in enumerate(corpus):
            self.ids.append(list())
            for word in self.clean_word(text):
                if len(word) <= 1 or word in self.STOPWORDS:
                    continue
                if word not in self.vocab:
                    self.vocab[word] = self.id
                    self.id += 1
                self.ids[i].append(self.vocab[word])

    def df(self, term: int) -> int:
        """Document Frequency
        How many documents in the corpus contain the given `term`?
        """
        frequency = 0
        for doc in self.ids:
            if term in doc:
                frequency += 1

        return frequency

    def tf(self, term: int, doc_id: int) -> int:
        """Term Frequency
        How many times does the given term occur in the document?
        """
        return self.ids[doc_id].count(term)

    # `Inverse` in Inverse Document Frequency (IDF) means:
    # The more documents contain a term, the less important that term becomes
    def idf(self, term: int) -> float:
        """Invers Document Frequency
        How important is `term` based on how many documents contain it?
        The fewer documents contain `term`, the more important it becomes.
        """
        N = len(self.ids)
        term_df = self.df(term)
        idf_value = 1 + (N - term_df + 0.5) / (term_df + 0.5)
        return math.log(idf_value)

    def tf_normalize(self, term: int, doc_id: int) -> float:
        """
        How much should this term contribute to the document's score,
        considering how often it appears and how long the document is?


        Calculate how much a term should contribute to a document's BM42 score,
        considering how often it appears and the document's length.

        Repeated occurrences have diminishing returns, and longer documents
        are normalized using `b` and the average document length (`avgdl`).

        """
        term_tf = self.tf(term, doc_id)
        # return (
        #     term_tf * (k1 + 1)
        #     / (term_tf + k1 * (1 - b + b * doc_len / self.avgdl))
        # )  # ATIRE
        return term_tf / (
            term_tf
            + self.k1
            * (1 - self.b + self.b * len(self.ids[doc_id]) / self.avgdl)
        )  # Lucene/Robertson

    def score_term(self, term: int, doc_id: int) -> float:
        return self.idf(term) * self.tf_normalize(term, doc_id)

    def indexer(self) -> None:
        self.avgdl = sum(len(doc) for doc in self.ids) / len(self.ids)
        for doc_id, doc in enumerate(self.ids):
            self.index[doc_id] = dict()
            for term in doc:
                if term not in self.index[doc_id]:
                    self.index[doc_id][term] = self.score_term(term, doc_id)

    def retrive(self, query: str) -> Dict[int, float]:
        terms = [
            self.vocab[word]
            for word in self.clean_word(query)
            if word in self.vocab
        ]
        scores = {doc_id: 0.0 for doc_id in range(len(self.ids))}
        for term in terms:
            for doc_id, doc in enumerate(self.ids):
                scores[doc_id] += self.index[doc_id].get(term, 0)
        return scores
