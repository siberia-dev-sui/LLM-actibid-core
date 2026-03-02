import os
import sys
import asyncio
import redis.asyncio as redis
from loguru import logger

# Add the parent directory to sys.path so we can import from core and schemas
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import settings

# Structured JSON logging for the Worker
logger.remove()
logger.add(sys.stdout, format="{message}", serialize=True, level="INFO")

# Redis Stream Config
STREAM_NAME = "auctibid:jarvis:queries"
# Consumer Group allows multiple workers to share the load without processing the same message twice
GROUP_NAME = "jarvis_worker_group"
# Unique ID for this specific worker instance (useful if running multiple replicas)
CONSUMER_NAME = f"worker-{os.getpid()}"

async def init_redis_group(redis_client: redis.Redis):
    """Ensure the consumer group exists before trying to read from it."""
    try:
        # Mkstream=True creates the stream if it doesn't exist
        await redis_client.xgroup_create(
            name=STREAM_NAME, groupname=GROUP_NAME, id="$", mkstream=True
        )
        logger.info(f"Consumer Group '{GROUP_NAME}' created or verified.")
    except redis.exceptions.ResponseError as e:
        if "BUSYGROUP Consumer Group name already exists" not in str(e):
            logger.error(f"Failed to create consumer group: {e}")
            raise

async def process_message(redis_client: redis.Redis, stream: str, message_id: str, fields: dict):
    """Simulate robust processing of the agent workload."""
    request_id = fields.get("request_id", "missing-id")
    agent_id = fields.get("agent_id", "unknown-agent")
    query = fields.get("query", "")

    logger.info(
        "Worker Started Processing Task",
        request_id=request_id,
        agent_id=agent_id,
        stream_id=message_id,
        status="processing"
    )

    try:
        # ---------------------------------------------------------
        # FASE 3/4 PLACEHOLDER: Here is where we will:
        # 1. Take the `query`
        # 2. Search Qdrant for vector context
        # 3. Call the Local LLM (OpenClaw / GLM-5)
        # ---------------------------------------------------------
        logger.debug(f"Simulating heavy lifting for query: '{query}'")
        await asyncio.sleep(2) # Simulating AI processing time
        
        # Once successfully processed, acknowledge the message so it's removed from the Pending list
        await redis_client.xack(stream, GROUP_NAME, message_id)
        
        logger.info(
            "Worker Successfully Completed Task",
            request_id=request_id,
            stream_id=message_id,
            status="success",
            latency_simulated_sec=2.0
        )
        
    except Exception as e:
         logger.error(
            "Worker Failed to Process Task",
            request_id=request_id,
            stream_id=message_id,
            error=str(e),
            status="failed"
        )
         # We DO NOT send XACK here. The message stays in the Pending Entries List (PEL) 
         # so another worker can retry it later using XCLAIM. (Zero-Trust Resilience)

async def main():
    logger.info("Initializing Jarvis Phase 2 Async Worker...")
    
    redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
    
    # Ensure our Zero-Trust infrastructure is ready to receive
    await init_redis_group(redis_client)
    
    logger.info(f"Worker {CONSUMER_NAME} is listening on {STREAM_NAME}...")

    try:
        while True:
            # Block for up to 5 seconds waiting for new messages
            # ">" means "give me messages that have never been delivered to any consumer in this group"
            messages = await redis_client.xreadgroup(
                groupname=GROUP_NAME,
                consumername=CONSUMER_NAME,
                streams={STREAM_NAME: ">"},
                count=1, # Process one at a time for safe Zero-Trust handling
                block=5000 
            )

            if messages:
                for stream, message_list in messages:
                    for message_id, fields in message_list:
                        # Process each message reliably
                        await process_message(redis_client, stream, message_id, fields)
            else:
                # No new messages, worker is idle
                pass

    except asyncio.CancelledError:
        logger.info("Worker gracefully shutting down...")
    finally:
        await redis_client.aclose()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Worker stopped by user.")
