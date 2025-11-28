from src.exceptions.base_exception import BaseError

class GeminiAPIError(BaseError):
    """Exception raised for errors in the Gemini API interaction."""
    def __init__(self, message: str = "Gemini API Error", status_code: int = 502):
        super().__init__(message, status_code)

class InvalidFileError(BaseError):
    """Exception raised for invalid file input (e.g., format, size, malformed base64)."""
    def __init__(self, message: str = "Invalid file provided", status_code: int = 400):
        super().__init__(message, status_code)

class ExtractionError(BaseError):
    """Exception raised when data extraction from Gemini's response fails."""
    def __init__(self, message: str = "Data extraction failed", status_code: int = 500):
        super().__init__(message, status_code)
