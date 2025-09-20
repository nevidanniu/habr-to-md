"""
Unit tests for URL parser functionality.
"""

import pytest
from habr_converter.core.url_parser import URLParser, ParsedHabrURL


class TestURLParser:
    """Test cases for URLParser class."""
    
    def test_parse_standard_url(self, sample_urls):
        """Test parsing standard Habr URL format."""
        parser = URLParser()
        parsed = parser.parse(sample_urls['standard'])
        
        assert parsed.article_id == "948510"
        assert parsed.url_type == "standard"
        assert parsed.company_name is None
        assert parsed.normalized_url == "https://habr.com/ru/articles/948510/"
    
    def test_parse_short_url(self, sample_urls):
        """Test parsing short Habr URL format."""
        parser = URLParser()
        parsed = parser.parse(sample_urls['short'])
        
        assert parsed.article_id == "948510"
        assert parsed.url_type == "short"
        assert parsed.company_name is None
        assert parsed.normalized_url == "https://habr.com/ru/articles/948510/"
    
    def test_parse_company_url(self, sample_urls):
        """Test parsing company Habr URL format."""
        parser = URLParser()
        parsed = parser.parse(sample_urls['company'])
        
        assert parsed.article_id == "948510"
        assert parsed.url_type == "company"
        assert parsed.company_name == "yandex"
        assert parsed.normalized_url == "https://habr.com/ru/articles/948510/"
    
    def test_parse_legacy_company_url(self, sample_urls):
        """Test parsing legacy company Habr URL format."""
        parser = URLParser()
        parsed = parser.parse(sample_urls['legacy_company'])
        
        assert parsed.article_id == "948510"
        assert parsed.url_type == "legacy_company"
        assert parsed.company_name == "yandex"
        assert parsed.normalized_url == "https://habr.com/ru/articles/948510/"
    
    def test_parse_url_without_protocol(self):
        """Test parsing URL without http/https protocol."""
        parser = URLParser()
        parsed = parser.parse("habr.com/ru/articles/123456/")
        
        assert parsed.article_id == "123456"
        assert parsed.url_type == "standard"
    
    def test_invalid_url_raises_exception(self, invalid_urls):
        """Test that invalid URLs raise ValueError."""
        parser = URLParser()
        
        for invalid_url in invalid_urls:
            with pytest.raises(ValueError):
                parser.parse(invalid_url)
    
    def test_is_valid_url(self, sample_urls, invalid_urls):
        """Test URL validation functionality."""
        parser = URLParser()
        
        # Valid URLs should return True
        for url in sample_urls.values():
            assert parser.is_valid_habr_url(url)
        
        # Invalid URLs should return False
        for url in invalid_urls:
            assert not parser.is_valid_habr_url(url)
    
    def test_extract_article_id(self, sample_urls):
        """Test article ID extraction."""
        parser = URLParser()
        
        for url in sample_urls.values():
            article_id = parser.extract_article_id(url)
            assert article_id == "948510"
    
    def test_get_supported_formats(self):
        """Test getting supported URL formats."""
        parser = URLParser()
        formats = parser.get_supported_formats()
        
        assert 'standard' in formats
        assert 'short' in formats
        assert 'company' in formats
        assert 'legacy_company' in formats
        
        # Check format examples
        assert 'habr.com/ru/articles/' in formats['standard']
        assert 'habr.com/p/' in formats['short']
    
    def test_batch_parse_mixed_urls(self, sample_urls, invalid_urls):
        """Test batch parsing with mixed valid and invalid URLs."""
        parser = URLParser()
        
        all_urls = list(sample_urls.values()) + invalid_urls[:2]
        results = parser.batch_parse(all_urls)
        
        assert len(results['success']) == len(sample_urls)
        assert len(results['errors']) == 2
        
        # Check successful parses
        for parsed_url in results['success']:
            assert isinstance(parsed_url, ParsedHabrURL)
            assert parsed_url.article_id == "948510"
        
        # Check errors
        for error in results['errors']:
            assert 'url' in error
            assert 'error' in error
    
    def test_parsed_url_dataclass(self):
        """Test ParsedHabrURL dataclass functionality."""
        parsed_url = ParsedHabrURL(
            original_url="https://habr.com/ru/articles/123456/",
            article_id="123456",
            url_type="standard",
            company_name=None
        )
        
        assert parsed_url.normalized_url == "https://habr.com/ru/articles/123456/"
        assert parsed_url.original_url == "https://habr.com/ru/articles/123456/"
        assert parsed_url.article_id == "123456"
        assert parsed_url.url_type == "standard"
        assert parsed_url.company_name is None