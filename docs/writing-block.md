# BM25 Indexing and Retrieval Architecture

## 1. Overview

We will implement our own BM25 retrieval system using an **Inverted Index**.

The system has two main stages:

1. **Indexing:** Process documents and build the data structures needed for fast searching.
2. **Retrieval:** Search for query terms, calculate BM25 scores, and return the most relevant chunks.

Each `MinimalSource` chunk is treated as one document.

We will use JSON files to store our BM25 index and ChromaDB separately for semantic search.

---

## 2. Data Structures

Our BM25 index contains four main structures.

### 2.1 Vocabulary — Token Dictionary

**Purpose:** Assign a unique integer ID to each token.

Example:

```python
vocabulary = {
    "python": 1,
    "programming": 2,
    "docker": 3
}
```

Why do we need it?

Instead of using complete strings everywhere, we can use integer IDs to identify tokens in the inverted index.

For example:

- `python` → `1`
- `programming` → `2`
- `docker` → `3`

### 2.2 Document Store

**Purpose:** Store the original chunks and their metadata.

We will use our existing `MinimalSource` model:

```python
class MinimalSource(BaseModel):
    id: UUID | str = Field(default_factory=uuid4)
    text: str = Field(default="")
    file_path: str
    first_character_index: int
    last_character_index: int
```

Example:

```python
documents = {
    "101": {
        "id": "101",
        "text": "Python is a programming language",
        "file_path": "docs/python.md",
        "first_character_index": 0,
        "last_character_index": 35
    }
}
```

Why do we need it?

After retrieval, we will have document IDs. We use those IDs to retrieve the original `MinimalSource` chunks.

### 2.3 Inverted Index

**Purpose:** Find all documents containing a specific token.

Structure:

```python
inverted_index = {
    1: {
        "101": 3,
        "102": 2
    },
    2: {
        "101": 1
    }
}
```

Meaning:

- Token `1` appears 3 times in document `101`.
- Token `1` appears 2 times in document `102`.
- Token `2` appears once in document `101`.

The numbers represent **Term Frequency (TF)**.

Why do we need it?

When a user searches for a token, we can directly find the documents containing it without checking every document.

### 2.4 Document Statistics

**Purpose:** Store the statistics required by BM25.

We need:

| Variable | Meaning |
|---|---|
| `N` | Total number of documents (chunks). |
| `avgdl` | Average length of all documents. |
| `df` | Number of documents containing a specific token. |
| `doc_length` | Number of tokens in a specific document. |
| `k1` | Controls TF saturation. |
| `b` | Controls document length normalization. |

Example:

```python
statistics = {
    "N": 3,
    "avgdl": 5.0,
    "k1": 1.5,
    "b": 0.75,
    "document_frequency": {
        "1": 2,
        "2": 2
    },
    "document_lengths": {
        "101": 6,
        "102": 4,
        "103": 5
    }
}
```

**Important:** `df` counts how many documents contain a token. It does not count the total occurrences of that token.

---

# 3. Indexing Process

Indexing happens before users perform searches.

Our goal is to process all chunks and build the four data structures.

## Step 1: Receive Documents

We receive chunks created by our chunking system.

Example:

```text
Document 101: Python Python programming
Document 102: Python programming language
Document 103: Docker container
```

Each chunk has a unique document ID.

## Step 2: Tokenization

Convert each chunk into tokens using the same tokenizer that will be used during retrieval.

Example:

```python
Document 101:
["python", "python", "programming"]

Document 102:
["python", "programming", "language"]

Document 103:
["docker", "container"]
```

## Step 3: Build the Vocabulary

Assign a unique ID to each new token.

Example:

```python
vocabulary = {
    "python": 1,
    "programming": 2,
    "language": 3,
    "docker": 4,
    "container": 5
}
```

## Step 4: Build the Inverted Index

For each document:

1. Count how many times each token appears.
2. Get the token ID.
3. Add the document ID and its TF to the inverted index.

Example:

```python
inverted_index = {
    1: {
        "101": 2,
        "102": 1
    },
    2: {
        "101": 1,
        "102": 1
    },
    3: {
        "102": 1
    },
    4: {
        "103": 1
    },
    5: {
        "103": 1
    }
}
```

## Step 5: Calculate Document Frequency (DF)

For each token, count the number of documents containing it.

Example:

```python
document_frequency = {
    1: 2,
    2: 2,
    3: 1,
    4: 1,
    5: 1
}
```

For example:

`python` appears in documents 101 and 102.

Therefore:

\[
DF(python)=2
\]

## Step 6: Calculate Document Lengths

Count the number of tokens in each document.

```python
document_lengths = {
    "101": 3,
    "102": 3,
    "103": 2
}
```

Calculate the total number of documents:

\[
N = 3
\]

Calculate the average document length:

$$
avgdl = \frac{3+3+2}{3}
$$

$$
avgdl = \frac{8}{3} \approx 2.67
$$

## Step 7: Save the Index

Save the generated data structures into JSON files.

Example directory:

```text
bm25_index/
│
├── vocabulary.json
├── inverted_index.json
├── documents.json
└── statistics.json
```

**Important:** JSON object keys are strings, so token IDs and document IDs may need conversion back to integers or strings when loading the index.

We do not store final BM25 scores during indexing. We calculate them during retrieval.

---

# 4. Retrieval Process

Retrieval happens when a user sends a search query.

Our goal is to find the most relevant chunks using BM25.

## Step 1: Receive the Query

Example:

```text
Python programming
```

## Step 2: Tokenize the Query

```python
query_tokens = ["python", "programming"]
```

Use the same preprocessing and tokenization rules as indexing.

## Step 3: Get Token IDs

Search for each query token in the vocabulary.

```python
query_token_ids = [1, 2]
```

If a token does not exist in the vocabulary, it cannot match any indexed document.

## Step 4: Find Candidate Documents

Use the inverted index to find documents containing each query token.

For example:

```python
Token 1:
{
    "101": 2,
    "102": 1
}

Token 2:
{
    "101": 1,
    "102": 1
}
```

Our candidate documents are:

```python
candidate_docs = {"101", "102"}
```

We only calculate BM25 for these candidate documents.

## Step 5: Calculate IDF

For each query token, calculate its Inverse Document Frequency.

\[
IDF(t)=\ln\left(\frac{N-DF(t)+0.5}{DF(t)+0.5}+1\right)
\]

This is a common BM25 IDF formula.

Rare terms receive higher IDF values.

## Step 6: Calculate BM25

For each candidate document, calculate the BM25 contribution of every query token.

\[
BM25(D,Q)=
\sum_{t\in Q}
IDF(t)\cdot
\frac{TF(t,D)(k_1+1)}
{TF(t,D)+k_1\left(1-b+b\frac{|D|}{avgdl}\right)}
\]

Where:

- `TF(t,D)`: Number of times token `t` appears in document `D`.
- `IDF(t)`: Importance of token `t` across the collection.
- `|D|`: Length of document `D`.
- `avgdl`: Average length of all documents.
- `k1`: Controls TF saturation.
- `b`: Controls document length normalization.

We add the contributions of all query terms to obtain the final document score.

## Step 7: Rank Documents

Sort candidate documents by their BM25 scores, from highest to lowest.

Example:

| Document ID | BM25 Score |
|---|---:|
| 101 | 1.85 |
| 102 | 1.32 |

Document `101` has the highest score.

## Step 8: Retrieve Original Chunks

Use the ranked document IDs to access the document store.

```python
results = [
    documents[doc_id]
    for doc_id in ranked_doc_ids
]
```

Now we have the original `MinimalSource` chunks, including their text, file paths, and character positions.

Return the top K chunks to the next stage of our RAG pipeline.

---

# 5. Complete Architecture

```mermaid
flowchart TD
    A[Original Files] --> B[Chunking]
    B --> C[MinimalSource Chunks]

    C --> D[Tokenization]
    D --> E[Build Vocabulary]
    D --> F[Build Inverted Index]
    D --> G[Calculate Document Statistics]

    C --> H[Document Store]

    E --> I[Save JSON Index]
    F --> I
    G --> I
    H --> I

    I --> J[Load Index for Retrieval]

    K[User Query] --> L[Query Tokenization]
    L --> M[Get Token IDs]
    M --> N[Inverted Index Lookup]

    J --> N
    N --> O[Find Candidate Documents]
    O --> P[Calculate BM25 Scores]
    P --> Q[Rank Documents]
    Q --> R[Get Original Chunks]
    H --> R
    R --> S[Return Top K Chunks]
```

---

# 6. Important Design Decisions

1. **One chunk = One document:** Every `MinimalSource` chunk is treated as a separate document by BM25.
2. **Store TF, not BM25 scores:** BM25 scores depend on the query, so calculate them during retrieval.
3. **Use the same tokenizer:** Indexing and retrieval must use identical tokenization and preprocessing rules.
4. **Use stable document IDs:** The document ID in the inverted index must match the ID in the document store.
5. **Calculate DF correctly:** Count each document once per token, even if the token appears many times.
6. **Keep BM25 and semantic indexes separate:** JSON stores our custom BM25 structures, while ChromaDB stores embeddings for semantic search.
7. **Rebuild statistics when the index changes:** If documents are added or removed, update the vocabulary, inverted index, DF, document lengths, N, and avgdl consistently.

---

# 7. Final Storage Structure

```text
index/
│
├── bm25_index/
│   ├── vocabulary.json
│   ├── inverted_index.json
│   ├── documents.json
│   └── statistics.json
│
└── semantic_index/
    └── chroma_db/
```

The BM25 index handles lexical search (matching query terms).

ChromaDB handles semantic search (finding similar meanings).

Later, we can combine both retrieval results to build our hybrid retrieval system.
