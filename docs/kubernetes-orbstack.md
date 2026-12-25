# Kubernetes on OrbStack

The local deployment runs the lab and NeMo in separate pods in the `governed-agent-lab` namespace. Ollama and Qwen remain on macOS.

```mermaid
flowchart LR
    C[Caller] --> P[Port forward 8090]
    subgraph K[OrbStack Kubernetes]
      P --> S[Lab service]
      S --> L[Lab pod]
      L --> N[NeMo service and pod]
      L --> A[Audit emptyDir]
    end
    subgraph M[macOS]
      O[Ollama / Qwen 3.5 4B]
    end
    L --> O
    N --> O
```

## Run locally

With the OrbStack Kubernetes context active and Ollama running, build the images and assign local tags from the repository root.

```zsh
docker compose -f compose.ollama.yaml build
docker tag governed-agent-local-lab:latest governed-agent-lab:local
docker tag governed-agent-local-nemo:latest governed-agent-nemo:local
kubectl --context orbstack apply -f deploy/k8s-ollama.yaml
kubectl --context orbstack -n governed-agent-lab rollout status deployment/nemo
kubectl --context orbstack -n governed-agent-lab rollout status deployment/lab
kubectl --context orbstack -n governed-agent-lab port-forward service/lab 8090:8080 --address 127.0.0.1
```

In another terminal, send a synthetic question.

```zsh
curl -s http://127.0.0.1:8090/healthz
curl -s http://127.0.0.1:8090/ask -H 'Content-Type: application/json' -H 'X-API-Key: reader-demo-key-123' -d '{"question":"When must travel receipts be submitted?"}'
```

The local rollout completed for both deployments. A request through the Lab service returned `Within 30 days.` with source `travel-01`. Health reported Ollama and NeMo configured. HardRAG was unconfigured and `validation.is_valid` was null.

The demo key is public and the audit volume uses `emptyDir`, so records disappear when the pod is replaced. The health endpoint reports configuration, and the NeMo probe checks its HTTP server. Neither probe verifies model quality. Use synthetic data for this lab.
