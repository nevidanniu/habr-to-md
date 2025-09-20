"""
Test configuration and fixtures.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock

# Test data
SAMPLE_HABR_URLS = {
    'standard': 'https://habr.com/ru/articles/948510/',
    'short': 'https://habr.com/p/948510/',
    'company': 'https://habr.com/ru/companies/yandex/articles/948510/',
    'legacy_company': 'https://habr.com/ru/company/yandex/blog/948510/',
}

INVALID_URLS = [
    'https://invalid-domain.com/article/123',
    'https://habr.com/invalid/path/123',
    'not-a-url-at-all',
    '',
]

SAMPLE_HTML_CONTENT = '''
<html>
<head>
    <title>Test Article - Habr</title>
</head>
<body>
    <h1 class="tm-title__text">Test Article Title</h1>
    <div class="tm-user-info__username">test_author</div>
    <time datetime="2024-01-15T10:30:00Z">15 января 2024</time>
    
    <div class="tm-article-body">
        <p>This is a test article content.</p>
        <h2>Section 1</h2>
        <p>Some content with <a href="https://example.com">external link</a>.</p>
        <img src="/path/to/image.jpg" alt="Test image">
        <pre><code class="language-python">
def hello():
    print("Hello, world!")
        </code></pre>
        <blockquote>
            <p>This is a quote.</p>
        </blockquote>
    </div>
</body>
</html>
'''

SAMPLE_MARKDOWN_OUTPUT = '''---
title: "Test Article Title"
author: "test_author"
published_date: "2024-01-15T10:30:00Z"
original_url: "https://habr.com/ru/articles/948510/"
article_id: "948510"
---

# Test Article Title

This is a test article content.

## Section 1

Some content with [external link](https://example.com).

![Test image](path/to/image.jpg)

```python
def hello():
    print("Hello, world!")
```

> This is a quote.
'''


@pytest.fixture
def temp_dir(tmp_path):
    """Create a temporary directory for tests."""
    return tmp_path


@pytest.fixture
def sample_urls():
    """Provide sample Habr URLs for testing."""
    return SAMPLE_HABR_URLS


@pytest.fixture
def invalid_urls():
    """Provide invalid URLs for testing."""
    return INVALID_URLS


@pytest.fixture
def sample_html():
    """Provide sample HTML content for testing."""
    return SAMPLE_HTML_CONTENT


@pytest.fixture
def sample_markdown():
    """Provide expected Markdown output for testing."""
    return SAMPLE_MARKDOWN_OUTPUT


@pytest.fixture
def mock_requests_session():
    """Create a mock requests session."""
    session = Mock()
    
    # Mock successful response
    response = Mock()
    response.status_code = 200
    response.content = SAMPLE_HTML_CONTENT.encode('utf-8')
    response.headers = {'content-type': 'text/html; charset=utf-8'}
    response.raise_for_status.return_value = None
    
    session.get.return_value = response
    session.head.return_value = response
    
    return session


@pytest.fixture
def url_list_file(temp_dir):
    """Create a temporary file with URL list."""
    url_file = temp_dir / "urls.txt"
    urls = [
        "https://habr.com/ru/articles/948510/",
        "https://habr.com/p/123456/",
        "# This is a comment",
        "",
        "https://habr.com/ru/companies/yandex/articles/789012/",
    ]
    url_file.write_text("\n".join(urls))
    return url_file


@pytest.fixture
def sample_article_content():
    """Create sample ArticleContent object."""
    from habr_converter.core.content_extractor import ArticleContent
    
    return ArticleContent(
        title="Test Article Title",
        author="test_author",
        published_date="2024-01-15T10:30:00Z",
        content_html='<div><p>Test content</p><img src="test.jpg"></div>',
        tags=["python", "testing"],
        reading_time="5 min",
        views="1000",
        likes="50",
        bookmarks="10",
        comments_count="5",
        article_url="https://habr.com/ru/articles/948510/",
        article_id="948510",
        company_name=None
    )