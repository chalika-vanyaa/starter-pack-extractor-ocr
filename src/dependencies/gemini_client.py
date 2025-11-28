from typing import Annotated

from fastapi import Depends
from google.genai import Client
from .config import Config


def get_client(config: Config) -> Client:
    return Client(vertexai=True, project=config.ai.project_id)

GeminiClient = Annotated[Client, Depends(get_client)]
