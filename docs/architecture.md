# Architecture and trust boundaries

![Architecture overview](architecture.svg)

```mermaid
sequenceDiagram
    actor Caller
    participant API
    participant ACL as Access policy
    participant NeMo as NeMo Guardrails
    participant Search as Authorized search
    participant Model as Inference
    participant HardRAG
    participant Audit
    Caller->>API: POST /ask + API key
    API->>ACL: Bind key to role
    API->>NeMo: Input check
    NeMo-->>API: passed or blocked
    ACL->>Search: Filter document classes
    Search->>Model: Only authorized excerpts
    Model-->>API: Candidate answer
    API->>NeMo: Output check
    NeMo-->>API: passed or blocked
    opt HARDRAG_URL configured
      API->>HardRAG: query + excerpts + answer
      HardRAG-->>API: is_valid + inference_id
    end
    API->>Audit: Decision metadata, no raw question
    API-->>Caller: Answer or blocked status
```

## Design decisions

1. **Role comes from the API key**, not the JSON request. A caller cannot request the `finance` role by changing a field.
2. **Search filters before inference.** Unauthorized documents never reach the model or HardRAG.
3. **NeMo Guardrails checks input and output.** The adapter calls `/v1/checks` with the `portfolio` config. A block withholds the answer. The example self-check prompts require evaluation.
4. **HardRAG is a separate validation service.** The adapter uses its existing `/validate` contract and passes `X-API-KEY` plus `X-Tenant-ID`. When configured, a validation failure blocks the answer.
5. **Demo inference is deterministic.** It returns an excerpt and proves the routing path. NIM mode calls NVIDIA hosted Chat Completions, using authorized synthetic excerpts only.
6. **Audit writes are required.** The local JSONL file records decision metadata, NeMo status and a question digest. The digest is not anonymization and may still be sensitive for low-entropy inputs; production systems need a reviewed retention and access policy.

## Threat model and limits

| Threat | Implemented control | Residual risk |
|---|---|---|
| Caller asks for restricted data | Key-bound role and pre-inference document filter | Static, synthetic document store only |
| Direct prompt injection | Small deterministic pattern filter | Easy to evade; use HardRAG and stronger evaluation for experiments |
| PII in request or response | Regex block on common email/phone shapes | Incomplete detection; no legal compliance claim |
| Unsupported answer | Optional HardRAG validation | HardRAG model evaluation quality must be measured separately |
| Validator unavailable | Fail closed with HTTP 503 | Availability falls with validator |
| NeMo unavailable | Fail closed with HTTP 503 | Availability falls with guardrail service |
| Audit storage unavailable | Fail closed with HTTP 503 | Local file is neither tamperproof nor durable in example Kubernetes manifest |

The Kubernetes example uses `emptyDir`; audit events disappear when the pod is replaced. It illustrates container security and probes, not a production audit architecture. Use durable storage, centralized logging, TLS, secret management, network policies, rate limits and identity integration before any real data.

## HardRAG contract

The adapter was based on the inspected `backend/app/main.py` implementation: `POST /validate` accepts `query`, `retrieved_chunks`, `llm_output`, and `enable_correction`; it requires authentication and tenant context. The adapter tests exercise accept, reject and unavailable states with a fake validator. They do **not** establish that a live HardRAG deployment or DSPy evaluator is reliable. Run the integration exercise in the README to verify your own deployment.
