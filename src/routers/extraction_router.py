from fastapi import APIRouter, HTTPException, status
import logging

from src.schemas.extraction_schema import ExtractionRequest, StarterPackSchema
from src.services.extraction_service import ExtractionService
from src.exceptions.gemini_exception import GeminiAPIError, InvalidFileError, ExtractionError

router = APIRouter(prefix="/api/v1", tags=["Extraction"])
logger = logging.getLogger(__name__)

@router.post("/extract", response_model=StarterPackSchema, status_code=status.HTTP_200_OK)
async def extract_starter_pack_data_endpoint(request: ExtractionRequest):
    """
    Extracts starter pack information from a base64-encoded file using Gemini multimodal AI.

    Args:
        request (ExtractionRequest): The request body containing the base64-encoded file data.

    Returns:
        StarterPackSchema: The structured starter pack data extracted from the file.

    Raises:
        HTTPException:
            - 400 Bad Request: If the input file is invalid (e.g., malformed base64, unsupported MIME type, too large).
            - 502 Bad Gateway: If there's an error interacting with the Gemini API.
            - 500 Internal Server Error: For unexpected errors during extraction or processing.
    """
    try:
        service = ExtractionService()
        result = service.extract_starter_pack_data(request)
        return result
    except (InvalidFileError, ExtractionError) as e:
        logger.error(f"Client error during extraction: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except GeminiAPIError as e:
        logger.error(f"Gemini API error during extraction: {e}")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Gemini API error: {e}")
    except Exception as e:
        logger.exception("An unexpected error occurred during starter pack data extraction.")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An internal server error occurred.")
