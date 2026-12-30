# Embedding space receipt audit

An offline, read-only Python tool for comparing a recorded dense retrieval index contract with a query-side receipt. A vector with the expected width is not necessarily from the expected encoder or preprocessing recipe.

The index contract contains a separately declared document recipe and expected query recipe. The latter is what the observed query is compared against; query and document recipes need not be identical. In an asymmetric encoder the expected artifact identities can also be different.

## Try the fictional examples

Python 3.8+ and its standard library are sufficient. From this directory:

```sh
python3 audit.py example-index.json example-query-match.json
python3 audit.py example-index.json example-query-other-bundle.json
python3 audit.py example-index.json example-query-unknown.json
```

| Case | Status | Exit |
|---|---|---:|
| Recorded query fields agree | RECORDED_MATCH | 0 |
| Different bundle; same width | MISMATCH | 1 |
| Unknown query recipe | UNVERIFIED | 2 |
| Invalid receipt format or read failure | INVALID | 3 |

The fixtures are invented four-dimensional examples. Their repeated-character SHA-256 strings are fictional placeholders, not hashes of actual model files. No embedding, vector database, network request or model runs. Use only non-sensitive receipt data.

## Receipt format (schema 1)

Both root objects require exactly the keys shown in the examples. Unknown data must be explicit JSON null, not omitted or guessed. Nested recipe fields are required; the format accepts only dense spaces and the neutral metric names cosine, dot and l2. They are labels for a documented contract, not an assertion about any engine's internal distance formulas.

- `space_id`: an opaque local identifier for the intended index and named dense vector space. Use only a non-sensitive locally assigned identifier; ASCII letters/digits, dot, underscore or hyphen, 1–64 characters, initial letter/digit.
- `metric`: the metric configured and observed for the intended space.
- `width`: index vector dimension or the actual counted width of the query vector (1–65,536). Do not use batch length.
- `document` and `expected_query`: two recipes saved as part of the index contract. Observe the corresponding query recipe in the query receipt.
- `bundle_sha256`: full lower-case SHA-256 identity of an agreed manifest of immutable encoder artifacts, rather than a mutable model tag. This checker does not fetch hashes, define manifest serialization or validate artifact identity. Use the same documented manifest convention.
- `recipe_sha256`: full lower-case SHA-256 of an agreed canonical non-sensitive recipe descriptor recording encoder method, role routing, pooling, instruction template, tokenization/truncation and other relevant preprocessing. Never hash private text or credentials to create this receipt. This checker does not compute or authenticate that digest; compare only like descriptor conventions.
- `normalized`: record whether the application-side embedding normalization step is configured/observed, as a boolean; not inferred from the metric or from a model name. No norm computation is performed.

A known disagreement takes precedence over unknown fields; the tool lists both. INVALID takes precedence over both, and malformed receipts yield no substantive comparison. The index document recipe is checked for format/completeness but not required to be equal to the query recipe. The output includes field labels only, not receipt values. Inputs are bounded to 32 KiB each, UTF-8 JSON, with duplicate members and non-JSON constants rejected. The tool does not write files.

## Compare with existing tools

- [Qdrant collections](https://qdrant.tech/documentation/manage-data/collections/) document vector size, metric and named vector configurations. This tool reads neither collections nor vector data; it compares recorded application-side evidence before a live diagnostic.
- [Sentence Transformers semantic-search documentation](https://www.sbert.net/examples/sentence_transformer/applications/semantic-search/README.html) recommends separate query/document methods for asymmetric retrieval, which can apply different prompts and routing. Here those recipes are intentionally separate declared fields; no encoder runs.
- [Chroma introduction](https://docs.trychroma.com/docs/overview/introduction) describes customizable embedding models, vector search and metadata filtering. This tool neither creates nor queries collections; it is a small engine-agnostic check on manually exported receipts.

For a concrete local encoder example, our [Qwen3 Embedding 4B setup and vector-width notes](https://aimodelstart.com/en/models/ollama-qwen3-embedding-4b/) explain counting returned values, query instructions and re-embedding when the model build or selected dimensions change. That model is not used by the included tests.

## What a pass does not prove

RECORDED_MATCH means only that the supplied fields agree and are complete. It cannot authenticate hashes, detect dishonest or stale receipts, verify the actual index or query vector, prove space compatibility, compare similarity, determine retrieval quality or authorize changing a production index. If observations are unavailable, retain explicit null (UNVERIFIED) and investigate. A mismatch is evidence to review, not an automatic instruction to rebuild or destroy data. Real compatibility may require inspecting the underlying application and testing its actual retrieval path.

Run the deterministic synthetic tests with `python3 -m unittest -v`. They include all 729 matching/mismatched/unknown combinations across six query fields, malformed inputs, separate query/document recipes and CLI exit codes.

Original code, examples and documentation by AI Model Start with AI assistance, under MIT. AI Model Start maintains the linked setup page. No third-party code/model weights are bundled.
