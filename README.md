# Nebius-enabled Computer Use Agent

This adapts Anthropic’s **computer-use-demo** to run with a **vision-capable model on Nebius AI Studio** (OpenAI-compatible API).  
The agent reads a live desktop screenshot, asks the model to plan actions, then executes them (click, type, drag, keys) in a Linux desktop you view via noVNC.

---

## Requirements

- **Docker Desktop**
- A **Nebius AI Studio API key** (create in Studio → *API keys*).  
  _Use a Studio API key, not OAuth/JWT or cloud IAM._

---

## Quick Start (Docker, recommended)

From this folder (`computer_use/`):

```bash
# 1) start a container with this code mounted
docker stop compdemo 2>/dev/null || true
docker rm compdemo 2>/dev/null || true

docker run --platform=linux/amd64 --name compdemo -it \
  --entrypoint bash \
  -p 8503:8501 -p 6081:6080 -p 8081:8080 -p 5901:5900 \
  -v "$PWD":/workspace \
  ghcr.io/anthropics/anthropic-quickstarts:computer-use-demo-latest
