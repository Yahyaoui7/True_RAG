# BM25 Implementation Architecture

## 1. Project Goal

Build a BM25 search engine from scratch for the RAG project.

The system has two main operations:

1. **Indexing:** Process document chunks, calculate BM25 contributions, and save the indexes.
2. **Retrieval:** Process a search query, find matching documents, calculate their final scores, and return the most relevant chunks.

We will precompute each term's BM25 contribution during indexing.

This means retrieval does not need to calculate IDF or the BM25 formula again.

---

# 2. Project Structure

We will organize the implementation into separate Python modules.

```text
src/
└── bm25/
    ├── __init__.py
    ├── tokenizer.py
    ├── statistics.py
    ├── scoring.py
    ├── indexer.py
    ├── retriever.py
    └── storage.py

bm25_index/
├── documents.json
└── inverted_index.json
```

## 2.1 Responsibility of Each File

| File | Responsibility |
|---|---|
| `tokenizer.py` | Normalize text and convert it into tokens. |
| `statistics.py` | Calculate TF, DF, document lengths, N, and avgdl. |
| `scoring.py` | Calculate IDF and BM25 contributions. |
| `indexer.py` | Coordinate the indexing process. |
| `retriever.py` | Search the index and rank documents. |
| `storage.py` | Save and load JSON files. |

### How the modules communicate

```mermaid
flowchart TD
    A["indexer.py"] --> B["tokenizer.py"]
    A --> C["statistics.py"]
    A --> D["scoring.py"]
    A --> E["storage.py"]

    F["retriever.py"] --> B
    F --> E

    E --> G["documents.json"]
    E --> H["inverted_index.json"]
```

---

# 3. Data Model

Our input consists of `MinimalSource` chunks.

Each chunk is treated as one BM25 document.

Example:

```python
MinimalSource(
    id="doc_1",
    text="Python is a programming language",
    file_path="docs/python.md",
    first_character_index=0,
    last_character_index=35
)
```

The document ID connects the original chunk to its BM25 contributions.

---

# 4. Token Processing

Before indexing, we must process the text.

We will use the same processing pipeline for documents and search queries.

## 4.1 Initial Configuration

| Operation | Decision |
|---|---|
| Lowercase | Yes |
| Remove stop words | No, initially |
| Stemming | No, initially |
| Tokenization | Yes |

Example:

```text
Original:
Python Programming Is Great

After processing:
["python", "programming", "is", "great"]
```

Keep the initial pipeline simple. We can test stop-word removal and stemming later.

**Important:** Indexing and retrieval must use exactly the same token-processing rules.

---

# 5. Indexing Process

Indexing prepares the documents for future searches.

It receives document chunks and builds two JSON files.

## 5.1 Indexing Overview

```mermaid
flowchart TD
    A["MinimalSource Chunks"] --> B["tokenizer.py"]
    B --> C["statistics.py"]
    C --> D["scoring.py"]
    D --> E["indexer.py"]
    E --> F["storage.py"]
    F --> G["documents.json"]
    F --> H["inverted_index.json"]
```

## 5.2 Step 1: Tokenization

**File:** `tokenizer.py`

Convert every document into a list of tokens.

Example:

```text
Document:
"Python is a programming language"

Tokens:
["python", "is", "a", "programming", "language"]
```

This module should provide a reusable function that accepts text and returns normalized tokens.

## 5.3 Step 2: Calculate Statistics

**File:** `statistics.py`

We need to calculate the statistics used by BM25.

| Statistic | Meaning |
|---|---|
| N | Total number of documents (chunks). |
| TF | Number of times a term appears in a document. |
| DF | Number of documents containing a term. |
| Document Length | Number of tokens in a document. |
| Average Document Length | Average number of tokens across all documents. |

### Example

Imagine we have three documents:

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
N = 3
```

Remember:

- TF counts occurrences inside one document.
- DF counts how many documents contain the term.
- N counts all documents.

## 5.4 Step 3: Calculate IDF

**File:** `scoring.py`

Use the BM25 IDF formula:

$$
IDF(t)=
\ln\left(
1+\frac{N-DF(t)+0.5}{DF(t)+0.5}
\right)
$$

IDF measures how important a term is across the entire collection.

A rare term generally has a higher IDF than a common term.

## 5.5 Step 4: Calculate Document Length Normalization

**File:** `scoring.py`

The document length normalization factor is:
$$
K_D=
k_1\left(
1-b+b\frac{|D|}{avgdl}
\right)
$$
Where:

- \(k_1\): Controls how quickly term frequency reaches saturation.
- \(b\): Controls document length normalization.
- \(|D|\): Number of tokens in the document.
- \(avgdl\): Average document length.

This value is specific to each document.

## 5.6 Step 5: Calculate BM25 Contributions

**File:** `scoring.py`

The complete BM25 formula is:

$$
BM25(D,Q)=
\sum_{t\in Q}
IDF(t)\times
\frac{TF(t,D)(k_1+1)}
{TF(t,D)+k_1\left(1-b+b\frac{|D|}{avgdl}\right)}
$$

During indexing, we calculate the contribution of each term separately.

For one term and one document:

$$
Contribution(t,D)=
IDF(t)\times
\frac{TF(t,D)(k_1+1)}
{TF(t,D)+k_1\left(1-b+b\frac{|D|}{avgdl}\right)}
$$

We calculate this for every term in every document and store the result.

Example:

```text
python:
    doc_1 = 0.85
    doc_2 = 0.42

programming:
    doc_1 = 0.63
    doc_3 = 0.55
```

These numbers are illustrative BM25 contributions, not final document scores.

## 5.7 Step 6: Build the Document Store

**File:** `indexer.py`

Save the original chunks in `documents.json`.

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

This file allows us to retrieve the original chunk after ranking.

## 5.8 Step 7: Build the Inverted Index

**File:** `indexer.py`

Store each term and its BM25 contribution for every document containing that term.

Example:

```json
{
    "python": {
        "doc_1": 0.85,
        "doc_2": 0.42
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

The structure is:

```text
Term
 └── Document ID
      └── BM25 contribution
```

This is called an inverted index because we search by term and find the documents containing it.

## 5.9 Step 8: Save the Indexes

**File:** `storage.py`

Save the two files:

```text
bm25_index/
├── documents.json
└── inverted_index.json
```

The index is now ready for retrieval.

---

# 6. Retrieval Process

Retrieval finds the most relevant document chunks for a search query.

Unlike indexing, retrieval does not calculate BM25 contributions again.

It looks up the contributions already stored in the inverted index.

## 6.1 Retrieval Overview

```mermaid
flowchart TD
    A["Search Query"] --> B["tokenizer.py"]
    B --> C["Query Terms"]
    C --> D["retriever.py"]
    D --> E["inverted_index.json"]
    E --> F["Get BM25 Contributions"]
    F --> G["Sum Contributions per Document"]
    G --> H["Sort by Final Score"]
    H --> I["Get Top K Document IDs"]
    I --> J["documents.json"]
    J --> K["Return Original Chunks"]
```

## 6.2 Step 1: Process the Search Query

**File:** `tokenizer.py`

Example:

```text
Query:
"Python programming"

Tokens:
["python", "programming"]
```

Use the same tokenizer used during indexing.

## 6.3 Step 2: Search the Inverted Index

**File:** `retriever.py`

Look up every query term.

For example:

```text
Query:
["python", "programming"]
```

The index returns:

```text
python:
    doc_1 = 0.85
    doc_2 = 0.42

programming:
    doc_1 = 0.63
    doc_3 = 0.55
```

If a query term does not exist in the index, skip it.

## 6.4 Step 3: Calculate Final Document Scores

**File:** `retriever.py`

The complete BM25 formula is:

$$
BM25(D,Q)=
\sum_{t\in Q}
IDF(t)\times
\frac{TF(t,D)(k_1+1)}
{TF(t,D)+k_1\left(1-b+b\frac{|D|}{avgdl}\right)}
$$

Because we already calculated each term's contribution during indexing, retrieval only needs to sum those values:

\[
Score(D,Q)=
\sum_{t\in Q}Contribution(t,D)
\]

### Example

Search query:

```text
python programming
```

Contributions from the inverted index:

```text
doc_1:
    python      = 0.85
    programming = 0.63

doc_2:
    python      = 0.42

doc_3:
    programming = 0.55
```

Calculate the final scores:

\[
Score(doc_1,Q)=0.85+0.63=1.48
\]

\[
Score(doc_2,Q)=0.42
\]

\[
Score(doc_3,Q)=0.55
\]

Final ranking:

| Document | Final Score |
|---|---:|
| doc_1 | 1.48 |
| doc_3 | 0.55 |
| doc_2 | 0.42 |

## 6.5 Step 4: Sort the Documents

Sort documents by their final BM25 scores in descending order.

The highest score comes first.

## 6.6 Step 5: Retrieve Original Chunks

**File:** `storage.py`

Use the ranked document IDs to retrieve the original chunks from `documents.json`.

Example:

```text
Top result:
doc_1

Retrieve:
{
    "id": "doc_1",
    "text": "Python is a programming language",
    "file_path": "docs/python.md",
    "first_character_index": 0,
    "last_character_index": 35
}
```

Return the original chunks to the RAG pipeline.

---

# 7. Responsibility of Each Module

## tokenizer.py

Responsible for:

- Lowercase conversion.
- Tokenization.
- Consistent text normalization.

Used by both indexing and retrieval.

## statistics.py

Responsible for:

- Term frequency (TF).
- Document frequency (DF).
- Document length.
- Average document length.
- Total number of documents (N).

Used during indexing.

## scoring.py

Responsible for:

- IDF calculation.
- Document length normalization.
- BM25 contribution calculation.

Used during indexing.

## indexer.py

Responsible for:

- Receiving document chunks.
- Calling the tokenizer.
- Calling the statistics module.
- Calling the scoring module.
- Building the document store.
- Building the inverted index.

## retriever.py

Responsible for:

- Receiving search queries.
- Calling the tokenizer.
- Searching the inverted index.
- Adding BM25 contributions.
- Ranking documents.
- Returning the top K chunks.

## storage.py

Responsible for:

- Saving `documents.json`.
- Saving `inverted_index.json`.
- Loading the indexes during retrieval.

---

# 8. Important Design Rules

1. Treat every chunk as one BM25 document.
2. Give every chunk a unique ID.
3. Use the same tokenizer during indexing and retrieval.
4. Calculate BM25 contributions during indexing.
5. Store contributions by term and document ID.
6. Calculate final document scores during retrieval.
7. Preserve original chunk text and character positions.
8. Rebuild the index if the corpus, tokenizer, \(k_1\), or \(b\) changes.

**Important limitation:** Precomputed contributions are valid only for the collection and BM25 settings used to calculate them. If the collection changes, statistics such as IDF and average document length may also change.

---

# 9. Implementation Order

Follow this order when developing the system.

## Phase 1: Text Processing

- [ ] Create `tokenizer.py`.
- [ ] Implement lowercase conversion.
- [ ] Implement tokenization.
- [ ] Test the tokenizer.

## Phase 2: Statistics

- [ ] Create `statistics.py`.
- [ ] Implement TF.
- [ ] Implement DF.
- [ ] Calculate document lengths.
- [ ] Calculate average document length.
- [ ] Calculate N.

## Phase 3: BM25 Scoring

- [ ] Create `scoring.py`.
- [ ] Implement IDF.
- [ ] Implement document length normalization.
- [ ] Implement BM25 contribution calculation.
- [ ] Test the formula with small examples.

## Phase 4: Indexing

- [ ] Create `indexer.py`.
- [ ] Build the document store.
- [ ] Build the inverted index.
- [ ] Save both JSON files.

## Phase 5: Retrieval

- [ ] Create `retriever.py`.
- [ ] Process the search query.
- [ ] Look up query terms.
- [ ] Sum BM25 contributions.
- [ ] Sort documents.
- [ ] Retrieve the top K original chunks.

## Phase 6: Storage

- [ ] Create `storage.py`.
- [ ] Implement JSON saving.
- [ ] Implement JSON loading.
- [ ] Test that the saved index can be loaded correctly.

---

# 10. Final Architecture

```text
                       BM25 SYSTEM
                            |
              +-------------+-------------+
              |                           |
          INDEXING                     RETRIEVAL
              |                           |
        indexer.py                    retriever.py
              |                           |
      +-------+-------+                   |
      |       |       |                   |
  tokenizer statistics scoring        tokenizer
      |       |       |                   |
      +-------+-------+                   |
              |                           |
          storage.py                  storage.py
              |                           |
      +-------+-------+                   |
      |               |                   |
documents.json  inverted_index.json -----+
              |
        Original Chunks
```

## Final Summary

**Indexing:**

- Process document chunks.
- Calculate statistics.
- Calculate IDF and document normalization.
- Precompute each term's BM25 contribution.
- Save the document store and inverted index.

**Retrieval:**

- Process the query.
- Find query terms in the inverted index.
- Sum the stored BM25 contributions.
- Rank documents.
- Retrieve the original chunks.

The main advantage is that expensive BM25 calculations happen during indexing, while retrieval mainly performs lookups and additions.
