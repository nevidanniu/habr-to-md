"""
Unit tests for MarkdownConverter functionality.
"""

import pytest
from habr_converter.core.markdown_converter import MarkdownConverter
from habr_converter.core.content_extractor import ArticleContent


class TestMarkdownConverter:
    """Test cases for MarkdownConverter class."""
    
    @pytest.fixture
    def converter(self):
        """Create MarkdownConverter instance for testing."""
        return MarkdownConverter()
    
    @pytest.fixture
    def sample_article_content(self):
        """Create sample ArticleContent for testing."""
        return ArticleContent(
            title="Test Article",
            author="test_author",
            published_date="2024-01-15T10:30:00Z",
            content_html='<div><p>Test content</p></div>',
            tags=["swift", "ios"],
            reading_time="5 min",
            views="1000",
            likes="50",
            bookmarks="10",
            comments_count="5",
            article_url="https://habr.com/ru/articles/948510/",
            article_id="948510",
            company_name=None
        )

    def test_fix_code_blocks_multiline_swift(self, converter):
        """Test that the _fix_code_blocks method doesn't interfere with properly formatted code blocks."""
        # This test now checks that properly formatted code blocks are preserved
        markdown_input = """```swift
let str = "Hello, world!" // 'subscript\\_:' is unavailable: cannot subscript String with an Int, use a String.Index instead.
print(str[0])
```"""
        
        result = converter._fix_code_blocks(markdown_input)
        
        # The result should contain the same content
        assert 'let str = "Hello, world!"' in result
        assert 'print(str[0])' in result
        assert '```swift' in result
        assert result.count('```') == 2  # Opening and closing

    def test_fix_code_blocks_complex_swift_example(self, converter):
        """Test that the _fix_code_blocks method doesn't interfere with properly formatted code blocks."""
        # This test now checks that properly formatted code blocks are preserved
        markdown_input = """```swift
let cafe = "Café 🇫🇷"
print(cafe.unicodeScalars.count) // 7
print(cafe.utf16.count) // 9
print(cafe.utf8.count) // 14
```"""
        
        result = converter._fix_code_blocks(markdown_input)
        
        # Should be properly formatted as multiline
        assert 'let cafe = "Café 🇫🇷"' in result
        assert '// 7' in result
        assert '// 9' in result
        assert '// 14' in result
        assert result.count('\n') >= 4  # Should be multiline

    def test_post_process_markdown_integration(self, converter):
        """Test that the complete post-processing pipeline works correctly."""
        markdown_input = """# Test Article

Some content.

```swift
let str = "Hello" // Comment
print(str)
```

More content."""
        
        result = converter._post_process_markdown(markdown_input)
        
        # The code block should be properly formatted
        assert 'let str = "Hello"' in result
        assert 'print(str)' in result
        # Should still have proper markdown structure
        assert '# Test Article' in result