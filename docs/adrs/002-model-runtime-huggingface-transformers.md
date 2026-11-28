# 002. Model Runtime — Hugging Face Transformers

## Status
Proposed

## Context
The requirement mandates using `dslim/bert-base-NER` "as-is" without modification. This model is published on Hugging Face in the Transformers library format. The decision register (DEC-003) listed the model runtime framework as "Open for architecture decision." Three main options exist for running a BERT-based NER model:

1. **Hugging Face `transformers`** — the model's native format. The `pipeline()` API provides a high-level interface for NER inference.
2. **ONNX Runtime** — requires converting the model to ONNX format. Potentially faster inference, but conversion is not guaranteed to preserve accuracy.
3. **spaCy** — popular NLP library with NER capabilities, but `dslim/bert-base-NER` is not a spaCy model. Would require conversion and a separate pipeline configuration.

The requirement states "first release uses the pretrained model `dslim/bert-base-NER` as it is" (§2 Business Objective). Converting the model to another format (ONNX, spaCy) changes the model — it is no longer "as-is."

## Decision
**Hugging Face `transformers` library** as the model runtime. The model is loaded using `pipeline("ner", model="dslim/bert-base-NER")` at application startup, and reused for all extraction requests. The model is cached locally in `models/` after first download, so subsequent restarts load from disk rather than re-downloading.

The `pipeline()` API is used (not raw `AutoModelForTokenClassification`) because it handles tokenization, batching, and entity group aggregation automatically — reducing implementation complexity and the surface area for bugs.

## Alternatives Considered
| Option | Why not chosen |
| --- | --- |
| **ONNX Runtime** | Requires model conversion (violates "as-is" mandate). Conversion may introduce accuracy drift. ONNX would need a separate conversion step, model versioning, and validation that converted output matches original output. Added complexity for uncertain performance benefit on CPU. |
| **spaCy** | `dslim/bert-base-NER` is not a spaCy model. Conversion requires retraining or format translation, losing the "as-is" guarantee. spaCy's NER pipeline is designed for spaCy-trained models. |
| **TorchScript** | Requires tracing or scripting the model. Same conversion risk as ONNX. TorchScript is designed for deployment optimisation, not for "as-is" usage. |
| **GPU inference (CUDA)** | Not assumed available. The design must work on CPU-only hosts. GPU inference is an optional optimisation if the target hardware has a compatible GPU and the 30-second target cannot be met on CPU. |

## Consequences
- **Easier**: No model conversion step. The model is loaded from Hugging Face (or local cache) and used directly. The `pipeline()` API handles tokenization and entity grouping. Full compatibility with the model's documented output format.
- **Harder**: The `transformers` library has significant dependencies (torch, tokenizers, safetensors) totaling ~1-2 GB installed. The loaded model uses ~440 MB of RAM. CPU inference is slower than GPU.
- **Trade-off accepted**: Large dependency footprint and memory usage are accepted as the cost of using the model "as-is." The 30-second extraction target (NFR-PERF-001) is benchmarked against actual CPU performance; if it cannot be met, model quantisation or a smaller model variant becomes a future consideration (out of scope for first release).

## Related
- Requirement(s): DEC-003 (Model runtime framework), FR-005 (automatic extraction), FR-006 (entity attributes), FR-009 (extraction traceability)
- ADR-001: Backend Framework — Python with FastAPI (prerequisite)
- ADR-003: Deployment Topology (model download, model cache path)
- Governance: `integration-style-requires-adr` (model integration is a significant integration style decision)
