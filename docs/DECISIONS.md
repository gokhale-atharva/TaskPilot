# Implementation decisions

Electron and React/TypeScript share a local renderer with the preview. Electron provides globalShortcut, signed Windows distribution support, and a Node main process that owns the Python child and its session secret. This Windows build host already has Node and Chromium and lacks the Rust toolchain. The packaged app serves local assets and communicates with its sidecar on IPv4 loopback.

## Local engines

The role names resolve through a configurable profile file. These are starting hypotheses for Windows hardware, pending comparative local task benchmarks. Inference uses a single role at a time with a bounded context. Disk download size alone does not predict available working memory.

- Planner uses Qwen3.5 at 2B, 4B or 9B. Its local tags cover several memory budgets. [Ollama model sizes](https://ollama.com/library/qwen3.5/tags)
- Executor uses MiniCPM-V 4.6 1B on Lite, Qwen3-VL 4B on Standard and 8B on Power. Qwen3-VL documents GUI grounding. The newer small MiniCPM variant is an economical OCR/vision candidate compared with the older 8B family. [Qwen3-VL](https://ollama.com/library/qwen3-vl) · [MiniCPM-V](https://ollama.com/library/minicpm-v) · [MiniCPM-V 4.6](https://ollama.com/library/minicpm-v4.6)
- Verifier starts with Qwen3.5 0.8B or 2B for short structured judgments after deterministic checks. Qwen4's 35B local tag requires about 36–37GB for weights alone, making it a poor default for this app. [Qwen3.5 tags](https://ollama.com/library/qwen3.5/tags) · [Qwen4 tags](https://ollama.com/library/qwen4/tags)
- Every inference request uses an Ollama JSON schema and local validation. One repair request is allowed. Model names must resolve to a local GGUF manifest. There is no hosted inference adapter. [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)

