"""
Convert command implementation.

Handles the 'convert' command for converting single Habr articles.
"""

import json
import click
from pathlib import Path
from typing import Optional, Dict, Any

from ..core.converter import HabrConverter, ConversionOptions, ConversionSuccess
from ..core.url_parser import URLParser
from ..utils.logging import setup_logging, get_logger
from ..utils.file_utils import write_json_report


@click.command()
@click.argument('habr_url', type=str)
@click.option(
    '--output-dir', '-o',
    type=click.Path(path_type=Path),
    default=Path('./converted'),
    help='Directory where converted articles will be saved'
)
@click.option(
    '--format', '-f',
    type=click.Choice(['markdown', 'html', 'text'], case_sensitive=False),
    default='markdown',
    help='Output format'
)
@click.option(
    '--download-assets/--no-download-assets', '-d',
    default=True,
    help='Download images and attachments'
)
@click.option(
    '--preserve-structure/--no-preserve-structure', '-p',
    default=True,
    help='Maintain original article structure'
)
@click.option(
    '--clean-html/--no-clean-html', '-c',
    default=True,
    help='Remove unnecessary HTML elements'
)
@click.option(
    '--timeout', '-t',
    type=int,
    default=30,
    help='Request timeout in seconds'
)
@click.option(
    '--user-agent', '-u',
    type=str,
    help='Custom user agent string'
)
@click.option(
    '--headers', '-h',
    type=str,
    help='Custom HTTP headers in JSON format'
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Enable verbose logging'
)
@click.option(
    '--log-file',
    type=click.Path(path_type=Path),
    help='Log file path'
)
@click.option(
    '--max-asset-size',
    type=int,
    default=50 * 1024 * 1024,
    help='Maximum asset file size in bytes (default: 50MB)'
)
@click.option(
    '--no-metadata',
    is_flag=True,
    help='Exclude metadata from output'
)
@click.option(
    '--report',
    type=click.Path(path_type=Path),
    help='Generate conversion report file (JSON format)'
)
def convert(
    habr_url: str,
    output_dir: Path,
    format: str,
    download_assets: bool,
    preserve_structure: bool,
    clean_html: bool,
    timeout: int,
    user_agent: Optional[str],
    headers: Optional[str],
    verbose: bool,
    log_file: Optional[Path],
    max_asset_size: int,
    no_metadata: bool,
    report: Optional[Path]
) -> None:
    """Convert a single Habr article from URL to specified format."""
    
    # Set up logging
    setup_logging(verbose=verbose, log_file=log_file)
    logger = get_logger(__name__)
    
    try:
        logger.info(f"Starting conversion of {habr_url}")
        
        # Parse custom headers if provided
        custom_headers = None
        if headers:
            try:
                custom_headers = json.loads(headers)
                if not isinstance(custom_headers, dict):
                    raise ValueError("Headers must be a JSON object")
            except json.JSONDecodeError as e:
                raise click.ClickException(f"Invalid JSON in headers: {e}")
        
        # Validate URL first
        url_parser = URLParser()
        if not url_parser.is_valid_habr_url(habr_url):
            raise click.ClickException(f"Invalid Habr URL: {habr_url}")
        
        # Set up conversion options
        options = ConversionOptions(
            output_dir=output_dir,
            format=format.lower(),
            download_assets=download_assets,
            preserve_structure=preserve_structure,
            clean_html=clean_html,
            timeout=timeout,
            user_agent=user_agent,
            custom_headers=custom_headers,
            include_metadata=not no_metadata,
            max_asset_size=max_asset_size
        )
        
        # Create converter and convert article
        converter = HabrConverter(options)
        
        click.echo(f"Converting article from: {habr_url}")
        click.echo(f"Output directory: {output_dir}")
        click.echo(f"Format: {format}")
        
        if verbose:
            click.echo(f"Options: download_assets={download_assets}, "
                      f"preserve_structure={preserve_structure}, "
                      f"clean_html={clean_html}")
        
        # Perform conversion
        result = converter.convert_article(habr_url)
        
        # Display results
        click.echo(click.style("✓ Conversion completed successfully!", fg='green'))
        click.echo(f"Title: {result.title}")
        click.echo(f"Article ID: {result.article_id}")
        click.echo(f"Output file: {result.output_file}")
        
        if result.assets_dir and result.assets_dir.exists():
            asset_count = len(list(result.assets_dir.iterdir()))
            click.echo(f"Assets directory: {result.assets_dir} ({asset_count} files)")
        
        click.echo(f"Processing time: {result.processing_time:.2f} seconds")
        
        # Display conversion statistics
        conversion_result = result.conversion_result
        if format.lower() == 'markdown':
            click.echo(f"Word count: {conversion_result.word_count}")
            click.echo(f"Estimated reading time: {conversion_result.estimated_reading_time} minutes")
        
        # Display asset statistics
        assets_summary = conversion_result.assets_summary
        if assets_summary['total_assets'] > 0:
            click.echo(f"Assets: {assets_summary['successful_downloads']}/{assets_summary['total_assets']} downloaded "
                      f"({assets_summary['total_size_mb']} MB)")
            
            if assets_summary['failed_downloads'] > 0:
                click.echo(click.style(
                    f"⚠ {assets_summary['failed_downloads']} assets failed to download",
                    fg='yellow'
                ))
        
        # Generate report if requested
        if report:
            report_data = {
                'conversion_info': {
                    'url': habr_url,
                    'article_id': result.article_id,
                    'title': result.title,
                    'output_file': str(result.output_file),
                    'assets_dir': str(result.assets_dir) if result.assets_dir else None,
                    'format': format,
                    'processing_time': result.processing_time,
                    'timestamp': result.conversion_result.metadata.get('published_date'),
                },
                'statistics': {
                    'word_count': conversion_result.word_count,
                    'estimated_reading_time': conversion_result.estimated_reading_time,
                },
                'assets': assets_summary,
                'metadata': conversion_result.metadata,
                'options': {
                    'download_assets': download_assets,
                    'preserve_structure': preserve_structure,
                    'clean_html': clean_html,
                    'include_metadata': not no_metadata,
                    'timeout': timeout,
                    'max_asset_size': max_asset_size,
                }
            }
            
            write_json_report(report_data, report)
            click.echo(f"Report saved to: {report}")
        
        logger.info("Conversion completed successfully")
        
    except click.ClickException:
        raise
    except Exception as e:
        logger.error(f"Conversion failed: {e}")
        if verbose:
            import traceback
            logger.error(traceback.format_exc())
        raise click.ClickException(f"Conversion failed: {e}")


if __name__ == '__main__':
    convert()