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


Questions: 

Adaptation Process: Explain your thought process for adapting the computer-use-demo script for the Nebius AI API. What were the main challenges?

Answer: My goal was to swap Anthropic calls in computer-use-demo for a Nebius vision model while keeping the same desktop tools (mouse/keyboard/screenshot). I created a task list in my head, and took the necessary steps (with the help of AI). I added a new provider, built a Nebius planner, bridged schemas and more.
My process included a lot of trouble shooting, and I ran into many problems. One problem I ran into often was my server or terminal not responding. Alongside that, I had trouble obtaining the correct key and embedding it into my program; getting and using the correct model ID that had to match Nebius; UI/provider state — Streamlit radio passed strings but the app used enums. 





Evaluation: Imagine you were building this AI agent for real-world use. How would you measure its performance and quality? Describe at least two key metrics.

Answer: Two key metrics that I would use are: 
Task Success Rate: the % of tasks completed correctly. By tracking the task success rate, I can better understand the usefulness and stability of the AI agent.
 Time to Completion:  the time from user request to verified success. Speed is one of the most important aspects of the usability of an AI agent. If tasks take too long, the usability of the agent goes down significantly. 

