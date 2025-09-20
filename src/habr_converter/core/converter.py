"""
Main Habr Converter class that orchestrates the conversion process.

This class coordinates URL parsing, content extraction, asset downloading,
and Markdown conversion to provide a complete article conversion workflow.
"""

import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

from .url_parser import URLParser, ParsedHabrURL
from .content_extractor import ContentExtractor, ArticleContent
from .asset_downloader import AssetDownloader, AssetInfo
from .markdown_converter import MarkdownConverter, ConversionResult


@dataclass
class ConversionOptions:
    """Options for article conversion."""
    
    output_dir: Path
    format: str = "markdown"
    download_assets: bool = True
    preserve_structure: bool = True
    clean_html: bool = True
    timeout: int = 30
    user_agent: Optional[str] = None
    custom_headers: Optional[Dict[str, str]] = None
    include_metadata: bool = True
    max_asset_size: int = 50 * 1024 * 1024  # 50MB


@dataclass
class ConversionSuccess:
    """Result of a successful conversion operation."""
    
    article_id: str
    title: str
    output_file: Path
    assets_dir: Optional[Path]
    conversion_result: ConversionResult
    processing_time: float


@dataclass
class ConversionError:
    """Result of a failed conversion operation."""
    
    url: str
    error_type: str
    error_message: str
    processing_time: float


class HabrConverter:
    """Main converter class for Habr articles."""
    
    def __init__(self, options: ConversionOptions) -> None:
        """
        Initialize the Habr converter.
        
        Args:
            options: Configuration options for conversion
        """
        self.options = options
        self.logger = logging.getLogger(__name__)
        
        # Initialize components
        self.url_parser = URLParser()
        self.content_extractor = ContentExtractor(
            timeout=options.timeout,
            user_agent=options.user_agent,
            custom_headers=options.custom_headers
        )
        self.asset_downloader = AssetDownloader(
            timeout=options.timeout,
            user_agent=options.user_agent,
            max_file_size=options.max_asset_size
        )
        self.markdown_converter = MarkdownConverter(
            preserve_structure=options.preserve_structure,
            include_metadata=options.include_metadata
        )
        
        # Create output directory
        self.options.output_dir.mkdir(parents=True, exist_ok=True)
    
    def convert_article(self, url: str) -> ConversionSuccess:
        """
        Convert a single Habr article to Markdown.
        
        Args:
            url: Habr article URL
            
        Returns:
            ConversionSuccess object with conversion results
            
        Raises:
            ValueError: If conversion fails
        """
        import time
        start_time = time.time()
        
        try:
            # Parse URL
            self.logger.info(f"Parsing URL: {url}")
            parsed_url = self.url_parser.parse(url)
            
            # Extract content
            self.logger.info(f"Extracting content for article {parsed_url.article_id}")
            article_content = self.content_extractor.extract(
                parsed_url.normalized_url,
                parsed_url.article_id,
                self.options.clean_html
            )
            
            # Create article directory based on title
            article_dir_name = self._generate_safe_directory_name(
                article_content.title, parsed_url.article_id
            )
            article_dir = self.options.output_dir / article_dir_name
            article_dir.mkdir(parents=True, exist_ok=True)
            
            # Download assets if requested
            downloaded_assets: List[AssetInfo] = []
            assets_dir = None
            
            if self.options.download_assets:
                self.logger.info(f"Downloading assets for article {parsed_url.article_id}")
                updated_html, downloaded_assets = self.asset_downloader.download_assets(
                    article_content.content_html,
                    article_dir
                )
                article_content.content_html = updated_html
                assets_dir = article_dir / "attachments"
            
            # Convert to requested format
            if self.options.format.lower() == "markdown":
                self.logger.info(f"Converting to Markdown for article {parsed_url.article_id}")
                conversion_result = self.markdown_converter.convert(
                    article_content, downloaded_assets
                )
                
                # Save Markdown file in article directory
                output_filename = self._generate_output_filename(
                    article_content.title, parsed_url.article_id, "md"
                )
                output_file = article_dir / output_filename
                
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(conversion_result.markdown_content)
                
            elif self.options.format.lower() == "html":
                # Save as cleaned HTML in article directory
                output_filename = self._generate_output_filename(
                    article_content.title, parsed_url.article_id, "html"
                )
                output_file = article_dir / output_filename
                
                # Create minimal HTML wrapper
                html_content = self._create_html_wrapper(article_content)
                
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                
                # Create dummy conversion result for HTML
                conversion_result = ConversionResult(
                    markdown_content="",
                    metadata={
                        'title': article_content.title,
                        'author': article_content.author,
                        'article_id': article_content.article_id,
                    },
                    assets_summary=self.asset_downloader.get_download_summary(),
                    word_count=0,
                    estimated_reading_time=0
                )
                
            elif self.options.format.lower() == "text":
                # Save as plain text
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(article_content.content_html, 'html.parser')
                text_content = soup.get_text()
                
                output_filename = self._generate_output_filename(
                    article_content.title, parsed_url.article_id, "txt"
                )
                output_file = article_dir / output_filename
                
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(f"Title: {article_content.title}\n")
                    f.write(f"Author: {article_content.author}\n")
                    f.write(f"URL: {article_content.article_url}\n\n")
                    f.write(text_content)
                
                # Create dummy conversion result for text
                conversion_result = ConversionResult(
                    markdown_content="",
                    metadata={
                        'title': article_content.title,
                        'author': article_content.author,
                        'article_id': article_content.article_id,
                    },
                    assets_summary=self.asset_downloader.get_download_summary(),
                    word_count=len(text_content.split()),
                    estimated_reading_time=max(1, len(text_content.split()) // 200)
                )
            
            else:
                raise ValueError(f"Unsupported output format: {self.options.format}")
            
            processing_time = time.time() - start_time
            
            self.logger.info(
                f"Successfully converted article {parsed_url.article_id} "
                f"in {processing_time:.2f} seconds"
            )
            
            return ConversionSuccess(
                article_id=parsed_url.article_id,
                title=article_content.title,
                output_file=output_file,
                assets_dir=assets_dir,
                conversion_result=conversion_result,
                processing_time=processing_time
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"Failed to convert article from {url}: {e}"
            self.logger.error(error_msg)
            raise ValueError(error_msg)
    
    def _generate_safe_directory_name(self, title: str, article_id: str) -> str:
        """Generate a safe directory name based on article title."""
        import re
        
        # Clean title for directory name
        safe_title = re.sub(r'[^\w\s-]', '', title).strip()
        safe_title = re.sub(r'[-\s]+', '-', safe_title)
        
        # Limit length
        if len(safe_title) > 60:
            safe_title = safe_title[:60].rstrip('-')
        
        # Ensure we have something
        if not safe_title:
            safe_title = "article"
        
        # Add article ID prefix for uniqueness
        return f"{article_id}_{safe_title}"
    
    def _generate_output_filename(self, title: str, article_id: str, extension: str) -> str:
        """Generate a safe output filename."""
        import re
        
        # Clean title for filename
        safe_title = re.sub(r'[^\w\s-]', '', title).strip()
        safe_title = re.sub(r'[-\s]+', '-', safe_title)
        
        # Limit length
        if len(safe_title) > 50:
            safe_title = safe_title[:50].rstrip('-')
        
        # Ensure we have something
        if not safe_title:
            safe_title = "article"
        
        return f"{article_id}_{safe_title}.{extension}"
    
    def _create_html_wrapper(self, article_content: ArticleContent) -> str:
        """Create HTML wrapper for article content."""
        html_template = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{article_content.title}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            line-height: 1.6;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            color: #333;
        }}
        .article-header {{
            border-bottom: 1px solid #eee;
            margin-bottom: 30px;
            padding-bottom: 20px;
        }}
        .article-meta {{
            color: #666;
            font-size: 0.9em;
            margin-top: 10px;
        }}
        .article-content {{
            font-size: 16px;
        }}
        code {{
            background-color: #f5f5f5;
            padding: 2px 4px;
            border-radius: 3px;
            font-family: 'Courier New', monospace;
        }}
        pre {{
            background-color: #f5f5f5;
            padding: 15px;
            border-radius: 5px;
            overflow-x: auto;
        }}
        blockquote {{
            border-left: 4px solid #ddd;
            margin: 0;
            padding-left: 20px;
            color: #666;
        }}
        img {{
            max-width: 100%;
            height: auto;
        }}
    </style>
</head>
<body>
    <article>
        <header class="article-header">
            <h1>{article_content.title}</h1>
            <div class="article-meta">
                <p><strong>Author:</strong> {article_content.author}</p>
                {f'<p><strong>Published:</strong> {article_content.published_date}</p>' if article_content.published_date else ''}
                {f'<p><strong>Company:</strong> {article_content.company_name}</p>' if article_content.company_name else ''}
                <p><strong>Original URL:</strong> <a href="{article_content.article_url}">{article_content.article_url}</a></p>
            </div>
        </header>
        <div class="article-content">
            {article_content.content_html}
        </div>
    </article>
</body>
</html>"""
        return html_template
    
    def get_conversion_summary(self) -> Dict[str, Any]:
        """Get summary of conversion operations."""
        return {
            'assets_summary': self.asset_downloader.get_download_summary(),
            'output_directory': str(self.options.output_dir),
            'format': self.options.format,
            'options': {
                'download_assets': self.options.download_assets,
                'preserve_structure': self.options.preserve_structure,
                'clean_html': self.options.clean_html,
                'include_metadata': self.options.include_metadata,
            }
        }