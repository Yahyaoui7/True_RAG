# Project Architecture

This project is a **Retrieval-Augmented Generation (RAG)** system built for querying the `vllm-0.10.1` codebase and documentation. It supports **corpus indexing**, **lexical (BM25) and semantic (ChromaDB) retrieval**, **local LLM answer generation** (`Qwen/Qwen3-0.6B`), **query caching**, **Recall@k evaluation**, a **CLI** (`python-fire`), and a **FastAPI HTTP server**.

---

## 1. High-Level System Architecture

The system is organized into four main stages: **Entry Points**, **Indexing**, **Retrieval & Generation**, and **Evaluation**.

```mermaid
flowchart TB
    subgraph Entry["Entry Points"]
        CLI["CLI (src/__main__.py)"]
        API["FastAPI Server (src/server.py)"]
    end

    subgraph Indexing["1. Indexing Pipeline"]
        RAW["Raw Corpus (data/raw/vllm-0.10.1)"]
        SCAN["scan_files (src/scanner.py)"]
        IDX["Index (src/indexer.py)"]
        CHUNK["Chunkers (python_chunker / markdown_chunker)"]
        BM25_BUILD["BM25.build_index (src/bm25/bm25.py)"]
        STORE["IndexStorage (src/bm25/storage.py)"]
    end

    subgraph Storage["Persisted Artifacts (data/)"]
        MANIFEST["manifest.json"]
        DOCS["documents.json"]
        INV["inverted_index.json"]
        CACHE_FILE["query_cache.json"]
    end

    subgraph RetrievalGen["2. Search & Answer Pipeline"]
        CACHE["Caching (src/caching.py)"]
        SEARCH["Searcher (src/retriever.py)"]
        BM25_SEARCH["BM25.search (src/bm25/bm25.py)"]
        PROMPT["Prompt (src/prompts.py)"]
        GEN["Generate (src/generate.py)"]
    end

    subgraph Eval["3. Evaluation Pipeline"]
        EVAL["Evaluator (src/evaluator.py)"]
        METRICS["Recall@1, 3, 5, 10"]
    end

    CLI -->|index| IDX
    RAW --> SCAN --> IDX
    IDX --> CHUNK --> IDX
    IDX --> MANIFEST
    IDX --> BM25_BUILD --> STORE
    STORE --> DOCS
    STORE --> INV

    CLI -->|search / answer| SEARCH
    API -->|"/search, /answer"| SEARCH
    API -->|"/answer"| CACHE
    CLI -->|answer| CACHE
    CACHE <--> CACHE_FILE

    SEARCH --> BM25_SEARCH
    BM25_SEARCH --> STORE
    SEARCH --> PROMPT --> GEN
    GEN --> CACHE

    CLI -->|evaluate| EVAL --> METRICS
```

---

## 2. Module Breakdown

| Module | Purpose |
| :--- | :--- |
| [src/\_\_main\_\_.py](file:///home/nyahyaou/Desktop/re_RAG/src/__main__.py) | `CLI` class exposed via `fire.Fire(CLI)` with commands: `index`, `search`, `search_dataset`, `answer`, `answer_dataset`, `evaluate`, `serve`. |
| [src/server.py](file:///home/nyahyaou/Desktop/re_RAG/src/server.py) | FastAPI application exposing `GET /search` and `GET /answer`. |
| [src/config.py](file:///home/nyahyaou/Desktop/re_RAG/src/config.py) | Central paths (`RAW_DIR`, `PROCESSED_DIR`, `CACHE_PATH`), BM25 constants (`k1`, `b`, `STOP_WORDS`), and Qwen model settings. |
| [src/models.py](file:///home/nyahyaou/Desktop/re_RAG/src/models.py) | Pydantic schemas: `MinimalSource`, `UnansweredQuestion`, `AnsweredQuestion`, `RagDataset`, `MinimalSearchResults`, `MinimalAnswer`, `StudentSearchResults`, `StudentSearchResultsAndAnswer`. |
| [src/scanner.py](file:///home/nyahyaou/Desktop/re_RAG/src/scanner.py) | `scan_files()` recursively discovers `.py`, `.md`, and `.txt` files under `RAW_DIR`. |
| [src/chunking/](file:///home/nyahyaou/Desktop/re_RAG/src/chunking/__init__.py) | `chunk_python_file()` and `chunk_markdown_file()` split files into `MinimalSource` chunks with character offsets (`first_character_index`, `last_character_index`). |
| [src/indexer.py](file:///home/nyahyaou/Desktop/re_RAG/src/indexer.py) | `Index` manages incremental file hashing/mtime tracking (`manifest.json`), chunking, BM25 index building, and ChromaDB vector storage. |
| [src/bm25/tokenizer.py](file:///home/nyahyaou/Desktop/re_RAG/src/bm25/tokenizer.py) | `Tokenizer` splits identifiers (`snake_case` and `CamelCase`), lowercases tokens, and removes `STOP_WORDS`. |
| [src/bm25/bm25.py](file:///home/nyahyaou/Desktop/re_RAG/src/bm25/bm25.py) | Custom `BM25` implementation computing TF, DF, IDF, length normalization, and top-k document scoring. |
| [src/bm25/storage.py](file:///home/nyahyaou/Desktop/re_RAG/src/bm25/storage.py) | `IndexStorage` saves and loads `documents.json` and `inverted_index.json`. |
| [src/retriever.py](file:///home/nyahyaou/Desktop/re_RAG/src/retriever.py) | `Searcher` runs lexical BM25 search (and supports ChromaDB semantic search + RRF/WSF hybrid fusion). |
| [src/prompts.py](file:///home/nyahyaou/Desktop/re_RAG/src/prompts.py) | `Prompt` loads missing chunk text from disk if needed, truncates context to `MAX_CONTEXT_CHARS` (6000), and formats the prompt. |
| [src/generate.py](file:///home/nyahyaou/Desktop/re_RAG/src/generate.py) | `Generate` loads `Qwen/Qwen3-0.6B` via `transformers` and generates grounded answers for single queries or full datasets. |
| [src/caching.py](file:///home/nyahyaou/Desktop/re_RAG/src/caching.py) | `Caching` normalizes queries (case/whitespace + `top_k`) and persists responses to `query_cache.json`. |
| [src/evaluator.py](file:///home/nyahyaou/Desktop/re_RAG/src/evaluator.py) | `Evaluator` computes `Recall@1`, `Recall@3`, `Recall@5`, and `Recall@10` using character-span IoU (`>= 0.05`). |

---

## 3. Class & Method Relationships

```mermaid
classDiagram
    class CLI {
        +index(max_chunk_size)
        +search(query, k)
        +search_dataset(dataset_path, save_directory, k)
        +answer(query, k)
        +answer_dataset(student_search_results_path, save_directory)
        +evaluate(student_search_results_path, dataset_path)
        +serve(host, port)
    }

    class Index {
        +model: SentenceTransformer
        +collection: Collection
        +manifest: dict
        +build_and_save_from_raw(max_chunk_size)
        +build_lexical_index_and_save(chunks)
        +build_semantic_index(chunks)
        +save_semantic_index(vectors, chunks)
        +is_file_dirty(file_path)
        +remove_removed_files(all_files_path)
        -_chunk_file(path, max_chunk_size)
    }

    class BM25 {
        +tokenizer: Tokenizer
        +storage: IndexStorage
        +documents: dict
        +invert_index: dict
        +build_index(documents)
        +load_index()
        +search(query, top_k)
        -_calculate_tf(tokens)
        -_calculate_df(tokenized_docs)
        -_calculate_idf(df, num_docs)
        -_accumulate_scores(query_tokens)
    }

    class Tokenizer {
        +tokenize(text) list~str~
        +remove_stop_words(tokens) list~str~
        +tokenize_chunks(text) list~str~
    }

    class IndexStorage {
        +save_documents(documents)
        +save_inverted_index(inverted_index)
        +load_documents() dict
        +load_inverted_index() dict
    }

    class Searcher {
        +k: int
        +index: Index
        +lexical_searcha(query) list~dict~
        +semantic_search(query) list~dict~
        +get_resources(query) list~MinimalSource~
        +format_as_student_results(questions) StudentSearchResults
        +rrf_hybrid_retrieval(lexical, semantic)
        +wsf_hybrid_reriever(lexical, semantic)
    }

    class Prompt {
        +load_chunk_text(chunk) str
        +truncate_contexts(contexts, budget) list~str~
        +build_prompt(question, contexts) str
    }

    class Generate {
        +tokenizer: AutoTokenizer
        +model: AutoModelForCausalLM
        +generate_answer(prompt) str
        +answer_dataset(student_result, save_result_path)
    }

    class Caching {
        +cache_path: Path
        +top_k: int
        +get_answer_from_cache(query) str
        +normalize(query) str
        +save_query_and_answer(query, answer)
    }

    class Evaluator {
        +student_result: dict
        +dataset_result: dict
        +check_is_valid(raw_source, student_source) bool
        +check_top_k(raw_source, student_sources, k) bool
        +get_score() dict~int, float~
    }

    CLI --> Index : builds index
    CLI --> Searcher : retrieves sources
    CLI --> Prompt : formats context
    CLI --> Generate : generates answers
    CLI --> Caching : checks/saves cache
    CLI --> Evaluator : computes Recall@k

    Index --> BM25 : builds lexical index
    BM25 --> Tokenizer : tokenizes text & queries
    BM25 --> IndexStorage : reads/writes JSON

    Searcher --> Index : holds ChromaDB & model
    Searcher --> BM25 : runs lexical_searcha

    Generate --> Caching : caches dataset answers
    Generate --> Prompt : builds per-question prompt
```

---

## 4. Data Flow: Indexing vs. Question Answering

### A. Indexing Flow (`make run` / `python -m src index`)

```mermaid
sequenceDiagram
    actor User
    participant CLI as CLI.index
    participant Scan as scan_files
    participant Idx as Index
    participant Chunk as Chunker
    participant BM25 as BM25
    participant Store as IndexStorage

    User->>CLI: python -m src index
    CLI->>Idx: build_and_save_from_raw(max_chunk_size)
    Idx->>Scan: scan_files(RAW_DIR)
    Scan-->>Idx: list of .py, .md, .txt files
    Idx->>Idx: remove_removed_files()
    loop For each file
        Idx->>Idx: is_file_dirty(file_path)
        alt File is new or modified
            Idx->>Chunk: chunk_python_file / chunk_markdown_file
            Chunk-->>Idx: list[MinimalSource]
            Idx->>Idx: save_metadata_file()
        else File unchanged
            Idx->>Idx: reuse cached chunks from manifest
        end
    end
    Idx->>Idx: _save_manifest_file()
    Idx->>BM25: build_index(chunks)
    BM25->>Store: save_inverted_index() & save_documents()
```

### B. Question Answering Flow (`python -m src answer` or `GET /answer`)

```mermaid
sequenceDiagram
    actor User
    participant Entry as CLI.answer / FastAPI
    participant Cache as Caching
    participant Search as Searcher
    participant BM25 as BM25
    participant Prompt as Prompt
    participant Gen as Generate (Qwen3-0.6B)

    User->>Entry: query + k
    Entry->>Cache: get_answer_from_cache(query)
    alt Cache Hit
        Cache-->>Entry: cached answer
        Entry-->>User: return answer
    else Cache Miss
        Entry->>Search: get_resources(query)
        Search->>BM25: search(query, k)
        BM25-->>Search: top-k scored chunks
        Search-->>Entry: list[MinimalSource]
        Entry->>Prompt: build_prompt(query, sources)
        Prompt-->>Entry: truncated context + question
        Entry->>Gen: generate_answer(prompt)
        Gen-->>Entry: answer_text
        Entry->>Cache: save_query_and_answer(query, answer_text)
        Entry-->>User: return answer_text
    end
```

---

## 5. Core Data Models (`src/models.py`)

Every retrieval and evaluation step passes around Pydantic models anchored on `MinimalSource`:

- **`MinimalSource`**: `id`, `text`, `file_path`, `first_character_index`, `last_character_index`
- **`UnansweredQuestion` / `AnsweredQuestion`**: Question text + ground-truth `sources` and `answer`
- **`MinimalSearchResults` / `StudentSearchResults`**: Retrieved `MinimalSource` list per question (`k` results)
- **`MinimalAnswer` / `StudentSearchResultsAndAnswer`**: Retrieved sources plus the generated `answer`
