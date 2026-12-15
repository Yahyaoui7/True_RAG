# BM25 Indexing Architecture

## 1. Goal

Build a BM25 indexing system from scratch for the RAG project.

The system has two main responsibilities:

1. **Indexing:** Process document chunks and build the BM25 index.
2. **Retrieval:** Process a search query and find the most relevant chunks.

We will precompute the BM25 contribution of each term for each document during indexing.

This means retrieval only needs to look up values and add scores.

---

## 2. General Architecture

We need two main JSON files:

| File | Responsibility |
|---|---|
| `documents.json` | Stores the original document chunks and their metadata. |
| `inverted_index.json` | Stores each term and its BM25 contribution for every document containing it. |

We can also have an optional `config.json` to store the indexing settings.

### Architecture diagram

```mermaid
flowchart TD
    A["Document Chunks"] --> B["Indexing System"]

    B --> C["documents.json"]
    B --> D["inverted_index.json"]

    C --> E["BM25 Retrieval"]
    D --> E

    F["Search Query"] --> E
    E --> G["Ranked Documents"]
    G --> H["Retrieve Original Chunks"]
```

---

## 3. Token Processing

Before indexing, we need to process the text.

We should use the same processing steps for documents and search queries.

### Recommended initial configuration

| Processing | Decision |
|---|---|
| Lowercase | Yes |
| Remove stop words | No, initially |
| Stemming | No, initially |

### Example

Original text:

```text
Python Programming Is Great
```

After lowercase and tokenization:

```python
["python", "programming", "is", "great"]
```

**Important:** Keep the same tokenizer and processing rules during indexing and retrieval.

---

## 4. The Two Main Files

### A. documents.json

This file stores the original chunks.

Each document has a unique ID.

The ID connects the document to its entries in the inverted index.

Example:

```json
{
    "doc_1": {
        "id": "doc_1",
        "text": "Python is a programming language",
        "file_path": "docs/python.md",
        "first_character_index": 0,
        "last_character_index": 35
    },
    "doc_2": {
        "id": "doc_2",
        "text": "Docker is a container tool",
        "file_path": "docs/docker.md",
        "first_character_index": 0,
        "last_character_index": 27
    }
}
```

We use this file when we need to retrieve the original chunk after ranking.

### B. inverted_index.json

This file stores the terms and their precomputed BM25 contributions.

Its structure is:

```text
Term
 └── Document ID
      └── BM25 contribution
```

Example:

```json
{
    "python": {
        "doc_1": 0.85,
        "doc_3": 0.42
    },
    "programming": {
        "doc_1": 0.63,
        "doc_3": 0.55
    },
    "docker": {
        "doc_2": 0.75
    }
}
```

These numbers are illustrative.

**Important:** These are individual term contributions, not the final document scores.

---

## 5. Indexing Architecture

The indexing system receives document chunks and creates the two JSON files.

### Indexing diagram

```mermaid
flowchart TD
    A["Input: Document Chunks"] --> B["Tokenization"]
    B --> C["Build Temporary Statistics"]

    C --> D["Calculate N, DF, Average Document Length"]
    D --> E["Calculate IDF"]

    E --> F["Calculate Document Length Normalization"]
    F --> G["Calculate BM25 Contribution"]

    G --> H["Build Inverted Index"]
    A --> I["Build Document Store"]

    H --> J["Save inverted_index.json"]
    I --> K["Save documents.json"]
```

### Step 1: Receive document chunks

Input:

```python
[
    MinimalSource(...),
    MinimalSource(...),
    MinimalSource(...)
]
```

Each chunk is treated as one BM25 document.

### Step 2: Tokenization

Convert each chunk into a list of tokens.

Example:

```text
Document: "Python is a programming language"

Tokens:
["python", "is", "a", "programming", "language"]
```

### Step 3: Build temporary statistics

We need these statistics to calculate BM25:

| Statistic | Meaning |
|---|---|
| N | Total number of documents (chunks). |
| TF | Number of times a term appears in one document. |
| DF | Number of documents containing a term. |
| Document Length | Number of tokens in a document. |
| Average Document Length | Average number of tokens across all documents. |

For example:

```text
doc_1: python python programming
doc_2: python docker
doc_3: docker programming
```

For the term `python`:

```text
TF(python, doc_1) = 2
TF(python, doc_2) = 1
DF(python) = 2
```

Notice that DF counts documents, not occurrences.

### Step 4: Calculate IDF

Use the BM25 IDF formula:

\[
IDF(t)=\ln\left(1+\frac{N-DF(t)+0.5}{DF(t)+0.5}\right)
\]

IDF measures how important a term is across the collection.

### Step 5: Calculate document length normalization

For each document, calculate:

\[
K_D=k_1\left(1-b+b\frac{|D|}{avgdl}\right)
\]

Where:

- \(k_1\): Controls how quickly term frequency reaches saturation.
- \(b\): Controls document length normalization.
- \(|D|\): Number of tokens in the document.
- \(avgdl\): Average document length.

### Step 6: Calculate BM25 contribution

For every term in every document:

\[
Contribution(t,D)=IDF(t)\times
\frac{TF(t,D)(k_1+1)}
{TF(t,D)+K_D}
\]

Store the result in the inverted index.

### Step 7: Save the files

Save:

```text
bm25_index/
│
├── documents.json
└── inverted_index.json
```

---

## 6. Retrieval Architecture

Retrieval does not need to calculate BM25 again.

It only needs to:

1. Process the query.
2. Find each query term in the inverted index.
3. Retrieve the precomputed contributions.
4. Add contributions for each document.
5. Sort documents by their total scores.
6. Retrieve the original chunks from `documents.json`.

### Retrieval diagram

```mermaid
flowchart TD
    A["Search Query"] --> B["Tokenization"]
    B --> C["Query Terms"]

    C --> D["Search in Inverted Index"]
    D --> E["Get BM25 Contributions"]

    E --> F["Sum Contributions per Document"]
    F --> G["Sort by Score"]

    G --> H["Get Top K Document IDs"]
    H --> I["Retrieve Chunks from documents.json"]
    I --> J["Return Results"]
```

### Example

Search query:

```text
python programming
```

The inverted index gives us:

```text
python:
    doc_1 = 0.85
    doc_3 = 0.42

programming:
    doc_1 = 0.63
    doc_3 = 0.55
```

Add the contributions:

```text
doc_1 = 0.85 + 0.63 = 1.48
doc_3 = 0.42 + 0.55 = 0.97
```

Final ranking:

| Document | BM25 Score |
|---|---:|
| doc_1 | 1.48 |
| doc_3 | 0.97 |

The system retrieves the original chunks using their document IDs.

---

## 7. Important Rules

1. Use the same token-processing pipeline for indexing and retrieval.
2. Every document must have a unique ID.
3. Each chunk is one BM25 document.
4. Store only terms that actually appear in a document.
5. Store BM25 contributions, not final document scores, in the inverted index.
6. Rebuild the index if the documents, tokenizer, \(k_1\), or \(b\) change.
7. Keep the original chunks so retrieval can return their text and character positions.

---

## 8. Recommended Implementation Order

Follow this order when developing the system:

- [ ] Step 1: Implement tokenization.
- [ ] Step 2: Calculate term frequency (TF).
- [ ] Step 3: Calculate document frequency (DF).
- [ ] Step 4: Calculate document lengths and average document length.
- [ ] Step 5: Calculate IDF.
- [ ] Step 6: Calculate BM25 contributions.
- [ ] Step 7: Build `documents.json`.
- [ ] Step 8: Build `inverted_index.json`.
- [ ] Step 9: Implement query tokenization.
- [ ] Step 10: Implement retrieval and ranking.
- [ ] Step 11: Test the results with different queries.

---

## Final Architecture

```text
BM25/
│
├── tokenizer.py
├── indexer.py
├── retriever.py
│
└── bm25_index/
    ├── documents.json
    └── inverted_index.json
```

**The main idea:**

- `indexer.py` calculates and stores BM25 contributions.
- `inverted_index.json` allows fast term lookup.
- `retriever.py` sums contributions and ranks documents.
- `documents.json` gives us the original chunks.

This keeps indexing and retrieval separate and makes the architecture easier to understand and maintain.