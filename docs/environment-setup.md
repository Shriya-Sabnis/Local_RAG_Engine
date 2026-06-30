# Environment Setup Specification

This document defines the required local development environment for the Local RAG Search Engine. It standardizes the runtime, core dependencies, model execution assumptions, and local infrastructure rules before implementation begins.[file:31]

The system is designed as a 100% offline local-machine pipeline. All ingestion, parsing, chunking, embedding generation, vector storage, retrieval, and answer synthesis must run locally without dependence on public network services.[file:31]

## Runtime Requirements

The project environment must satisfy the following baseline requirements derived from the SRS.[file:31]

| Component | Required Version | Purpose |
|---|---|---|
| Python | 3.10+ (64-bit) | Primary implementation language for parsing, chunking, indexing, retrieval, and orchestration.[file:31] |
| Ollama | 0.1.40+ | Local model runtime for embeddings and LLM inference.[file:31] |
| C/C++ compiler | GCC 11+ or Clang 13+ | Required for native extension builds if dependency installation needs local compilation.[file:31] |
| Go | 1.21+ (optional) | Optional only if a future ingestion daemon is implemented in Go; not required for v1.[file:31] |

## Python Environment Policy

The project must use an isolated Python virtual environment so package versions remain controlled and reproducible.[file:31]

### Required setup flow

```bash
python -m venv .venv
source .venv/bin/activate
```

On Windows, the activation command will differ, but the same isolation policy applies.[file:31]

## Core Python Dependencies

The initial SRS names the following core packages for the local ingestion and indexing stack.[file:31]

```bash
pip install watchfiles PyMuPDF langchain-text-splitters chromadb ollama
```

### Package roles

| Package | Role |
|---|---|
| `watchfiles` | Filesystem monitoring for local create, update, and delete events.[file:31] |
| `PyMuPDF` | PDF text extraction for supported PDF ingestion.[file:31] |
| `langchain-text-splitters` | Recursive chunk splitting for the token-based segmentation pipeline.[file:31] |
| `chromadb` | Local persistent vector database for semantic indexing.[file:31] |
| `ollama` | Python interface for local embedding and LLM runtime access.[file:31] |

## Local Model Runtime Assumptions

The project will use Ollama as the default local execution runtime for both embeddings and answer generation.[file:31]

### Embeddings

The SRS sample implementation references an `all-minilm` embedding model and describes a 384-dimension vector schema for that family of embeddings.[file:31] The implementation should therefore assume a local embedding model with stable vector dimensionality and local inference access through Ollama.[file:31]

### Generation model

The SRS references local LLM execution using families such as Llama 3 or Mistral.[file:31] For v1, one quantized local model should be selected and frozen in the decisions document before implementation begins.[file:31]

## Quantization Requirement

The SRS explicitly states that heavily quantized weights should be used to prevent local resource exhaustion, and gives 4-bit GGUF-style quantization as the expected operating mode for an 8B-class model on consumer hardware.[file:31]

### Environment rule

- Prefer quantized local models for answer generation.
- Do not assume full-precision models are available.
- Treat low-memory local execution as the default deployment target.[file:31]

## Hardware Notes

The SRS defines optional hardware acceleration guidance for both NVIDIA CUDA environments and Apple Silicon Metal-backed environments.[file:31]

### NVIDIA path

If the machine has a supported NVIDIA GPU, CUDA Toolkit 12.1+ with compatible cuDNN libraries should be available for acceleration where supported by the local model stack.[file:31]

### Apple Silicon path

If the machine is Apple Silicon based, the environment should remain compatible with the Metal Performance Shaders backend used by the local model runtime where available.[file:31]

### CPU fallback

The system design should remain functionally valid on CPU-only machines, although performance may be reduced relative to the latency targets in the SRS.[file:31]

## Local-Only Execution Rules

The environment must respect the project’s zero-network design boundary.[file:31]

- No production dependency on external APIs.
- No cloud-hosted embedding services.
- No cloud-hosted LLM inference.
- All runtime communication must remain local to the machine.
- Any local service communication must remain within localhost boundaries, consistent with the SRS offline enforcement requirement.[file:31]

## Directory Expectations

The runtime environment assumes the repository contains local folders for configuration, runtime state, logs, cache, and vector persistence. This aligns with the project structure prepared during Stage 0 and supports future recovery and diagnostics requirements.[file:31]

## Implementation Boundary

This document defines environment expectations only. It does not yet install packages, pull models, or validate runtime health. Those actions will happen in later implementation steps after the planning phase is fully frozen.[file:31]