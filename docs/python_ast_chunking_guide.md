# Python AST Chunking for RAG

## Goal

Build a Python code chunker that understands Python structure. Instead
of splitting code only by characters, use Python's built-in `ast` module
to identify meaningful parts such as functions and classes.

The chunker should:

-   Keep related code together.
-   Avoid splitting in the middle of a function or class when possible.
-   Preserve the original source text exactly.
-   Respect the maximum chunk size when possible.
-   Return the metadata required by the RAG project.

------------------------------------------------------------------------

## 1. Overall architecture

``` mermaid
flowchart TD
    A["Python file (.py)"] --> B["Read source as text"]
    B --> C["Parse with ast.parse()"]
    C --> D["Python AST tree"]
    D --> E["Inspect top-level nodes"]
    E --> F["Group source into logical units"]
    F --> G{"Unit larger than max size?"}
    G -- No --> H["Create one chunk"]
    G -- Yes --> I["Split using smaller AST units"]
    I --> J{"Still too large?"}
    J -- Yes --> K["Use recursive text fallback"]
    J -- No --> L["Create smaller chunks"]
    H --> M["Calculate character offsets"]
    K --> M
    L --> M
    M --> N["Return chunks + metadata"]
```

### What each stage does

1.  **Read source:** load the complete `.py` file as one string.
2.  **Parse:** call `ast.parse(source_code)` to create an AST.
3.  **Inspect:** look at the module's top-level statements.
4.  **Group:** keep classes and functions as logical units. Keep imports
    and module-level statements too.
5.  **Check size:** keep a unit as one chunk if it fits.
6.  **Split large units:** first try smaller structural units, such as
    methods inside a large class. If a unit is still too large, use your
    existing recursive text chunker as a fallback.
7.  **Calculate offsets:** record the exact character range for each
    chunk.
8.  **Return:** create the same source/metadata structure used by the
    rest of your RAG pipeline.

------------------------------------------------------------------------

## 2. UML-style component diagram

``` mermaid
classDiagram
    class PythonChunker {
        +chunk(source_code, file_path, max_size)
        -parse_source(source_code)
        -extract_units(tree, source_code)
        -split_large_unit(unit)
        -build_metadata(text, start, end, file_path)
    }

    class ASTParser {
        +parse(source_code)
    }

    class UnitExtractor {
        +extract_top_level_units(tree, source_code)
    }

    class SizeHandler {
        +split_if_needed(unit, max_size)
    }

    class MetadataBuilder {
        +build(text, file_path, start, end)
    }

    PythonChunker --> ASTParser
    PythonChunker --> UnitExtractor
    PythonChunker --> SizeHandler
    PythonChunker --> MetadataBuilder
```

This diagram shows the responsibilities. You do not need to create a
separate Python class for every box. You can begin with simple functions
in one file and separate them later if the code becomes large.

------------------------------------------------------------------------

## 3. How the AST represents Python code

Example input:

``` python
import math

def greet(name):
    print("Hello", name)

class Calculator:
    def add(self, a, b):
        return a + b
```

A simplified AST structure looks like this:

``` mermaid
flowchart TD
    A["Module"] --> B["Import: math"]
    A --> C["FunctionDef: greet"]
    A --> D["ClassDef: Calculator"]
    D --> E["FunctionDef: add"]
```

Important points:

-   `Module` represents the whole file.
-   `tree.body` contains the statements directly inside the module.
-   `FunctionDef` represents a normal function.
-   `AsyncFunctionDef` represents an async function.
-   `ClassDef` represents a class.
-   A class's methods are inside `ClassDef.body`.

**Important:** `ast.walk(tree)` visits all nodes, including methods
inside classes. If you create a chunk for the class and another chunk
for each method, the content will overlap. For your first version,
inspect `tree.body` and keep each class as one unit.

------------------------------------------------------------------------

## 4. Python AST tools to learn

Use Python's built-in `ast` module. Do not write your own Python parser.

  ---------------------------------------------------------------------------------
  Tool                                          Purpose
  --------------------------------------------- -----------------------------------
  `ast.parse(source_code)`                      Parse source code and create the
                                                AST

  `tree.body`                                   Get top-level statements

  `ast.FunctionDef`                             Identify normal functions

  `ast.AsyncFunctionDef`                        Identify async functions

  `ast.ClassDef`                                Identify classes

  `ast.get_source_segment(source_code, node)`   Get source text for an AST node

  `node.lineno`                                 Starting line number of a node

  `node.end_lineno`                             Ending line number of a node
  ---------------------------------------------------------------------------------

Line numbers are not character offsets. Your RAG metadata uses character
positions, so you must convert line positions into character offsets
before creating metadata.

Also, decorators need special care: the `lineno` of a function or class
can start at `def` or `class`, while decorators appear before it. Later,
make sure your extraction includes decorators such as `@staticmethod` or
`@dataclass`.

------------------------------------------------------------------------

## 5. Recommended chunking policy

Start with this simple policy:

  -----------------------------------------------------------------------
  Python content                      First-version behavior
  ----------------------------------- -----------------------------------
  Imports and module-level statements Keep together in a module-level
                                      chunk where possible

  Top-level function                  One chunk

  Top-level async function            One chunk

  Class                               One chunk, including its methods

  Very large function or class        Split into smaller structural units

  Still too large                     Use the existing recursive text
                                      chunker as a fallback
  -----------------------------------------------------------------------

Do not create one chunk per line or per comma. Those splits can break
Python expressions and reduce useful context.

### Oversized classes

For a large class, a later improvement is to split it into:

-   The class header and class-level statements.
-   Individual methods.
-   Any nested classes or functions, handled carefully.

Remember that a method chunk may need class context. You can later add
the class name or class header to the method's metadata or text.

### Oversized functions

For a large function, first check whether it contains meaningful nested
functions. If not, use your recursive text chunker as a fallback. A text
fallback may split syntax, so treat it as a last option.

------------------------------------------------------------------------

## 6. Implementation steps

Follow these steps in order. Test each step before moving to the next
one.

### Step 1 --- Learn the AST

Create a small practice file and experiment with:

\`\`\`python import ast

source_code =
