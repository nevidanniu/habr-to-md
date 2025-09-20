"""
Unit tests for CLI functionality.
"""

import pytest
from click.testing import CliRunner
from pathlib import Path
from unittest.mock import Mock, patch

from habr_converter.cli import cli
from habr_converter.core.converter import ConversionSuccess, ConversionResult


class TestCLI:
    """Test cases for CLI functionality."""
    
    @pytest.fixture
    def runner(self):
        """Create Click test runner."""
        return CliRunner()
    
    def test_cli_help(self, runner):
        """Test CLI help command."""
        result = runner.invoke(cli, ['--help'])
        assert result.exit_code == 0
        assert 'Habr Article to Markdown Converter' in result.output
    
    def test_cli_version(self, runner):
        """Test CLI version command."""
        result = runner.invoke(cli, ['--version'])
        assert result.exit_code == 0
        assert '1.0.0' in result.output
    
    def test_info_command(self, runner):
        """Test info command."""
        result = runner.invoke(cli, ['info'])
        assert result.exit_code == 0
        assert 'Supported URL Formats' in result.output
        assert 'Features' in result.output
        assert 'Quick Start' in result.output
    
    @patch('habr_converter.commands.convert.HabrConverter')
    def test_convert_command_success(self, mock_converter_class, runner, temp_dir):
        """Test successful convert command."""
        # Mock converter
        mock_converter = Mock()
        mock_conversion_result = ConversionResult(
            markdown_content="# Test",
            metadata={'title': 'Test Article'},
            assets_summary={'total_assets': 0, 'successful_downloads': 0, 'failed_downloads': 0, 'total_size_mb': 0},
            word_count=100,
            estimated_reading_time=1
        )
        mock_success = ConversionSuccess(
            article_id="123456",
            title="Test Article",
            output_file=temp_dir / "test.md",
            assets_dir=None,
            conversion_result=mock_conversion_result,
            processing_time=1.5
        )
        mock_converter.convert_article.return_value = mock_success
        mock_converter_class.return_value = mock_converter
        
        # Run command
        result = runner.invoke(cli, [
            'convert',
            'https://habr.com/ru/articles/123456/',
            '--output-dir', str(temp_dir),
            '--verbose'
        ])
        
        assert result.exit_code == 0
        assert 'Conversion completed successfully' in result.output
        assert 'Test Article' in result.output
    
    def test_convert_command_invalid_url(self, runner, temp_dir):
        """Test convert command with invalid URL."""
        result = runner.invoke(cli, [
            'convert',
            'https://invalid-url.com/article/123',
            '--output-dir', str(temp_dir)
        ])
        
        assert result.exit_code != 0
        assert 'Invalid Habr URL' in result.output
    
    def test_batch_command_file_not_found(self, runner, temp_dir):
        """Test batch command with non-existent input file."""
        result = runner.invoke(cli, [
            'batch',
            str(temp_dir / 'nonexistent.txt'),
            '--output-dir', str(temp_dir)
        ])
        
        assert result.exit_code != 0
    
    @patch('habr_converter.commands.batch.process_urls_parallel')
    def test_batch_command_success(self, mock_process, runner, url_list_file, temp_dir):
        """Test successful batch command."""
        # Mock batch processing
        mock_success = Mock()
        mock_success.article_id = "123456"
        mock_success.title = "Test Article"
        mock_success.processing_time = 1.0
        mock_success.conversion_result.word_count = 100
        mock_success.conversion_result.assets_summary = {
            'total_assets': 0, 'successful_downloads': 0, 'failed_downloads': 0, 'total_size_mb': 0
        }
        
        mock_process.return_value = [mock_success]
        
        result = runner.invoke(cli, [
            'batch',
            str(url_list_file),
            '--output-dir', str(temp_dir),
            '--parallel', '2'
        ])
        
        assert result.exit_code == 0
        assert 'BATCH PROCESSING SUMMARY' in result.output
    
    def test_validate_command_no_articles(self, runner, temp_dir):
        """Test validate command with no articles in directory."""
        result = runner.invoke(cli, [
            'validate',
            str(temp_dir)
        ])
        
        assert result.exit_code == 0
        assert 'No article files found' in result.output
    
    def test_validate_command_with_articles(self, runner, temp_dir):
        """Test validate command with sample articles."""
        # Create sample markdown file
        article_file = temp_dir / "123456_test-article.md"
        article_file.write_text("""---
title: "Test Article"
author: "test_author"
article_id: "123456"
---

# Test Article

This is a test article.
""")
        
        result = runner.invoke(cli, [
            'validate',
            str(temp_dir),
            '--no-check-links'  # Skip link checking for faster test
        ])
        
        assert result.exit_code == 0
        assert 'VALIDATION SUMMARY' in result.output
        assert 'Valid articles: 1' in result.output


class TestCLIOptions:
    """Test CLI options and flags."""
    
    @pytest.fixture
    def runner(self):
        """Create Click test runner."""
        return CliRunner()
    
    def test_convert_help(self, runner):
        """Test convert command help."""
        result = runner.invoke(cli, ['convert', '--help'])
        assert result.exit_code == 0
        assert '--output-dir' in result.output
        assert '--format' in result.output
        assert '--download-assets' in result.output
    
    def test_batch_help(self, runner):
        """Test batch command help."""
        result = runner.invoke(cli, ['batch', '--help'])
        assert result.exit_code == 0
        assert '--parallel' in result.output
        assert '--delay' in result.output
        assert '--resume' in result.output
    
    def test_validate_help(self, runner):
        """Test validate command help."""
        result = runner.invoke(cli, ['validate', '--help'])
        assert result.exit_code == 0
        assert '--check-links' in result.output
        assert '--check-assets' in result.output
        assert '--report-format' in result.output