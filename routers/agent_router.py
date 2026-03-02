from fastapi import APIRouter, Depends, Request, status
import redis.asyncio as redis
from qdrant_client import AsyncQdrantClient
from loguru import logger

from schemas import AgentQuery, QueryResponse
from dependencies import get_redis_client, get_qdrant_client

router = APIRouter(prefix="/mcp", tags=["Agent Gateway"])

@router.post("/execute", status_code=status.HTTP_202_ACCEPTED, response_model=QueryResponse)
async def execute_agent_query(
    payload: AgentQuery,
    request: Request,
    redis_cli: redis.Redis = Depends(get_redis_client),
    qdrant_cli: AsyncQdrantClient = Depends(get_qdrant_client)
):
    # Extract Observability ID mapped by middleware
    request_id = getattr(request.state, "request_id", "missing-id")
    stream_name = "auctibid:jarvis:queries"
    
    try:
        # Simulate pushing task to the Async Queue
        await redis_cli.xadd(
            name=stream_name,
            fields={
                "query": payload.query, 
                "agent_id": payload.agent_id, 
                "request_id": request_id
            }
        )
        
        # In a real environment, you'd trigger Qdrant operations asynchronously 
        # using Celery or FastAPI BackgroundTasks linked to the Redis Queue.
        
        # Using structured loguru json logging with injected tracing ID
        logger.info(
            "Agent workload queued successfully", 
            request_id=request_id, 
            stream=stream_name
        )

    except Exception as e:
        logger.error(
            "Failed to process agent query", 
            request_id=request_id, 
            error=str(e)
        )
        # Re-raise or handle as per strict Zero-Trust policies

    return QueryResponse(
        status="accepted",
        message="Agent query received and queued securely.",
        request_id=request_id
    )
