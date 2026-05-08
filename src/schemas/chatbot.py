from pydantic import BaseModel, Field




class ChatbotRequest(BaseModel):
    message: str = Field(..., example="What's the occupancy prediction for nearby parking locations?")
    
class ChatbotResponse(BaseModel):
    intent:str = Field(...) 
    response:str = Field(...)
    
    
    