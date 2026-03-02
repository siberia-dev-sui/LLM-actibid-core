from pydantic import BaseModel, Field

class AgentQuery(BaseModel):
    query: str = Field(
        ..., 
        min_length=2, 
        max_length=1000, 
        description="The natural language or strict payload query from the MCP Agent"
    )
    agent_id: str = Field(
        ..., 
        min_length=3, 
        max_length=50, 
        pattern=r"^[a-zA-Z0-9_-]+$", 
        description="Alphanumeric agent identifier"
    )

class QueryResponse(BaseModel):
    status: str
    message: str
    request_id: str
