import os
import re
import json
import base64
import logging
from datetime import datetime
from typing import Optional
from google import genai
from google.genai import types
from fastapi import UploadFile, HTTPException
from pydantic import ValidationError

from src.schemas.extraction_schema import ExtractionRequest, StarterPackSchema
from src.exceptions.gemini_exception import (
    GeminiAPIError,
    InvalidFileError,
    ExtractionError
)
from src.dependencies import Config, Logger, GeminiClient

class ExtractionService:
    def __init__(self, logger: Logger, config: Config, client: GeminiClient):
        """Initialize Gemini service using environment variables for configuration."""
        self.logger = logger
        self.model = config.ai.model

        # Initialize Gemini client and model
        self.client = client

        # Supported MIME types
        self.supported_mime_types = {
            "image/jpeg", "image/png", "application/pdf"
        }
        
        # Max file size (10MB) for decoded file
        self.max_file_size = 10 * 1024 * 1024

    def extract_starter_pack_data(self, request: ExtractionRequest) -> StarterPackSchema:
        """
        Main orchestration function that extracts starter pack data from a base64 encoded file.

        Args:
            request: Request body containing the base64 encoded file data.

        Returns:
            StarterPackSchema: Structured data extracted from the file.
        """
        try:
            self.logger.info("Starting extraction from base64 data.")

            # Step 1: Decode, validate, and extract info from the base64 string
            mime_type, file_bytes = self._process_base64_string(request.file_data)

            # Step 2: Call Gemini API for extraction
            gemini_response = self._call_gemini_api(file_bytes, mime_type)

            # Step 3: Parse and validate response
            starter_pack_data = self._parse_gemini_response(gemini_response)

            self.logger.info("Extraction completed successfully")
            return starter_pack_data

        except (InvalidFileError, GeminiAPIError, ExtractionError) as e:
            self.logger.error(f"Extraction failed: {str(e)}")
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error during extraction: {str(e)}")
            raise ExtractionError(f"Unexpected error: {str(e)}")

    def _process_base64_string(self, file_data: str) -> tuple[str, bytes]:
        """
        Validates a Data URI, extracts MIME type, decodes data, and checks size.

        Args:
            file_data: The base64 Data URI string (e.g., "data:image/jpeg;base64,...").

        Returns:
            A tuple containing the MIME type and the decoded file bytes.
        
        Raises:
            InvalidFileError: If the file data is invalid.
        """
        # Regex to parse the Data URI
        match = re.match(r'data:(?P<mime_type>[^;]+);base64,(?P<data>.+)', file_data)
        if not match:
            raise InvalidFileError("Invalid Data URI format. Expected 'data:<mime_type>;base64,<data>'.")

        mime_type = match.group('mime_type')
        base64_str = match.group('data')

        if mime_type not in self.supported_mime_types:
            raise InvalidFileError(f"Unsupported MIME type: {mime_type}.")

        try:
            decoded_bytes = base64.b64decode(base64_str)
        except (ValueError, TypeError):
            raise InvalidFileError("Invalid base64 data.")

        if len(decoded_bytes) > self.max_file_size:
            raise InvalidFileError(f"File size exceeds the limit of {self.max_file_size} bytes.")
        
        if not decoded_bytes:
            raise InvalidFileError("File is empty.")

        return mime_type, decoded_bytes

    def _call_gemini_api(self, file_bytes: bytes, mime_type: str) -> dict:
        """
        Call Gemini API to extract starter pack information.
        """
        try:
            prompt = self._build_extraction_prompt()

            contents = [
                prompt, 
                types.Part.from_bytes(
                    data=file_bytes,
                    mime_type=mime_type
                )
            ]
            
            self.logger.info("Calling Gemini API for extraction.")

            config = types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=2048,
                response_mime_type="application/json",
                response_schema=StarterPackSchema
            )

            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=config
            )
            return response
            
            
        except Exception as e:
            self.logger.error(f"Error calling Gemini API: {str(e)}")
            self._handle_gemini_errors(e)

    def _build_extraction_prompt(self) -> str:
        """Build the extraction prompt for the Gemini API."""
        return """
        Analyze the provided file and extract the starter pack information using the
        provided 'StarterPackSchema' tool.

        Instructions:
        - name: The commercial name of the starter pack (e.g., "Telkomsel", "XL", "Smartfren"). Exclude any extra information, including GB size.
        - price: The cost as a float, extracting numbers only (e.g., for "$29.99", return 29.99).
        - gigabyte_size: The data allowance in GB as an integer (e.g., for "100GB", return 100). If there are many, select the one that's written the largest font size.
        - validity_days: The validity period in number of days as an integer (e.g., for "30 days", return 30). If there is no validity period mentioned, return null.

        If any value is not found, use a sensible default or leave it out if the schema allows.
        Return the data strictly following the 'StarterPackSchema' structure.
        """
    
    def _extract_json_from_gemini_response(self, response: dict):
        """
        Extract JSON content from Gemini API response.
        """
        try:
            text = response.candidates[0].content.parts[0].text
            return json.loads(text)
        except Exception as e:
            raise ExtractionError(f"Failed to extract JSON: {e}")

    def _parse_gemini_response(self, response: dict) -> StarterPackSchema:
        """
        Parse and validate the Gemini API response dictionary into a StarterPackSchema object.
        """
        try:
            extracted_data = self._extract_json_from_gemini_response(response)
            validated_data = StarterPackSchema(**extracted_data)
            return validated_data            
        except ValidationError as e:
            error_msg = f"Gemini output validation failed: {str(e)}"
            self.logger.error(error_msg)
            raise ExtractionError(error_msg)
        except Exception as e:
            error_msg = f"An unexpected error occurred while parsing the response: {str(e)}"
            self.logger.error(error_msg)
            raise ExtractionError(error_msg)

    def _handle_gemini_errors(self, error: Exception) -> None:
        """Handle and categorize Gemini API errors."""
        error_msg = str(error).lower()
        
        if "api key" in error_msg or "authentication" in error_msg:
            raise GeminiAPIError("Authentication failed. Ensure the service account has 'Vertex AI User' role.")
        elif "quota" in error_msg or "rate limit" in error_msg:
            raise GeminiAPIError("API quota exceeded or rate limit reached.")
        elif "resource has been exhausted" in error_msg:
             raise GeminiAPIError("API quota likely exceeded.")
        elif "model" in error_msg:
            raise GeminiAPIError(f"Model error: {str(error)}")
        else:
            self.logger.error(f"Unhandled Gemini API error: {str(error)}")
            raise GeminiAPIError(f"An unhandled Gemini API error occurred: {str(error)}")