# AuctiBid Jarvis AI Core

## Project Overview
Jarvis AI Core is the centralized intelligence and orchestration layer for the AuctiBid B2B auction platform. It implements a Zero-Trust architecture designed for secure, high-performance, on-premise deployments (Hetzner Bare-Metal).

The system handles secure agent query ingestion, asynchronous task queueing via Redis, and background processing for heavy LLM and Vector RAG workloads.

## Core Architecture
The architecture is divided into three primary layers:

### 1. Ingress API Gateway (FastAPI)
- **Zero-Trust Validation:** Strict Pydantic V2 models enforce regex-based sanitization of all incoming payloads.
- **Asynchronous Design:** Implements a fire-and-forget pattern, returning HTTP 202 Accepted while offloading tasks to the background queue.
- **Observability:** Distributed tracing via X-Request-ID headers and structured JSON logging for all transactions.

### 2. Message Broker (Redis)
- **Persistence:** Uses Redis Streams with Consumer Groups for reliable message delivery.
- **Resilience:** Implements a Pending Entries List (PEL) to ensure no task is lost even in the event of worker failure.

### 3. Asynchronous Worker (Python)
- **Decoupled Processing:** Consumes tasks from Redis Streams and performs heavy computations (LLM inference, Vector Search).
- **Graceful Handling:** Ensures task acknowledgment only upon successful completion.

## Infrastructure
The system is fully containerized and includes:
- **Redis:** Message broker and real-time data store.
- **Qdrant:** Vector database for Retrieval-Augmented Generation (RAG).
- **Python Worker:** Background task processor.

## Getting Started

### Prerequisites
- Docker and Docker Compose
- Python 3.11+

### Installation
1. Clone the repository.
2. Configure the environment variables in a `.env` file (see `core/config.py`).
3. Start the infrastructure:
   ```bash
   docker compose up -d
   ```

### Running the API
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the FastAPI server:
   ```bash
   uvicorn main:app --reload
   ```

## Testing
The project includes a comprehensive test suite using Pytest. To run the tests:
```bash
pytest test_main.py
```

## Security and Performance Standards
Every component follows the following principles:
- **Security:** All inputs are validated at the perimeter. No internal services communicate directly over exposed HTTP ports; all hand-offs occur via the message broker.
- **Performance:** Asynchronous I/O is used throughout to maintain sub-millisecond latency on the API Gateway.
- **Observability:** Structured JSON telemetry is provided for integration with enterprise monitoring stacks (ELK/Datadog).
