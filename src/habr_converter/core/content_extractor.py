"""
Content Extractor for Habr.com articles.

Extracts clean article content from Habr pages, excluding navigation,
comments, advertisements, and other non-content elements.
"""

import re
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup, Tag


@dataclass
class ArticleContent:
    """Represents extracted article content."""
    
    title: str
    author: str
    published_date: Optional[str]
    content_html: str
    tags: List[str]
    reading_time: Optional[str]
    views: Optional[str]
    likes: Optional[str]
    bookmarks: Optional[str]
    comments_count: Optional[str]
    article_url: str
    article_id: str
    company_name: Optional[str] = None
    

class ContentExtractor:
    """Extracts clean article content from Habr.com pages."""
    
    def __init__(self, timeout: int = 30, user_agent: Optional[str] = None, 
                 custom_headers: Optional[Dict[str, str]] = None) -> None:
        """
        Initialize the content extractor.
        
        Args:
            timeout: Request timeout in seconds
            user_agent: Custom user agent string
            custom_headers: Additional HTTP headers
        """
        self.timeout = timeout
        self.session = requests.Session()
        
        # Set up headers
        default_user_agent = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        )
        
        headers = {
            'User-Agent': user_agent or default_user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
        
        if custom_headers:
            headers.update(custom_headers)
            
        self.session.headers.update(headers)
        
        self.logger = logging.getLogger(__name__)
    
    def extract(self, url: str, article_id: str, clean_html: bool = True) -> ArticleContent:
        """
        Extract article content from Habr URL.
        
        Args:
            url: Article URL
            article_id: Article ID
            clean_html: Whether to clean HTML content
            
        Returns:
            ArticleContent object with extracted data
            
        Raises:
            requests.RequestException: If request fails
            ValueError: If content extraction fails
        """
        try:
            # Fetch the page
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'lxml')
            
            # Extract content components
            title = self._extract_title(soup)
            author = self._extract_author(soup)
            published_date = self._extract_published_date(soup)
            content_html = self._extract_article_content(soup, clean_html)
            tags = self._extract_tags(soup)
            reading_time = self._extract_reading_time(soup)
            views = self._extract_views(soup)
            likes = self._extract_likes(soup)
            bookmarks = self._extract_bookmarks(soup)
            comments_count = self._extract_comments_count(soup)
            company_name = self._extract_company_name(soup, url)
            
            return ArticleContent(
                title=title,
                author=author,
                published_date=published_date,
                content_html=content_html,
                tags=tags,
                reading_time=reading_time,
                views=views,
                likes=likes,
                bookmarks=bookmarks,
                comments_count=comments_count,
                article_url=url,
                article_id=article_id,
                company_name=company_name
            )
            
        except requests.RequestException as e:
            self.logger.error(f"Failed to fetch article {url}: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Failed to extract content from {url}: {e}")
            raise ValueError(f"Content extraction failed: {e}")
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract article title."""
        # Try different selectors for title
        selectors = [
            'h1.tm-title__text',
            'h1[data-test-id="article-title"]',
            '.tm-article-snippet__title h1',
            'h1.post__title',
            'h1'
        ]
        
        for selector in selectors:
            title_elem = soup.select_one(selector)
            if title_elem:
                return title_elem.get_text(strip=True)
        
        # Fallback to page title
        title_tag = soup.find('title')
        if title_tag:
            title = title_tag.get_text(strip=True)
            # Remove "— Habr" suffix if present
            title = re.sub(r'\s*—\s*Habr\s*$', '', title)
            return title
        
        return "Untitled Article"
    
    def _extract_author(self, soup: BeautifulSoup) -> str:
        """Extract article author."""
        selectors = [
            '.tm-user-info__username',
            '.user-info__nickname',
            '.tm-user-snippet__username',
            '[data-test-id="author-name"]',
            '.post__author-info .user-info__nickname'
        ]
        
        for selector in selectors:
            author_elem = soup.select_one(selector)
            if author_elem:
                return author_elem.get_text(strip=True)
        
        return "Unknown Author"
    
    def _extract_published_date(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract publication date."""
        selectors = [
            '.tm-article-datetime-published time',
            '.post__meta .formatted-date',
            'time[datetime]',
            '.tm-user-info time'
        ]
        
        for selector in selectors:
            date_elem = soup.select_one(selector)
            if date_elem:
                # Try to get datetime attribute first
                if date_elem.has_attr('datetime'):
                    return date_elem['datetime']
                # Otherwise get text content
                return date_elem.get_text(strip=True)
        
        return None
    
    def _extract_article_content(self, soup: BeautifulSoup, clean_html: bool = True) -> str:
        """Extract main article content."""
        # Main content selectors
        content_selectors = [
            '.tm-article-body',
            '.post__text',
            '.tm-article__body',
            '[data-test-id="article-body"]',
            '.content'
        ]
        
        content_elem = None
        for selector in content_selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                break
        
        if not content_elem:
            raise ValueError("Could not find article content")
        
        if clean_html:
            content_elem = self._clean_content(content_elem)
        
        return str(content_elem)
    
    def _clean_content(self, content_elem: Tag) -> Tag:
        """Clean article content by removing unwanted elements."""
        # Elements to remove
        unwanted_selectors = [
            '.tm-article-hubs',
            '.tm-article-voting',
            '.tm-social-sharing',
            '.tm-article-author-info',
            '.tm-user-info',
            '.tm-user-snippet',
            '.tm-article-snippet__author',
            '.advertisement',
            '.ads',
            '.social-share',
            '.tm-footer',
            '.comments',
            '.tm-article__meta',
            '[data-module="vote"]',
            '[data-module="bookmarks"]',
        ]
        
        # Remove unwanted elements
        for selector in unwanted_selectors:
            for elem in content_elem.select(selector):
                elem.decompose()
        
        # Remove script and style tags
        for tag in content_elem(['script', 'style']):
            tag.decompose()
        
        # Convert relative URLs to absolute
        self._convert_relative_urls(content_elem)
        
        return content_elem
    
    def _convert_relative_urls(self, content_elem: Tag) -> None:
        """Convert relative URLs to absolute URLs."""
        base_url = "https://habr.com"
        
        # Convert image sources
        for img in content_elem.find_all('img', src=True):
            if img['src'].startswith('/'):
                img['src'] = urljoin(base_url, img['src'])
        
        # Convert links
        for link in content_elem.find_all('a', href=True):
            if link['href'].startswith('/'):
                link['href'] = urljoin(base_url, link['href'])
    
    def _extract_tags(self, soup: BeautifulSoup) -> List[str]:
        """Extract article tags."""
        tags = []
        
        # Try different tag selectors
        tag_selectors = [
            '.tm-tags-list .tm-tag',
            '.post__tags .tag',
            '.tm-article-hubs .tm-hub',
            '[data-test-id="tag"]'
        ]
        
        for selector in tag_selectors:
            tag_elems = soup.select(selector)
            if tag_elems:
                tags = [tag.get_text(strip=True) for tag in tag_elems]
                break
        
        return tags
    
    def _extract_reading_time(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract estimated reading time."""
        selectors = [
            '.tm-article-reading-time',
            '.reading-time',
            '[data-test-id="reading-time"]'
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                return elem.get_text(strip=True)
        
        return None
    
    def _extract_views(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract view count."""
        selectors = [
            '.tm-icon-views + .tm-votes-meter__value',
            '.post-stats__views-count',
            '[data-test-id="views-count"]'
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                return elem.get_text(strip=True)
        
        return None
    
    def _extract_likes(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract like count."""
        selectors = [
            '.tm-votes-meter__value_positive',
            '.voting-counter .score',
            '[data-test-id="like-count"]'
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                return elem.get_text(strip=True)
        
        return None
    
    def _extract_bookmarks(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract bookmark count."""
        selectors = [
            '.tm-icon-bookmark + .tm-votes-meter__value',
            '.bookmark-counter',
            '[data-test-id="bookmark-count"]'
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                return elem.get_text(strip=True)
        
        return None
    
    def _extract_comments_count(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract comments count."""
        selectors = [
            '.tm-article-comments-count',
            '.comments-counter',
            '[data-test-id="comments-count"]'
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                text = elem.get_text(strip=True)
                # Extract number from text like "42 комментария"
                match = re.search(r'\d+', text)
                return match.group() if match else text
        
        return None
    
    def _extract_company_name(self, soup: BeautifulSoup, url: str) -> Optional[str]:
        """Extract company name if this is a company article."""
        # First try to extract from URL
        if '/companies/' in url or '/company/' in url:
            match = re.search(r'/compan(?:y|ies)/([^/]+)/', url)
            if match:
                return match.group(1)
        
        # Try to extract from page content
        selectors = [
            '.tm-company-snippet__name',
            '.company-info__name',
            '[data-test-id="company-name"]'
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                return elem.get_text(strip=True)
        
        return None