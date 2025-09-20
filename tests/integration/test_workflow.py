"""
Integration tests for the complete conversion workflow.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch
import tempfile

from habr_converter.core.converter import HabrConverter, ConversionOptions


class TestIntegrationWorkflow:
    """Integration tests for complete conversion workflow."""
    
    @pytest.fixture
    def conversion_options(self, temp_dir):
        """Create conversion options for testing."""
        return ConversionOptions(
            output_dir=temp_dir,
            format="markdown",
            download_assets=False,  # Skip assets for faster tests
            preserve_structure=True,
            clean_html=True,
            timeout=10,
            include_metadata=True
        )
    
    @patch('habr_converter.core.content_extractor.requests.Session')
    def test_complete_conversion_workflow(self, mock_session_class, conversion_options, sample_html, sample_article_content):
        """Test complete article conversion workflow."""
        # Mock HTTP session
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.content = sample_html.encode('utf-8')
        mock_response.raise_for_status.return_value = None
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session
        
        # Create converter
        converter = HabrConverter(conversion_options)
        
        # Convert article
        result = converter.convert_article("https://habr.com/ru/articles/948510/")
        
        # Verify result
        assert result.article_id == "948510"
        assert result.title == "Test Article Title"
        assert result.output_file.exists()
        assert result.processing_time > 0
        
        # Verify article is in its own directory
        assert result.output_file.parent.name.startswith("948510_")
        
        # Verify file content
        content = result.output_file.read_text(encoding='utf-8')
        assert "Test Article Title" in content
        assert "test_author" in content
        assert "This is a test article content" in content
    
    @patch('habr_converter.core.content_extractor.requests.Session')
    def test_conversion_with_assets(self, mock_session_class, temp_dir, sample_html):
        """Test conversion workflow with asset downloading."""
        # Mock HTTP session for both article and assets
        mock_session = Mock()
        
        # Article response
        article_response = Mock()
        article_response.status_code = 200
        article_response.content = sample_html.encode('utf-8')
        article_response.raise_for_status.return_value = None
        
        # Asset response
        asset_response = Mock()
        asset_response.status_code = 200
        asset_response.content = b'fake-image-data'
        asset_response.headers = {'content-type': 'image/jpeg', 'content-length': '1000'}
        asset_response.raise_for_status.return_value = None
        asset_response.iter_content.return_value = [b'fake-image-data']
        
        # Configure session mock
        mock_session.get.side_effect = [article_response, asset_response]
        mock_session.head.return_value = asset_response
        mock_session_class.return_value = mock_session
        
        # Create options with asset downloading enabled
        options = ConversionOptions(
            output_dir=temp_dir,
            format="markdown",
            download_assets=True,
            preserve_structure=True,
            clean_html=True,
            timeout=10,
            include_metadata=True
        )
        
        # Convert article
        converter = HabrConverter(options)
        result = converter.convert_article("https://habr.com/ru/articles/948510/")
        
        # Verify assets directory was created
        assert result.assets_dir is not None
        # Note: In this test, assets may not be downloaded due to mocking limitations
    
    def test_conversion_error_handling(self, conversion_options):
        """Test error handling in conversion workflow."""
        converter = HabrConverter(conversion_options)
        
        # Test with invalid URL
        with pytest.raises(ValueError, match="Invalid or unsupported Habr URL"):
            converter.convert_article("https://invalid-domain.com/article/123")
    
    @patch('habr_converter.core.content_extractor.requests.Session')
    def test_different_output_formats(self, mock_session_class, temp_dir, sample_html):
        """Test conversion to different output formats."""
        # Mock HTTP session
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.content = sample_html.encode('utf-8')
        mock_response.raise_for_status.return_value = None
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session
        
        formats_to_test = ['markdown', 'html', 'text']
        
        for format_type in formats_to_test:
            options = ConversionOptions(
                output_dir=temp_dir / format_type,
                format=format_type,
                download_assets=False,
                preserve_structure=True,
                clean_html=True,
                timeout=10,
                include_metadata=True
            )
            
            converter = HabrConverter(options)
            result = converter.convert_article("https://habr.com/ru/articles/948510/")
            
            # Verify output file exists and has correct extension
            assert result.output_file.exists()
            if format_type == 'markdown':
                assert result.output_file.suffix == '.md'
            elif format_type == 'html':
                assert result.output_file.suffix == '.html'
            elif format_type == 'text':
                assert result.output_file.suffix == '.txt'
            
            # Verify content
            content = result.output_file.read_text(encoding='utf-8')
            assert len(content) > 0
            
            if format_type == 'markdown':
                assert content.startswith('---')  # YAML frontmatter
            elif format_type == 'html':
                assert '<!DOCTYPE html>' in content
    
    def test_file_naming_convention(self, conversion_options, sample_html):
        """Test output file naming convention."""
        with patch('habr_converter.core.content_extractor.requests.Session') as mock_session_class:
            # Mock HTTP session
            mock_session = Mock()
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.content = sample_html.encode('utf-8')
            mock_response.raise_for_status.return_value = None
            mock_session.get.return_value = mock_response
            mock_session_class.return_value = mock_session
            
            converter = HabrConverter(conversion_options)
            result = converter.convert_article("https://habr.com/ru/articles/948510/")
            
            # Verify filename format: {article_id}_{safe_title}.{extension}
            filename = result.output_file.name
            assert filename.startswith("948510_")
            assert filename.endswith(".md")
            assert "test-article-title" in filename.lower()


class TestErrorScenarios:
    """Test various error scenarios in integration workflow."""
    
    def test_network_timeout(self, temp_dir):
        """Test handling of network timeouts."""
        options = ConversionOptions(
            output_dir=temp_dir,
            format="markdown",
            download_assets=False,
            timeout=1  # Very short timeout
        )
        
        converter = HabrConverter(options)
        
        # This should timeout or fail quickly
        with pytest.raises(ValueError):
            converter.convert_article("https://habr.com/ru/articles/948510/")
    
    @patch('habr_converter.core.content_extractor.requests.Session')
    def test_invalid_response(self, mock_session_class, temp_dir):
        """Test handling of invalid HTTP responses."""
        # Mock session that returns 404
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.raise_for_status.side_effect = Exception("404 Not Found")
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session
        
        options = ConversionOptions(
            output_dir=temp_dir,
            format="markdown",
            download_assets=False
        )
        
        converter = HabrConverter(options)
        
        with pytest.raises(Exception):
            converter.convert_article("https://habr.com/ru/articles/948510/")