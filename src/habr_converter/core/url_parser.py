"""
URL Parser for Habr.com articles.

Handles parsing and validation of different Habr URL formats:
- Standard articles: https://habr.com/ru/articles/{id}/
- Short format: https://habr.com/p/{id}/
- Company articles: https://habr.com/ru/companies/{company}/articles/{id}/
- Legacy company format: https://habr.com/ru/company/{company}/blog/{id}/
"""

import re
from typing import Optional, Dict, Any
from urllib.parse import urlparse
from dataclasses import dataclass


@dataclass
class ParsedHabrURL:
    """Represents a parsed Habr URL with extracted components."""
    
    original_url: str
    article_id: str
    url_type: str
    company_name: Optional[str] = None
    normalized_url: str = ""
    
    def __post_init__(self) -> None:
        """Generate normalized URL after initialization."""
        self.normalized_url = self._generate_normalized_url()
    
    def _generate_normalized_url(self) -> str:
        """Generate a normalized standard format URL."""
        return f"https://habr.com/ru/articles/{self.article_id}/"


class URLParser:
    """Parser for Habr.com article URLs."""
    
    # URL patterns for different Habr formats
    URL_PATTERNS = {
        'standard': re.compile(
            r'https?://habr\.com/ru/articles/(?P<id>\d+)/?'
        ),
        'short': re.compile(
            r'https?://habr\.com/p/(?P<id>\d+)/?'
        ),
        'company': re.compile(
            r'https?://habr\.com/ru/companies/(?P<company>[^/]+)/articles/(?P<id>\d+)/?'
        ),
        'legacy_company': re.compile(
            r'https?://habr\.com/ru/company/(?P<company>[^/]+)/blog/(?P<id>\d+)/?'
        ),
    }
    
    def __init__(self) -> None:
        """Initialize the URL parser."""
        self._supported_domains = {'habr.com'}
    
    def parse(self, url: str) -> ParsedHabrURL:
        """
        Parse a Habr URL and extract its components.
        
        Args:
            url: The Habr URL to parse
            
        Returns:
            ParsedHabrURL object with extracted components
            
        Raises:
            ValueError: If URL is invalid or not a Habr URL
        """
        if not self.is_valid_habr_url(url):
            raise ValueError(f"Invalid or unsupported Habr URL: {url}")
        
        # Normalize URL (add protocol if missing)
        normalized_input = self._normalize_input_url(url)
        
        # Try to match against each pattern
        for url_type, pattern in self.URL_PATTERNS.items():
            match = pattern.match(normalized_input)
            if match:
                groups = match.groupdict()
                article_id = groups['id']
                company_name = groups.get('company')
                
                return ParsedHabrURL(
                    original_url=url,
                    article_id=article_id,
                    url_type=url_type,
                    company_name=company_name
                )
        
        raise ValueError(f"Could not parse Habr URL: {url}")
    
    def is_valid_habr_url(self, url: str) -> bool:
        """
        Check if URL is a valid Habr article URL.
        
        Args:
            url: URL to validate
            
        Returns:
            True if valid Habr URL, False otherwise
        """
        try:
            # Normalize URL first
            normalized_url = self._normalize_input_url(url)
            
            # Parse URL
            parsed = urlparse(normalized_url)
            
            # Check domain
            if parsed.netloc.lower() not in self._supported_domains:
                return False
            
            # Check if any pattern matches
            for pattern in self.URL_PATTERNS.values():
                if pattern.match(normalized_url):
                    return True
            
            return False
            
        except Exception:
            return False
    
    def extract_article_id(self, url: str) -> str:
        """
        Extract article ID from Habr URL.
        
        Args:
            url: Habr URL
            
        Returns:
            Article ID as string
            
        Raises:
            ValueError: If URL is invalid
        """
        parsed_url = self.parse(url)
        return parsed_url.article_id
    
    def get_supported_formats(self) -> Dict[str, str]:
        """
        Get dictionary of supported URL formats with examples.
        
        Returns:
            Dictionary mapping format names to example URLs
        """
        return {
            'standard': 'https://habr.com/ru/articles/948510/',
            'short': 'https://habr.com/p/948510/',
            'company': 'https://habr.com/ru/companies/yandex/articles/948510/',
            'legacy_company': 'https://habr.com/ru/company/yandex/blog/948510/',
        }
    
    def _normalize_input_url(self, url: str) -> str:
        """
        Normalize input URL by adding protocol if missing.
        
        Args:
            url: Input URL
            
        Returns:
            Normalized URL with protocol
        """
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        return url
    
    def batch_parse(self, urls: list[str]) -> Dict[str, Any]:
        """
        Parse multiple URLs and return results with error handling.
        
        Args:
            urls: List of URLs to parse
            
        Returns:
            Dictionary with 'success' and 'errors' lists
        """
        results = {
            'success': [],
            'errors': []
        }
        
        for url in urls:
            try:
                parsed = self.parse(url.strip())
                results['success'].append(parsed)
            except ValueError as e:
                results['errors'].append({
                    'url': url,
                    'error': str(e)
                })
        
        return results