import uuid
from datetime import datetime
from pydantic import BaseModel, Field,model_validator


class CreditCardAddRequest(BaseModel):
    card_holder_name: str = Field(max_length=255)
    card_number: str = Field(max_length=20)
    exp_month: int = Field(ge=1, le=12)
    exp_year: int = Field(ge=25)
    cvv: str = Field(max_length=4)
    
    @model_validator(mode="after")
    def validate_year(self):
        if not (0 <= self.exp_year <= 99):
            raise ValueError("exp_year must be 2 digits")

        self.exp_year += 2000
        return self
            
    
class CreditCardResponse(BaseModel):
    id:str
    user_id: uuid.UUID
    card_holder_name:str = Field(max_length=255)
    card_number: str = Field(max_length=20)
    exp_month: int = Field(ge=1, le=12)
    exp_year: int = Field(ge=2025)
    
    
class CreditCardBuyRequest(BaseModel):
    card_holder_name: str = Field(max_length=255)
    card_number: str | None = Field(default=None, max_length=20)
    exp_month: int | None = Field(default=None, ge=1, le=12)
    exp_year: int | None = Field(default=None, ge=25)
    cvv: str | None = Field(default=None, max_length=4)
    
    @model_validator(mode="after")
    def validate_year(self):
        if self.exp_year:
            if not (0 <= self.exp_year <= 99):
                raise ValueError("exp_year must be 2 digits")

            self.exp_year += 2000
            return self
        else:
            pass