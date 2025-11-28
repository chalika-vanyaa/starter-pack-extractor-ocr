"""
Pydantic schemas for the Starter Pack Extraction API.

This module defines the data structures for:
1.  The incoming request body (`ExtractionRequest`).
2.  The structured data expected from Gemini and returned by the API (`StarterPackSchema`).
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import date

class ExtractionRequest(BaseModel):
    """
    Schema for the incoming API request.
    It expects a single field containing the base64-encoded file.
    """
    file_data: str = Field(
        ...,
        description="A base64-encoded string representing the file to be processed.",
        example="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAIBAQIBAQICAgICAgICAwUDAwMDAwYEBAMFBwYHBwcGBwc..."
    )

class StarterPackSchema(BaseModel):
    """
    The target schema for the structured data extracted by Gemini.
    This model is used to validate the output from the AI model and to define the
    response model for the API endpoint.
    """
    name: str = Field(
        ...,
        description="The commercial name of the starter pack.",
        example="Telkomsel"
    )
    price: Optional[float] = Field(
        None,
        description="The price of the pack as a floating-point number.",
        example=29.99
    )
    gigabyte_size: int = Field(
        ...,
        description="The data allocation in gigabytes (GB) as an integer.",
        example=100
    )
    validity_days: Optional[int] = Field(
        None,
        description="The validity period of the pack in days, as an integer. If none, will be null.",
        example=30
    )
