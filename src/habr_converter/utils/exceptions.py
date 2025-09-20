"""
Custom exceptions for the Habr converter.

Provides specific exception types for different error scenarios
to enable better error handling and user feedback.
"""


class HabrConverterError(Exception):
    """Base exception class for all Habr converter errors."""
    pass


class URLParsingError(HabrConverterError):
    """Raised when URL parsing fails."""
    
    def __init__(self, url: str, message: str = "Failed to parse URL") -> None:
        self.url = url
        super().__init__(f"{message}: {url}")


class ContentExtractionError(HabrConverterError):
    """Raised when content extraction fails."""
    
    def __init__(self, url: str, message: str = "Failed to extract content") -> None:
        self.url = url
        super().__init__(f"{message} from {url}")


class AssetDownloadError(HabrConverterError):
    """Raised when asset download fails."""
    
    def __init__(self, asset_url: str, message: str = "Failed to download asset") -> None:
        self.asset_url = asset_url
        super().__init__(f"{message}: {asset_url}")


class MarkdownConversionError(HabrConverterError):
    """Raised when Markdown conversion fails."""
    
    def __init__(self, message: str = "Failed to convert to Markdown") -> None:
        super().__init__(message)


class ValidationError(HabrConverterError):
    """Raised when article validation fails."""
    
    def __init__(self, article_path: str, message: str = "Article validation failed") -> None:
        self.article_path = article_path
        super().__init__(f"{message}: {article_path}")


class NetworkError(HabrConverterError):
    """Raised when network operations fail."""
    
    def __init__(self, url: str, message: str = "Network request failed") -> None:
        self.url = url
        super().__init__(f"{message}: {url}")


class FileSystemError(HabrConverterError):
    """Raised when file system operations fail."""
    
    def __init__(self, path: str, message: str = "File system operation failed") -> None:
        self.path = path
        super().__init__(f"{message}: {path}")


class ConfigurationError(HabrConverterError):
    """Raised when configuration is invalid."""
    
    def __init__(self, message: str = "Invalid configuration") -> None:
        super().__init__(message)


class RateLimitError(HabrConverterError):
    """Raised when rate limits are exceeded."""
    
    def __init__(self, message: str = "Rate limit exceeded") -> None:
        super().__init__(message)


class AuthenticationError(HabrConverterError):
    """Raised when authentication fails."""
    
    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(message)