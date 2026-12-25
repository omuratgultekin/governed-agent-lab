# Governed Agent Lab

![Architecture](docs/architecture.svg)

A runnable, educational reference project for an AI governance solution architect portfolio. It combines **key-bound access control**, authorized retrieval, NVIDIA hosted NIM inference, NeMo Guardrails input/output checks, **HardRAG** response validation, and decision audit events. All bundled documents are synthetic.

## Request flow

```mermaid
sequenceDiagram
    actor Caller
    participant API
    participant Policy as Access policy
    participant NeMo as NeMo Guardrails
    participant Search as Authorized search
    participant Model as Inference
    participant HardRAG
    participant Audit
    Caller->>API: POST /ask + API key
    API->>Policy: Bind key to role
    API->>NeMo: Check user input
    NeMo-->>API: passed or blocked
    Policy->>Search: Filter document classes
    Search->>Model: Authorized excerpts only
    Model-->>API: Candidate answer
    API->>NeMo: Check candidate output
    NeMo-->>API: passed or blocked
    opt HARDRAG_URL configured
        API->>HardRAG: Query + excerpts + answer
        HardRAG-->>API: is_valid + inference_id
    end
    API->>Audit: Decision metadata, no raw question
    API-->>Caller: Answer or blocked status
```

See [architecture and trust boundaries](docs/architecture.md) for the full design and its limits.

> **Status:** Ollama and NeMo ran together in OrbStack Kubernetes, and 13 offline tests passed. The live Kubernetes request returned an authorized answer. NIM and HardRAG have offline contract coverage; their live integration remains unverified. This is a portfolio lab, not a customer deployment or compliance certification.

## What you can learn

- Why retrieval authorization must happen before a model sees a document.
- How a validator gates a candidate answer and what fail-closed behavior costs.
- The difference between a deterministic demo, a real inference endpoint and a measured evaluator.
- How to state security controls together with their limitations.

## Run in 3 minutes

Requires Python 3.11+. No runtime packages or network calls are needed for demo mode.

```bash
export LAB_KEYS_JSON='{"reader-demo-key-123":"reader","employee-demo-key-123":"employee","finance-demo-key-123":"finance"}'
python3 -m governed_agent.server
```

In another terminal:

```bash
curl -s http://127.0.0.1:8080/healthz
curl -s -X POST http://127.0.0.1:8080/ask -H 'Content-Type: application/json' -H 'X-API-Key: reader-demo-key-123' -d '{"question":"When must travel receipts be submitted?"}'
curl -s -X POST http://127.0.0.1:8080/ask -H 'Content-Type: application/json' -H 'X-API-Key: reader-demo-key-123' -d '{"question":"What is the quarterly budget?"}'
```

The first request returns source `travel-01` with `validation.is_valid: null`, because HardRAG is not configured. The second gets `404 no_authorized_source`; the finance-only document never reaches inference. `audit.jsonl` contains decision metadata, not raw questions.

Run the offline suite:

```bash
python3 -m unittest discover -s tests -v
```

## Local Ollama demo

With Ollama running on `127.0.0.1:11434` and `qwen3.5:4b` installed, run the lab locally.

```zsh
unset MODEL_URL NEMO_URL HARDRAG_URL
export INFERENCE_PROVIDER=ollama
export OLLAMA_MODEL=qwen3.5:4b
export LAB_KEYS_JSON='{"reader-demo-key-123":"reader"}'
python3 -m governed_agent.server
```

Use the `/ask` examples above in another terminal. The lab filters documents by role and records decisions in `audit.jsonl`. Without HardRAG, `validation.is_valid` is `null`; without NeMo, its audit fields are `null`. Model errors return 503. To connect the validators, configure their URLs and credentials as described below. Use synthetic data only.

### Add NeMo with Ollama, without HardRAG

NeMo 0.25 uses Python 3.11–3.13. From the repository root, with `uv` installed, start its local API in a separate terminal.

```zsh
uv venv --python 3.13 .venv-nemo
uv pip install --python .venv-nemo/bin/python 'nemoguardrails[server]==0.25.0'
.venv-nemo/bin/python -m governed_agent.nemo_server
```

With Ollama and the NeMo server running, start the lab in another terminal from the repository root.

```zsh
unset MODEL_URL HARDRAG_URL
export INFERENCE_PROVIDER=ollama OLLAMA_MODEL=qwen3.5:4b
export NEMO_URL=http://127.0.0.1:8001 NEMO_CONFIG_ID=ollama-portfolio
export LAB_KEYS_JSON='{"reader-demo-key-123":"reader"}'
python3 -m governed_agent.server
```

NeMo checks input and output using the local model. HardRAG remains unconfigured, so `validation.is_valid` is `null`. Self-check prompts are examples and can make mistakes. Live checks with Qwen passed a travel question and blocked an instruction override during local testing.

## Connect HardRAG

HardRAG's existing `POST /validate` route accepts `query`, `retrieved_chunks`, and `llm_output`. Its API-key authentication expects `X-API-KEY`, and a service identity can use `X-Tenant-ID`. Start your HardRAG instance independently, configure a tenant-bound key there, then set:

```bash
export HARDRAG_URL=http://127.0.0.1:8000
export HARDRAG_API_KEY='your-local-hardrag-key'
export HARDRAG_TENANT=portfolio-lab
python3 -m governed_agent.server
```

Do not commit keys. If HardRAG rejects a candidate answer, `/ask` returns 403 without the answer. If HardRAG is unavailable or malformed, `/ask` returns 503. Run the same `curl` examples and inspect `audit.jsonl` to verify the actual integration. The local HardRAG repository contained uncommitted work when this adapter was designed, so recheck its API if that code changes.

## NVIDIA NIM + NeMo Guardrails + HardRAG

The full path requires a [NVIDIA API key](https://docs.api.nvidia.com/nim/docs/api-quickstart), a running [NeMo Guardrails server](https://docs.nvidia.com/nemo/guardrails/latest/more-deployment-options/using-docker), and your HardRAG service. Never commit keys. Use only synthetic documents in this exercise.

1. Install NeMo Guardrails in a supported Python environment or its container. Run `nemoguardrails server --config=nemo-config --port 8001`. The `portfolio` config uses the hosted NIM model for input and output self-checks. These prompts are examples and require evaluation before real use.
2. Start HardRAG separately and create a tenant-bound service key. See **Connect HardRAG** above.
3. Export the settings and start this lab:

```bash
export LAB_KEYS_JSON='{"reader-demo-key-123":"reader"}'
export NVIDIA_API_KEY='your-nvidia-api-key'
export INFERENCE_PROVIDER=nim
export NIM_MODEL=meta/llama-3.1-8b-instruct
export NEMO_URL=http://127.0.0.1:8001
export HARDRAG_URL=http://127.0.0.1:8000
export HARDRAG_API_KEY='your-hardrag-service-key'
export HARDRAG_TENANT=portfolio-lab
python3 -m governed_agent.server
```

Send the sample `/ask` requests above. A NeMo or HardRAG rejection withholds the answer; an unavailable dependency produces 503. Capture response status, audit metadata and latency for a real evidence report. `/healthz` reports configuration, not dependency readiness. The NeMo server must have its own `NVIDIA_API_KEY` environment variable. The model ID is an example; confirm availability for your NVIDIA account.

## Other OpenAI-compatible inference

Set `MODEL_URL` to an OpenAI-compatible chat completions endpoint, `MODEL_NAME` to its model identifier, and optionally `MODEL_API_KEY`. Example for a local service:

```bash
export MODEL_URL=http://127.0.0.1:8001/v1/chat/completions
export MODEL_NAME=your-local-model
```

The endpoint must accept `messages`, `model`, and `temperature` and return `choices[0].message.content`. The server requires both `HARDRAG_URL` and `NEMO_URL` when `MODEL_URL` is set. The hosted NIM path above uses a fixed NVIDIA endpoint.

## Containers and Kubernetes

### OrbStack with local Ollama and NeMo

Start Ollama on the Mac with `qwen3.5:4b` installed, then run from the repository root.

```zsh
docker compose -f compose.ollama.yaml up --build -d --wait
curl -s http://127.0.0.1:8088/healthz
curl -s http://127.0.0.1:8088/ask -H 'Content-Type: application/json' -H 'X-API-Key: reader-demo-key-123' -d '{"question":"When must travel receipts be submitted?"}'
```

The lab and NeMo run in separate containers. Both reach Ollama on the Mac through `host.docker.internal:11434`. Lab is available on port 8088 and NeMo on 8008. HardRAG is unconfigured, so the response reports `validation.is_valid: null`. This Compose file uses a public demo key and synthetic documents.

View logs with `docker compose -f compose.ollama.yaml logs -f` and stop the containers with `docker compose -f compose.ollama.yaml down`. The audit volume is retained.

```bash
export LAB_KEYS_JSON='{"reader-demo-key-123":"reader"}'
docker compose up --build
```

[OrbStack Kubernetes deployment](docs/kubernetes-orbstack.md) describes the Lab and NeMo pods, local image tags, port forwarding and the observed response. `deploy/k8s.yaml` is an earlier example for the demo provider. The manifests use ephemeral `emptyDir` audit storage. See [architecture and limitations](docs/architecture.md) before adapting them for real use.

## Learning path

1. Run the three local API calls and identify where each decision is made.
2. Add a synthetic document with a new classification. Write a test showing that unauthorized roles cannot retrieve it.
3. Simulate HardRAG accept, reject and outage; explain why an outage blocks the answer.
4. Connect a real model and compare the candidate answer with the cited excerpt.
5. Write a one-page customer scenario: data location, identity, retention, observability and failure handling. Label unimplemented controls clearly.

See [architecture](docs/architecture.md) and [LinkedIn draft](docs/linkedin-post.md).

## Scope and honesty

This lab demonstrates an architecture and focused behavior checks. Regex filters and self-check prompts are incomplete. The local audit file is not immutable. The included offline tests do not measure model accuracy. The Kubernetes deployment was exercised locally with Ollama and NeMo. NIM and HardRAG still need live integration evidence.

MIT licensed; see [LICENSE](LICENSE).
