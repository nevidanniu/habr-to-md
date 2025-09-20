"""
Unit tests for content extractor functionality.
"""

import pytest
from unittest.mock import Mock, patch
from bs4 import BeautifulSoup

from habr_converter.core.content_extractor import ContentExtractor, ArticleContent


class TestContentExtractor:
    """Test cases for ContentExtractor class."""
    
    @pytest.fixture
    def extractor(self):
        """Create ContentExtractor instance for testing."""
        return ContentExtractor(timeout=10)
    
    @pytest.fixture
    def mock_response(self, sample_html):
        """Create mock HTTP response."""
        response = Mock()
        response.status_code = 200
        response.content = sample_html.encode('utf-8')
        response.raise_for_status.return_value = None
        return response
    
    @patch('habr_converter.core.content_extractor.requests.Session')
    def test_extract_article_content(self, mock_session_class, extractor, mock_response, sample_html):
        """Test successful article content extraction."""
        # Setup mock
        mock_session = Mock()
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session
        
        # Extract content
        result = extractor.extract(
            "https://habr.com/ru/articles/948510/",
            "948510"
        )
        
        # Verify results
        assert isinstance(result, ArticleContent)
        assert result.title == "Test Article Title"
        assert result.author == "test_author"
        assert result.article_id == "948510"
        assert result.article_url == "https://habr.com/ru/articles/948510/"
        assert "test article content" in result.content_html.lower()
    
    def test_extract_title(self, extractor, sample_html):
        """Test title extraction from HTML."""
        soup = BeautifulSoup(sample_html, 'html.parser')
        title = extractor._extract_title(soup)
        assert title == "Test Article Title"
    
    def test_extract_title_fallback(self, extractor):
        """Test title extraction fallback to page title."""
        html = '<html><head><title>Fallback Title — Habr</title></head><body></body></html>'
        soup = BeautifulSoup(html, 'html.parser')
        title = extractor._extract_title(soup)
        assert title == "Fallback Title"
    
    def test_extract_author(self, extractor, sample_html):
        """Test author extraction from HTML."""
        soup = BeautifulSoup(sample_html, 'html.parser')
        author = extractor._extract_author(soup)
        assert author == "test_author"
    
    def test_extract_author_fallback(self, extractor):
        """Test author extraction fallback."""
        html = '<html><body></body></html>'
        soup = BeautifulSoup(html, 'html.parser')
        author = extractor._extract_author(soup)
        assert author == "Unknown Author"
    
    def test_extract_published_date(self, extractor, sample_html):
        """Test published date extraction."""
        soup = BeautifulSoup(sample_html, 'html.parser')
        date = extractor._extract_published_date(soup)
        assert date == "2024-01-15T10:30:00Z"
    
    def test_extract_article_content_body(self, extractor, sample_html):
        """Test article body content extraction."""
        soup = BeautifulSoup(sample_html, 'html.parser')
        content = extractor._extract_article_content(soup)
        
        assert "test article content" in content.lower()
        assert "section 1" in content.lower()
        assert "img src" in content.lower()
    
    def test_clean_content(self, extractor, sample_html):
        """Test HTML content cleaning."""
        soup = BeautifulSoup(sample_html, 'html.parser')
        content_elem = soup.find('div', class_='tm-article-body')
        
        # Add some unwanted elements
        unwanted = soup.new_tag('div', class_='advertisement')
        unwanted.string = "Ad content"
        content_elem.append(unwanted)
        
        script = soup.new_tag('script')
        script.string = "alert('test');"
        content_elem.append(script)
        
        cleaned = extractor._clean_content(content_elem)
        
        # Unwanted elements should be removed
        assert "ad content" not in str(cleaned).lower()
        assert "alert" not in str(cleaned)
    
    def test_convert_relative_urls(self, extractor):
        """Test relative URL conversion."""
        html = '''
        <div>
            <img src="/uploads/image.jpg" alt="Test">
            <a href="/article/123">Link</a>
        </div>
        '''
        soup = BeautifulSoup(html, 'html.parser')
        div = soup.find('div')
        
        extractor._convert_relative_urls(div)
        
        img = div.find('img')
        link = div.find('a')
        
        assert img['src'] == "https://habr.com/uploads/image.jpg"
        assert link['href'] == "https://habr.com/article/123"
    
    def test_extract_tags(self, extractor):
        """Test tag extraction."""
        html = '''
        <div class="tm-tags-list">
            <span class="tm-tag">python</span>
            <span class="tm-tag">testing</span>
        </div>
        '''
        soup = BeautifulSoup(html, 'html.parser')
        tags = extractor._extract_tags(soup)
        
        assert "python" in tags
        assert "testing" in tags
        assert len(tags) == 2
    
    def test_extract_company_name_from_url(self, extractor):
        """Test company name extraction from URL."""
        soup = BeautifulSoup('<html></html>', 'html.parser')
        
        # Test company URL
        company_name = extractor._extract_company_name(
            soup, "https://habr.com/ru/companies/yandex/articles/123/"
        )
        assert company_name == "yandex"
        
        # Test legacy company URL
        company_name = extractor._extract_company_name(
            soup, "https://habr.com/ru/company/google/blog/456/"
        )
        assert company_name == "google"
        
        # Test regular URL
        company_name = extractor._extract_company_name(
            soup, "https://habr.com/ru/articles/789/"
        )
        assert company_name is None
    
    @patch('habr_converter.core.content_extractor.requests.Session')
    def test_extract_network_error(self, mock_session_class, extractor):
        """Test handling of network errors during extraction."""
        # Setup mock to raise exception
        mock_session = Mock()
        mock_session.get.side_effect = Exception("Network error")
        mock_session_class.return_value = mock_session
        
        with pytest.raises(Exception):
            extractor.extract("https://habr.com/ru/articles/948510/", "948510")
    
    @patch('habr_converter.core.content_extractor.requests.Session')
    def test_extract_missing_content(self, mock_session_class, extractor):
        """Test handling of pages without article content."""
        # Mock response with HTML that has no article content
        response = Mock()
        response.status_code = 200
        response.content = b'<html><body><p>No article here</p></body></html>'
        response.raise_for_status.return_value = None
        
        mock_session = Mock()
        mock_session.get.return_value = response
        mock_session_class.return_value = mock_session
        
        with pytest.raises(ValueError, match="Could not find article content"):
            extractor.extract("https://habr.com/ru/articles/948510/", "948510")
    
    def test_custom_headers(self):
        """Test ContentExtractor with custom headers."""
        custom_headers = {"X-Custom": "test"}
        extractor = ContentExtractor(
            timeout=10,
            user_agent="Custom Agent",
            custom_headers=custom_headers
        )
        
        assert extractor.session.headers["User-Agent"] == "Custom Agent"
        assert extractor.session.headers["X-Custom"] == "test"