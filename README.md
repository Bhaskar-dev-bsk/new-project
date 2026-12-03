# SIGNVERSE

**Connecting Hands, Empowering Voices...**

Real-time Indian Sign Language (ISL) video translator that converts sign language gestures into grammatically correct sentences with multi-language support and text-to-speech — plus voice-to-sign.

## Architecture

```
Camera → OpenCV → MediaPipe → Sign Recognition → Word Sequence
    → LLM Sentence Generator → Translation → TTS → Web Dashboard
```

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Node.js 20+ (local frontend dev)
- Python 3.11+ (local backend dev)

### Run with Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

| Service    | URL                        |
|------------|----------------------------|
| Frontend   | http://localhost:3000      |
| API        | http://localhost:8000      |
| API Docs   | http://localhost:8000/docs |
| Grafana    | http://localhost:3001      |
| Prometheus | http://localhost:9090      |

### Local Development

```bash
# Backend
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload

# Frontend
cd frontend && npm install && npm run dev
```

## Project Structure

```
signtalk-ai/
├── backend/              # Main FastAPI gateway API
├── frontend/             # React + TypeScript + Tailwind dashboard
├── services/
│   ├── vision-service/       # OpenCV + MediaPipe hand detection
│   ├── recognition-service/  # ISL sign classification (TensorFlow)
│   ├── llm-service/          # Sentence generation (Llama 3 / OpenAI)
│   ├── tts-service/            # Text-to-speech (pyttsx3 / gTTS)
│   └── translation-service/    # Hindi, Kannada, Malayalam
├── database/             # PostgreSQL schema & migrations
├── k8s/                  # Kubernetes manifests
├── monitoring/           # Prometheus & Grafana configs
├── docs/                 # Architecture, API design, implementation plan
└── .github/workflows/    # CI/CD pipelines
```

## Production Deployment

See **[deploy/DEPLOY.md](deploy/DEPLOY.md)** for:

- **VPS** — `docker-compose.prod.yml` + `scripts/deploy-vps.sh`
- **Kubernetes** — [k8s/K8S_SETUP.md](k8s/K8S_SETUP.md) + `scripts/k8s-apply.sh`
- **GitHub Actions CD** — set `DEPLOY_MODE` to `vps` or `k8s`

## Documentation

- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md)
- [API Design](docs/API_DESIGN.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Database Schema](database/schema.sql)

## Features

- Live webcam & IP camera capture
- MediaPipe hand landmark detection (21 points per hand)
- ISL alphabet & common word recognition
- LLM-powered sentence generation
- Multi-language translation (Hindi, Kannada, Malayalam)
- Text-to-speech output
- Conversation history with PDF export
- Real-time subtitles for video calls

## License

MIT
# new-project
