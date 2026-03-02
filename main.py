import time
import uuid
import sys
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from loguru import logger

from core.config import settings
from routers.agent_router import router as mcp_router

# Core Observability formatting
logger.remove()
# Output pure structural JSON telemetry for Datadog / ELK
logger.add(sys.stdout, format="{message}", serialize=True, level="INFO")

app = FastAPI(
    title="AuctiBid Jarvis Core - API Gateway",
    description="Zero-Trust Architecture Phase 1 Gateway",
    version="1.0.0"
)

# --- Observability Middleware ---
@app.middleware("http")
async def strict_observability_middleware(request: Request, call_next):
    # Enforce Unique Traceability (X-Request-ID)
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    start_time = time.time()
    
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        
        # Inject Trace ID in headers
        response.headers["X-Request-ID"] = request_id
        
        # Emit centralized JSON telemetry
        logger.info(
            "Gateway Transaction Success",
            request_id=request_id,
            method=request.method,
            path=str(request.url.path),
            status=response.status_code,
            latency_sec=round(process_time, 4),
            client_ip=request.client.host if request.client else "unknown"
        )
        return response
    
    except Exception as exc:
        process_time = time.time() - start_time
        logger.error(
            "Gateway Transaction Failure",
            request_id=request_id,
            method=request.method,
            path=str(request.url.path),
            error=str(exc),
            latency_sec=round(process_time, 4)
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal Server Error", "request_id": request_id}
        )

# --- Routes ---
app.include_router(mcp_router, prefix=settings.api_v1_prefix)

@app.get("/", tags=["Health"])
async def root_health():
    return {"status": "AuctiBid Gateway Operational. Strict Mode Enforced."}
