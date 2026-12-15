# TF-IDF and BM25

## 1. TF-IDF (Term Frequency–Inverse Document Frequency)

TF-IDF measures how important a query term is in a document compared with the whole document collection.

### Symbols and Notation

Before looking at the formulas, let's understand the symbols:

| Symbol | Meaning |
|---|---|
| \(t\) | A term (word) from the search query. |
| \(D\) | A document. |
| \(Q\) | The search query. |
| \(N\) | Total number of documents in the collection. |
| \(df(t)\) | Number of documents containing term \(t\). |
| \(TF(t,D)\) | Number of times term \(t\) appears in document \(D\). |
| \(IDF(t)\) | Importance of term \(t\) across the document collection. |
| \(\ln\) | Natural logarithm. |
| \(\sum\) | Summation: add the scores for all query terms. |
| \(\in\) | Means "belongs to" or "is in". |
| \(\times\) | Multiplication. |
| \(|D|\) | Length of document \(D\), usually measured in tokens. |

**Important differences:**

- **TF** counts word occurrences inside one document.
- **df** counts how many documents contain the word.
- **N** counts all documents in the collection.

### Main formulas

**Term Frequency (TF)** — counts how often a term appears in a document.

$$
TF(t,D)=\text{number of occurrences of }t\text{ in }D
$$

**Inverse Document Frequency (IDF)** — gives more weight to terms that appear in fewer documents.

$$
IDF(t)=\ln\left(\frac{N}{df(t)}\right)
$$

In this formula:

- \(N\): Total number of documents.
- \(df(t)\): Number of documents containing term \(t\).
- \(\ln\): Natural logarithm.

**How to read the formula:**

Divide the total number of documents by the number of documents containing the term, then calculate the natural logarithm.

**TF-IDF** — combines the two values.

$$
TFIDF(t,D)=TF(t,D)\times IDF(t)
$$

For a query, add the contribution of each query term:

$$
Score(D,Q)=\sum_{t\in Q}TF(t,D)\times IDF(t)
$$

**How to read this formula:**

Calculate TF-IDF for every query term in a document, then add all the scores together.

### TF-IDF limitations

- **Repeated terms:** Basic TF grows linearly, so frequent repetition keeps increasing the score.
- **Document length:** Basic TF-IDF does not directly normalize for document length.
- **Word meaning:** It matches terms, not meaning; it may not connect "car" with "automobile".

---

## 2. BM25 (Best Matching 25)

BM25 builds on the TF-IDF idea. It still uses **TF** and **IDF**, but changes how they contribute to the score.

### Complete formula

$$
BM25(D,Q)=
\sum_{t\in Q}
IDF(t)\times
\frac{TF(t,D)(k_1+1)}
{TF(t,D)+k_1\left(1-b+b\frac{|D|}{avgdl}\right)}
$$

### BM25-specific symbols

| Symbol | Meaning |
|---|---|
| \(k_1\) | Controls how quickly term frequency saturates. |
| \(b\) | Controls the strength of document-length normalization. |
| \(avgdl\) | Average length of all documents in the collection. |
| \(0.5\) | Smoothing constant in the BM25 IDF formula. |

### Part A: BM25 IDF

A commonly used BM25 IDF formula is:

$$
IDF(t)=
\ln\left(
1+\frac{N-df(t)+0.5}{df(t)+0.5}
\right)
$$

- \(N\): Total number of documents.
- \(df(t)\): Number of documents containing term \(t\).
- \(0.5\): Smoothing constant.
- Rare terms generally receive higher IDF.

### Part B: TF saturation and document length

BM25 adjusts raw TF using:

$$
TF_{\text{adjusted}}=
\frac{TF(t,D)(k_1+1)}
{TF(t,D)+k_1\left(1-b+b\frac{|D|}{avgdl}\right)}
$$

- \(TF(t,D)\): Number of occurrences of term \(t\) in document \(D\).
- \(|D|\): Length of the current document.
- \(avgdl\): Average length of all documents.
- \(k_1\): Controls how quickly TF saturates.
- \(b\): Controls the strength of length normalization.

Common starting values are:

$$
k_1=1.5,\qquad b=0.75
$$

Implementations can use different defaults.

**TF saturation:** More occurrences increase the score, but each additional occurrence has a smaller effect.

**Length normalization:** A document longer than average receives a stronger length adjustment; a shorter document receives a weaker one.

### BM25 example

Let's calculate BM25 step by step using three documents.

**Documents:**

- **D1:** `Python Python is easy to learn`
- **D2:** `Python is used for machine learning`
- **D3:** `Machine learning is useful machine learning is popular`

**Query:** `Python machine learning`

#### Step 1: Calculate TF and document lengths

Count how many times each exact query term appears in each document.

| Term | D1 TF | D2 TF | D3 TF |
|---|---:|---:|---:|
| Python | 2 | 1 | 0 |
| machine | 0 | 1 | 2 |
| learning | 0 | 1 | 2 |

We count exact words, so `learn` in D1 is not the same as `learning`.

Document lengths:

| Document | Length |
|---|---:|
| D1 | 6 |
| D2 | 6 |
| D3 | 8 |

Total number of documents:

$$
N=3
$$

Average document length:

$$
avgdl=\frac{6+6+8}{3}
$$

$$
avgdl\approx 6.67
$$

#### Step 2: Calculate BM25 IDF

Each query term appears in two documents:

$$
df(t)=2
$$

Using the BM25 IDF formula:

$$
IDF(t)=
\ln\left(1+\frac{3-2+0.5}{2+0.5}\right)
$$

$$
IDF(t)=\ln(1.6)\approx 0.470
$$

Therefore, all three query terms have the same IDF.

#### Step 3: Set BM25 parameters

We use:

$$
k_1=1.5,\qquad b=0.75
$$

First, calculate the length adjustment value \(K\):

$$
K=k_1\left(1-b+b\frac{|D|}{avgdl}\right)
$$

For D1 and D2:

$$
K=1.5\left(1-0.75+0.75\frac{6}{6.67}\right)
$$

$$
K\approx 1.3875
$$

For D3:

$$
K=1.5\left(1-0.75+0.75\frac{8}{6.67}\right)
$$

$$
K\approx 1.725
$$

#### Step 4: Calculate adjusted TF

Formula:

$$
TF_{\text{adjusted}}=
\frac{TF(k_1+1)}{TF+K}
$$

For example, Python in D1 has \(TF=2\):

$$
TF_{\text{adjusted}}=
\frac{2(1.5+1)}{2+1.3875}
$$

$$
TF_{\text{adjusted}}\approx 1.476
$$

Repeat this calculation for every query term in every document.

| Term | D1 adjusted TF | D2 adjusted TF | D3 adjusted TF |
|---|---:|---:|---:|
| Python | 1.476 | 1.047 | 0 |
| machine | 0 | 1.047 | 1.342 |
| learning | 0 | 1.047 | 1.342 |

#### Step 5: Calculate final BM25 scores

For each term:

$$
Score(t,D)=IDF(t)\times TF_{\text{adjusted}}
$$

For D1:

$$
Score(D1)=0.470(1.476+0+0)
$$

$$
Score(D1)\approx 0.694
$$

For D2:

$$
Score(D2)=0.470(1.047+1.047+1.047)
$$

$$
Score(D2)\approx 1.476
$$

For D3:

$$
Score(D3)=0.470(0+1.342+1.342)
$$

$$
Score(D3)\approx 1.262
$$

**Final ranking:**

| Rank | Document | BM25 score |
|---:|---|---:|
| 1 | D2 | 1.476 |
| 2 | D3 | 1.262 |
| 3 | D1 | 0.694 |

**Result:** D2 receives the highest score because it matches all three query terms.

---

## 3. TF-IDF vs BM25

| Feature | Basic TF-IDF | BM25 |
|---|---|---|
| Term importance (IDF) | Yes | Yes, commonly a modified formula |
| Term frequency | Raw TF | TF saturation |
| Document length | No direct normalization in the basic formula above | Length normalization |
| Main purpose | Score term importance | Improve relevance ranking |

---

## 4. Mermaid diagram: how they work

```mermaid
flowchart TD
    A["Search Query"] --> B["Tokenization"]
    B --> C["Query Terms"]
    C --> D["Find Matching Documents"]

    D --> E["Calculate TF"]
    D --> F["Calculate N and df(t)"]

    E --> G["TF-IDF"]
    F --> H["Calculate TF-IDF IDF"]
    G --> I["TF × IDF"]
    H --> I
    I --> J["Sum Term Scores"]
    J --> K["Rank Documents"]

    E --> L["BM25"]
    F --> M["Calculate BM25 IDF"]
    L --> N["Calculate K using Document Length"]
    N --> O["Calculate Adjusted TF"]
    M --> P["Adjusted TF × BM25 IDF"]
    O --> P
    P --> Q["Sum Term Scores"]
    Q --> R["Rank Documents"]
```

---

## 5. Key takeaway

- **TF-IDF:** Counts term occurrences and gives more weight to rare terms.
- **BM25:** Uses the same core ideas, but controls the effect of repeated terms and document length.
- Both calculate a score for each document and rank the results.

**Remember:** BM25 is a ranking function, not a semantic search method. It matches query terms; semantic search is a separate approach that can be combined with BM25 in a hybrid RAG system.
