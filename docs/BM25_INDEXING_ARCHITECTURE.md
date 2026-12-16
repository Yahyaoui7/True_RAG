# BM25 Architecture — Classes, Methods, and Workflow

## 1. Project Goal

The goal is to build a BM25 search engine from scratch for the RAG project.

The system has two main operations:

1. **Indexing:** Process document chunks, calculate BM25 contributions, and save the index.
2. **Retrieval:** Process a search query, calculate document scores using the saved contributions, and return the most relevant chunks.

We will use four files:

```text
src/
└── bm25/
    ├── __init__.py
    ├── tokenizer.py
    ├── storage.py
    └── bm25.py
```

---

# 2. Architecture Overview

Each file has a specific responsibility.

| File | Class | Responsibility |
|---|---|---|
| `tokenizer.py` | `Tokenizer` | Convert text into tokens |
| `storage.py` | `IndexStorage` | Save and load the index |
| `bm25.py` | `BM25` | Calculate BM25, build the index, and retrieve documents |
| `__init__.py` | None | Export the classes |

### How the classes communicate

```mermaid
flowchart TD
    A[Application] --> B[BM25]
    B --> C[Tokenizer]
    B --> D[IndexStorage]
    B --> E[BM25 Calculations]
    D --> F[(JSON Files)]
```

The `BM25` class coordinates the other two classes.

- It uses `Tokenizer` to process text.
- It uses `IndexStorage` to save and load data.
- It performs the BM25 calculations itself.

---

# 3. tokenizer.py

## Class: Tokenizer

### Responsibility

The `Tokenizer` class converts text into a list of tokens.

For example:

**Input:**

```text
"Python is a programming language"
```

**Output:**

```python
["python", "is", "a", "programming", "language"]
```

Initially, we will only use lowercase conversion and word tokenization.

We will not remove stop words or use stemming.

### Methods

#### 1. `__init__(self, lowercase=True)`

Initializes the tokenizer.

**Parameter:**
- `lowercase`: Determines whether tokens should be converted to lowercase.

#### 2. `tokenize(self, text: str) -> list[str]`

Converts a text string into a list of tokens.

**Input:**

```text
"Python is Easy"
```

**Output:**

```python
["python", "is", "easy"]
```

### Relationship with other methods

The tokenizer is used during both indexing and retrieval.

- During indexing, it processes every document.
- During retrieval, it processes the user's query.

```mermaid
flowchart TD
    A[Document Text] --> C[Tokenizer]
    B[Search Query] --> C
    C --> D[List of Tokens]
    D --> E[BM25]
```

---

# 4. storage.py

## Class: IndexStorage

### Responsibility

The `IndexStorage` class manages the files used to save and load the BM25 index.

We will use two JSON files:

```text
index/
├── documents.json
└── inverted_index.json
```

### 4.1 documents.json

Stores the original document chunks.

Each document is identified by its ID.

Example:

```json
{
    "doc_1": {
        "id": "doc_1",
        "text": "Python is a programming language",
        "file_path": "docs/python.md",
        "first_character_index": 0,
        "last_character_index": 34
    }
}
```

The document ID will be used to connect the document with its BM25 contributions.

### 4.2 inverted_index.json

Stores the precomputed BM25 contribution of each term in each document.

Example:

```json
{
    "python": {
        "doc_1": 0.85,
        "doc_2": 0.42
    },
    "programming": {
        "doc_1": 0.73
    }
}
```

This means:

- `python` appears in `doc_1` and `doc_2`.
- `programming` appears in `doc_1`.
- Each number represents the BM25 contribution of that term in that document.

### Methods

#### 1. `__init__(self, index_dir)`

Initializes the storage system.

**Parameter:**
- `index_dir`: Directory where the JSON files will be stored.

#### 2. `save_documents(self, documents)`

Saves the original documents into `documents.json`.

Before saving, custom objects such as `MinimalSource` must be converted into dictionaries.

For a Pydantic model, you can use:

```python
source.model_dump(mode="json")
```

#### 3. `save_inverted_index(self, inverted_index)`

Saves the inverted index into `inverted_index.json`.

#### 4. `load_documents(self)`

Reads `documents.json` and returns the stored documents.

#### 5. `load_inverted_index(self)`

Reads `inverted_index.json` and returns the inverted index.

#### 6. `exists(self)`

Checks whether the required index files exist.

It helps determine whether an index has already been created.

### Relationship between storage methods

```mermaid
flowchart TD
    A[BM25] --> B[save_documents]
    A --> C[save_inverted_index]
    B --> D[(documents.json)]
    C --> E[(inverted_index.json)]
    D --> F[load_documents]
    E --> G[load_inverted_index]
    F --> H[BM25 in-memory data]
    G --> H
```

---

# 5. bm25.py

## Class: BM25

### Responsibility

The `BM25` class is the main part of the search engine.

It is responsible for:

1. Calculating document statistics.
2. Calculating BM25 scores.
3. Building and saving the index.
4. Loading the index.
5. Searching for relevant documents.

The class uses three important components:

- `Tokenizer`: Processes text.
- `IndexStorage`: Saves and loads data.
- BM25 methods: Perform the mathematical calculations.

### Constructor

#### `__init__(self, tokenizer, storage, k1=1.5, b=0.75)`

Initializes the BM25 engine.

**Parameters:**

| Parameter | Meaning |
|---|---|
| `tokenizer` | Tokenizer instance |
| `storage` | IndexStorage instance |
| `k1` | Controls term frequency saturation |
| `b` | Controls document length normalization |

It should also initialize the in-memory data, such as the documents and inverted index.

---

# 6. Statistics Methods

These methods calculate the information needed by BM25.

## 6.1 `_calculate_tf(self, tokens)`

TF means Term Frequency.

It counts how many times each term appears in one document.

**Example:**

```python
tokens = ["python", "is", "easy", "python"]
```

**Output:**

```python
{
    "python": 2,
    "is": 1,
    "easy": 1
}
```

**Why do we need it?**

BM25 uses TF to calculate how important a term is inside a document.

---

## 6.2 `_calculate_df(self, tokenized_docs)`

DF means Document Frequency.

It counts how many documents contain each term.

It does not count how many times a term appears inside one document.

**Example:**

```python
doc_1 = ["python", "easy", "python"]
doc_2 = ["python", "programming"]
doc_3 = ["java", "programming"]
```

**Output:**

```python
{
    "python": 2,
    "easy": 1,
    "programming": 2,
    "java": 1
}
```

Notice that `python` appears twice in `doc_1`, but its DF is only 2 because it appears in two documents.

**Why do we need it?**

DF is used to calculate IDF.

---

## 6.3 `_calculate_avgdl(self, doc_lengths)`

Calculates the average length of all documents.

Document length is the number of tokens in a document.

**Example:**

```text
Document 1 = 100 tokens
Document 2 = 200 tokens
Document 3 = 300 tokens
```

Calculation:

$$
avgdl = \frac{100 + 200 + 300}{3}
$$

$$
avgdl = 200
$$

**Why do we need it?**

BM25 uses average document length to normalize document length.

---

# 7. BM25 Scoring Methods

These methods calculate the contribution of a term inside a document.

## 7.1 `_calculate_idf(self, df, num_docs)`

Calculates Inverse Document Frequency.

IDF measures how rare or common a term is across the collection.

Formula:

$$
IDF(t) =
\ln\left(
\frac{N-df(t)+0.5}{df(t)+0.5}+1
\right)
$$

Where:

| Symbol | Meaning |
|---|---|
| \(N\) | Total number of documents |
| \(df(t)\) | Number of documents containing term \(t\) |
| \(\ln\) | Natural logarithm |

**Why do we need it?**

A rare term usually provides more useful information than a very common term.

---

## 7.2 `_calculate_normalization(self, doc_length, avgdl)`

Calculates the document length normalization factor.

Formula:

$$
Normalization =
1-b+b\frac{|D|}{avgdl}
$$

Where:

| Symbol | Meaning |
|---|---|
| \(b\) | Controls the effect of document length |
| \(|D|\) | Length of the current document |
| \(avgdl\) | Average length of all documents |

Usually:

$$
b=0.75
$$

**Why do we need it?**

Long documents can contain more occurrences of a term simply because they contain more words.

Normalization helps reduce this effect.

---

## 7.3 `_calculate_contribution(self, tf, idf, normalization)`

Calculates the final BM25 contribution of one term in one document.

Formula:

$$
Contribution(t,D) =
IDF(t)\times
\frac{TF(t,D)(k_1+1)}
{TF(t,D)+k_1\times Normalization}
$$

Where:

| Symbol | Meaning |
|---|---|
| \(TF(t,D)\) | Number of times term \(t\) appears in document \(D\) |
| \(IDF(t)\) | Importance of the term across all documents |
| \(k_1\) | Controls TF saturation |
| \(Normalization\) | Adjusts for document length |

**Why do we need it?**

It combines term frequency, term rarity, and document length into one score.

We calculate this contribution during indexing and save it in the inverted index.

---

# 8. Indexing Method

## `build_index(self, documents)`

### Responsibility

Builds the complete BM25 index from a collection of `MinimalSource` documents.

It coordinates all the statistics and scoring methods.

### Workflow

1. Receive the documents.
2. Tokenize every document.
3. Calculate TF for every document.
4. Calculate DF across all documents.
5. Calculate average document length.
6. Calculate IDF for every term.
7. Calculate the normalization factor for every document.
8. Calculate each term's BM25 contribution.
9. Build the inverted index.
10. Save documents and the inverted index using `IndexStorage`.

### Indexing diagram

```mermaid
flowchart TD
    A[MinimalSource Documents] --> B[Tokenizer]
    B --> C[Tokenized Documents]
    C --> D[Calculate TF]
    C --> E[Calculate DF]
    C --> F[Calculate Document Lengths]
    F --> G[Calculate Average Length]
    D --> H[Calculate BM25 Contributions]
    E --> I[Calculate IDF]
    G --> J[Calculate Normalization]
    I --> H
    J --> H
    H --> K[Build Inverted Index]
    A --> L[Save Documents]
    K --> M[Save Inverted Index]
    L --> N[IndexStorage]
    M --> N
```

### Important

We calculate BM25 contributions only during indexing.

We do not need to recalculate IDF, TF, or normalization every time a user searches.

This makes retrieval faster.

---

# 9. Retrieval Methods

Retrieval uses the index created during the indexing phase.

## 9.1 `load_index(self)`

### Responsibility

Loads the saved index into memory.

It calls:

- `storage.load_documents()`
- `storage.load_inverted_index()`

The loaded data should be stored inside the `BM25` instance.

**Why do we need it?**

We do not want to read JSON files from disk for every search.

Load the index once, then reuse it.

---

## 9.2 `_accumulate_scores(self, query_tokens)`

### Responsibility

Calculates the total score of each document for the query.

It uses the inverted index to find the contribution of every query term.

**Example:**

Query:

```python
["python", "programming"]
```

Inverted index:

```python
{
    "python": {
        "doc_1": 0.85,
        "doc_2": 0.42
    },
    "programming": {
        "doc_1": 0.73,
        "doc_3": 0.65
    }
}
```

The method adds the contributions:

```python
{
    "doc_1": 1.58,
    "doc_2": 0.42,
    "doc_3": 0.65
}
```

For `doc_1`:

$$
Score(doc_1)=0.85+0.73=1.58
$$

**Why do we need it?**

A document can contain multiple query terms. We need to add their contributions to get its final score.

---

## 9.3 `search(self, query, top_k=10)`

### Responsibility

The main public retrieval method.

It returns the most relevant `MinimalSource` documents.

### Workflow

1. Receive the query.
2. Tokenize the query.
3. Call `_accumulate_scores()`.
4. Sort documents by score, from highest to lowest.
5. Select the first `top_k` documents.
6. Return the original document objects.

**Example:**

```python
results = bm25.search("python programming", top_k=5)
```

Returns up to five matching document chunks.

---

## 9.4 `search_with_scores(self, query, top_k=10)`

### Responsibility

Works like `search()`, but also returns the score of each document.

**Example:**

```python
results = bm25.search_with_scores("python programming", top_k=5)
```

Possible output:

```python
[
    (document_1, 1.58),
    (document_3, 0.65),
    (document_2, 0.42)
]
```

**Why do we need it?**

It is useful for:

- Testing the BM25 ranking.
- Understanding why a document was retrieved.
- Combining BM25 scores with semantic search scores in hybrid retrieval.

---

# 10. Complete Retrieval Diagram

```mermaid
flowchart TD
    A[User Query] --> B[Tokenizer]
    B --> C[Query Tokens]
    C --> D[_accumulate_scores]
    E[Inverted Index in Memory] --> D
    D --> F[Document Scores]
    F --> G[Sort Descending]
    G --> H[Select Top K]
    H --> I[Document IDs]
    J[Documents in Memory] --> K[Retrieve Original Documents]
    I --> K
    K --> L[MinimalSource Results]
```

Notice that retrieval does not calculate BM25 contributions again.

It only retrieves the saved contributions and adds them together.

---

# 11. How Everything Works Together

The complete system has two phases.

## Phase A: Indexing

This phase happens when we create or rebuild the index.

```mermaid
sequenceDiagram
    participant App as Application
    participant BM25
    participant Tokenizer
    participant Storage as IndexStorage

    App->>BM25: build_index(documents)
    BM25->>Tokenizer: tokenize(document.text)
    Tokenizer-->>BM25: tokens
    Note over BM25: Calculate TF, DF, avgdl, IDF, normalization and contributions
    BM25->>Storage: save_documents(documents)
    BM25->>Storage: save_inverted_index(inverted_index)
    Storage-->>BM25: Saved
    BM25-->>App: Index built
```

## Phase B: Retrieval

This phase happens whenever a user sends a search query.

```mermaid
sequenceDiagram
    participant App as Application
    participant BM25
    participant Tokenizer
    participant Storage as IndexStorage

    App->>BM25: load_index()
    BM25->>Storage: load_documents()
    Storage-->>BM25: Documents
    BM25->>Storage: load_inverted_index()
    Storage-->>BM25: Inverted index

    App->>BM25: search(query, top_k)
    BM25->>Tokenizer: tokenize(query)
    Tokenizer-->>BM25: Query tokens
    Note over BM25: Accumulate contributions and rank documents
    BM25-->>App: Top K MinimalSource results
```

---

# 12. Final Method Reference

This table summarizes all methods and their responsibilities.

## Tokenizer

| Method | Responsibility |
|---|---|
| `__init__` | Initialize tokenizer settings |
| `tokenize` | Convert text into tokens |

## IndexStorage

| Method | Responsibility |
|---|---|
| `__init__` | Initialize storage directory |
| `save_documents` | Save original documents |
| `save_inverted_index` | Save BM25 contributions |
| `load_documents` | Load original documents |
| `load_inverted_index` | Load BM25 contributions |
| `exists` | Check whether index files exist |

## BM25

| Method | Responsibility |
|---|---|
| `__init__` | Initialize BM25 settings and dependencies |
| `_calculate_tf` | Calculate term frequency |
| `_calculate_df` | Calculate document frequency |
| `_calculate_avgdl` | Calculate average document length |
| `_calculate_idf` | Calculate inverse document frequency |
| `_calculate_normalization` | Calculate length normalization |
| `_calculate_contribution` | Calculate BM25 contribution |
| `build_index` | Build and save the index |
| `load_index` | Load index into memory |
| `_accumulate_scores` | Add contributions for query terms |
| `search` | Return top matching documents |
| `search_with_scores` | Return documents with their scores |

---

# 13. Important Design Decisions

1. **Use `MinimalSource` as the original document model.** Store its data in JSON and restore it when loading the index.
2. **Use `str(document.id)` as the document ID** in the dictionaries.
3. **Calculate BM25 contributions during indexing**, not during retrieval.
4. **Keep the index in memory** after calling `load_index()`.
5. **Do not create a separate retriever class yet.** The retrieval methods belong inside `BM25`.
6. **Do not remove stop words or apply stemming initially.** Start with lowercase tokenization and test the basic implementation first.
7. **Handle edge cases:** empty documents, empty queries, missing index files, and `top_k <= 0`.

## Final Idea

The most important concept is:

**Indexing calculates and stores the information. Retrieval uses that information to find the best documents.**

This separation is what makes the BM25 search engine efficient and easy to maintain.
