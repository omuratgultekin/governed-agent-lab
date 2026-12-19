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

> **Status:** local demo and 12 offline tests verified, including mocked NIM and NeMo HTTP contracts. Live NIM, NeMo, HardRAG and Kubernetes operation have not been measured. This is a portfolio lab, not a customer deployment or compliance certification.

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

```bash
export LAB_KEYS_JSON='{"reader-demo-key-123":"reader"}'
docker compose up --build
```

`deploy/k8s.yaml` is a learning manifest for a single local replica. It has health probes, resource limits, non-root execution and a read-only root filesystem. Its `emptyDir` audit storage is ephemeral; see [architecture and limitations](docs/architecture.md) before adapting it for real use.

## Learning path

1. Run the three local API calls and identify where each decision is made.
2. Add a synthetic document with a new classification. Write a test showing that unauthorized roles cannot retrieve it.
3. Simulate HardRAG accept, reject and outage; explain why an outage blocks the answer.
4. Connect a real model and compare the candidate answer with the cited excerpt.
5. Write a one-page customer scenario: data location, identity, retention, observability and failure handling. Label unimplemented controls clearly.

See [architecture](docs/architecture.md) and [LinkedIn draft](docs/linkedin-post.md).

## Scope and honesty

This lab demonstrates an architecture and focused behavior checks. Regex filters and self-check prompts are incomplete; the local audit file is not immutable; the demo model is a fixture; and no live NIM/NeMo/HardRAG accuracy or Kubernetes operation is measured by the included tests. Add evidence before making broader claims.

MIT licensed; see [LICENSE](LICENSE).
