# SignTalk AI — System Architecture

## Overview

SignTalk AI uses a modular microservice architecture. Each service is independently deployable, containerized, and horizontally scalable.

## Component Diagram

```mermaid
flowchart LR
    subgraph Client
        CAM[Webcam / IP Camera]
        UI[React Dashboard]
    end

    subgraph Gateway
        API[FastAPI Gateway :8000]
    end

    subgraph Services
        VS[Vision Service :8001]
        RS[Recognition Service :8002]
        LS[LLM Service :8003]
        TS[TTS Service :8004]
        TR[Translation Service :8005]
    end

    subgraph Data
        PG[(PostgreSQL)]
        REDIS[(Redis Cache)]
    end

    subgraph Monitoring
        PROM[Prometheus]
        GRAF[Grafana]
    end

    CAM --> UI
    UI <-->|WebSocket / REST| API
    API --> VS
    API --> RS
    API --> LS
    API --> TS
    API --> TR
    API --> PG
    API --> REDIS
    VS --> RS
    API --> PROM
    PROM --> GRAF
```

## Data Flow (Real-Time Translation)

1. **Capture** — Frontend streams video frames via WebSocket or backend captures via OpenCV.
2. **Hand Detection** — Vision service runs MediaPipe Hands, extracts 21 landmarks per hand.
3. **Sign Recognition** — Recognition service classifies landmarks into ISL signs (A–Z, words, phrases).
4. **Word Buffering** — Gateway accumulates recognized words with debounce (pause detection).
5. **Sentence Generation** — LLM service converts raw word sequence into natural grammar.
6. **Translation** — Translation service converts English output to Hindi/Kannada/Malayalam.
7. **TTS** — TTS service generates audio; frontend plays via audio element.
8. **Persistence** — Conversation history stored in PostgreSQL.

## Service Responsibilities

| Service | Port | Responsibility |
|---------|------|----------------|
| API Gateway | 8000 | Auth, routing, WebSocket, history, orchestration |
| Vision | 8001 | Frame capture, MediaPipe hand landmarks |
| Recognition | 8002 | ISL sign classification (TensorFlow) |
| LLM | 8003 | Sentence generation via Llama 3 / OpenAI |
| TTS | 8004 | Speech synthesis (pyttsx3 / gTTS) |
| Translation | 8005 | Multi-language translation |

## Communication Patterns

- **REST** — CRUD operations, file uploads, history queries
- **WebSocket** — Real-time frame streaming and sign detection events
- **Internal HTTP** — Service-to-service calls via Docker network

## Non-Functional Design

| Requirement | Approach |
|-------------|----------|
| Latency < 1s | Frame skip, model quantization, Redis caching |
| Scalability | Stateless services, K8s HPA |
| Offline mode | Local Ollama + on-device TensorFlow Lite |
| Monitoring | Prometheus metrics, Grafana dashboards |
| Security | JWT auth, CORS, env-based secrets |

## Emergency Mode

Predefined gesture sequences trigger immediate alerts:

| Gesture Sequence | Action |
|------------------|--------|
| HELP + HELP + HELP | Emergency alert with location |
| DOCTOR + QUICK | Medical emergency notification |
| POLICE + HELP | Security alert |

## Deployment Targets

- **Development** — Docker Compose (all services)
- **Staging/Production** — Kubernetes with Helm charts
- **CI/CD** — GitHub Actions (test → build → push → deploy)
