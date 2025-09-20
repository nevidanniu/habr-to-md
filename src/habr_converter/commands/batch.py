"""
Batch command implementation.

Handles the 'batch' command for processing multiple Habr articles from a URL list.
"""

import json
import time
import asyncio
from pathlib import Path
from typing import Optional, List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict

import click
from tqdm import tqdm

from ..core.converter import HabrConverter, ConversionOptions, ConversionSuccess
from ..core.url_parser import URLParser
from ..utils.logging import setup_logging, get_logger
from ..utils.file_utils import read_url_list, write_json_report, write_text_report


@click.command()
@click.argument('input_file', type=click.Path(exists=True, path_type=Path))
@click.option(
    '--output-dir', '-o',
    type=click.Path(path_type=Path),
    default=Path('./converted'),
    help='Base directory for all converted articles'
)
@click.option(
    '--format', '-f',
    type=click.Choice(['markdown', 'html', 'text'], case_sensitive=False),
    default='markdown',
    help='Output format'
)
@click.option(
    '--parallel', '-p',
    type=int,
    default=3,
    help='Number of parallel conversions'
)
@click.option(
    '--delay', '-d',
    type=float,
    default=1.0,
    help='Delay between requests in seconds'
)
@click.option(
    '--resume/--no-resume', '-r',
    default=False,
    help='Resume interrupted batch processing'
)
@click.option(
    '--skip-existing/--no-skip-existing', '-s',
    default=True,
    help='Skip articles that already exist'
)
@click.option(
    '--download-assets/--no-download-assets',
    default=True,
    help='Download images and attachments'
)
@click.option(
    '--preserve-structure/--no-preserve-structure',
    default=True,
    help='Maintain original article structure'
)
@click.option(
    '--clean-html/--no-clean-html',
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
    '--headers',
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
    help='Generate batch processing report file (JSON format)'
)
@click.option(
    '--continue-on-error/--stop-on-error',
    default=True,
    help='Continue processing other URLs if one fails'
)
def batch(
    input_file: Path,
    output_dir: Path,
    format: str,
    parallel: int,
    delay: float,
    resume: bool,
    skip_existing: bool,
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
    report: Optional[Path],
    continue_on_error: bool
) -> None:
    """Process multiple Habr articles from a list of URLs."""
    
    # Set up logging
    setup_logging(verbose=verbose, log_file=log_file)
    logger = get_logger(__name__)
    
    try:
        logger.info(f"Starting batch processing from {input_file}")
        
        # Parse custom headers if provided
        custom_headers = None
        if headers:
            try:
                custom_headers = json.loads(headers)
                if not isinstance(custom_headers, dict):
                    raise ValueError("Headers must be a JSON object")
            except json.JSONDecodeError as e:
                raise click.ClickException(f"Invalid JSON in headers: {e}")
        
        # Read URLs from input file
        try:
            urls = read_url_list(input_file)
            click.echo(f"Found {len(urls)} URLs in {input_file}")
        except Exception as e:
            raise click.ClickException(f"Failed to read input file: {e}")
        
        # Validate URLs
        url_parser = URLParser()
        valid_urls = []
        invalid_urls = []
        
        for url in urls:
            if url_parser.is_valid_habr_url(url):
                valid_urls.append(url)
            else:
                invalid_urls.append(url)
        
        if invalid_urls:
            click.echo(click.style(
                f"⚠ {len(invalid_urls)} invalid URLs found and will be skipped",
                fg='yellow'
            ))
            if verbose:
                for invalid_url in invalid_urls:
                    click.echo(f"  Invalid: {invalid_url}")
        
        if not valid_urls:
            raise click.ClickException("No valid Habr URLs found in input file")
        
        click.echo(f"Processing {len(valid_urls)} valid URLs")
        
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
        
        # Filter URLs if skip_existing is enabled
        if skip_existing:
            urls_to_process = []
            skipped_count = 0
            
            for url in valid_urls:
                try:
                    parsed_url = url_parser.parse(url)
                    # Check if output directory already exists (new structure)
                    potential_dirs = list(output_dir.glob(f"{parsed_url.article_id}_*"))
                    if potential_dirs:
                        skipped_count += 1
                        if verbose:
                            click.echo(f"Skipping existing: {url}")
                    else:
                        urls_to_process.append(url)
                except Exception:
                    urls_to_process.append(url)  # Include if can't parse
            
            if skipped_count > 0:
                click.echo(f"Skipped {skipped_count} existing articles")
            
            valid_urls = urls_to_process
        
        if not valid_urls:
            click.echo("All articles already exist. Use --no-skip-existing to reprocess.")
            return
        
        # Display processing info
        click.echo(f"Output directory: {output_dir}")
        click.echo(f"Format: {format}")
        click.echo(f"Parallel workers: {parallel}")
        click.echo(f"Delay between requests: {delay}s")
        click.echo()
        
        # Process URLs in parallel
        start_time = time.time()
        results = process_urls_parallel(
            valid_urls, options, parallel, delay, continue_on_error, verbose
        )
        total_time = time.time() - start_time
        
        # Analyze results
        successful_conversions = [r for r in results if isinstance(r, ConversionSuccess)]
        failed_conversions = [r for r in results if not isinstance(r, ConversionSuccess)]
        
        # Display summary
        click.echo()
        click.echo("="*60)
        click.echo("BATCH PROCESSING SUMMARY")
        click.echo("="*60)
        click.echo(f"Total URLs processed: {len(results)}")
        click.echo(click.style(f"✓ Successful conversions: {len(successful_conversions)}", fg='green'))
        
        if failed_conversions:
            click.echo(click.style(f"✗ Failed conversions: {len(failed_conversions)}", fg='red'))
        
        click.echo(f"Total processing time: {total_time:.2f} seconds")
        click.echo(f"Average time per article: {total_time/len(results):.2f} seconds")
        
        # Display statistics for successful conversions
        if successful_conversions:
            total_words = sum(r.conversion_result.word_count for r in successful_conversions)
            total_assets = sum(r.conversion_result.assets_summary['total_assets'] for r in successful_conversions)
            total_size_mb = sum(r.conversion_result.assets_summary['total_size_mb'] for r in successful_conversions)
            
            click.echo()
            click.echo("STATISTICS")
            click.echo("-" * 30)
            click.echo(f"Total words: {total_words:,}")
            click.echo(f"Total assets downloaded: {total_assets}")
            click.echo(f"Total asset size: {total_size_mb:.2f} MB")
        
        # Display failed conversions
        if failed_conversions and verbose:
            click.echo()
            click.echo("FAILED CONVERSIONS")
            click.echo("-" * 30)
            for failure in failed_conversions:
                click.echo(f"URL: {failure['url']}")
                click.echo(f"Error: {failure['error']}")
                click.echo()
        
        # Generate report if requested
        if report:
            report_data = {
                'batch_info': {
                    'input_file': str(input_file),
                    'total_urls': len(results),
                    'successful_conversions': len(successful_conversions),
                    'failed_conversions': len(failed_conversions),
                    'total_processing_time': total_time,
                    'average_time_per_article': total_time / len(results) if results else 0,
                    'options': {
                        'format': format,
                        'parallel_workers': parallel,
                        'delay': delay,
                        'download_assets': download_assets,
                        'preserve_structure': preserve_structure,
                        'clean_html': clean_html,
                        'skip_existing': skip_existing,
                        'continue_on_error': continue_on_error,
                    }
                },
                'successful_conversions': [
                    {
                        'article_id': r.article_id,
                        'title': r.title,
                        'output_file': str(r.output_file),
                        'processing_time': r.processing_time,
                        'word_count': r.conversion_result.word_count,
                        'assets_downloaded': r.conversion_result.assets_summary['successful_downloads'],
                    }
                    for r in successful_conversions
                ],
                'failed_conversions': failed_conversions,
                'statistics': {
                    'total_words': sum(r.conversion_result.word_count for r in successful_conversions),
                    'total_assets': sum(r.conversion_result.assets_summary['total_assets'] for r in successful_conversions),
                    'total_asset_size_mb': sum(r.conversion_result.assets_summary['total_size_mb'] for r in successful_conversions),
                }
            }
            
            write_json_report(report_data, report)
            click.echo(f"Detailed report saved to: {report}")
        
        logger.info(f"Batch processing completed: {len(successful_conversions)}/{len(results)} successful")
        
    except click.ClickException:
        raise
    except Exception as e:
        logger.error(f"Batch processing failed: {e}")
        if verbose:
            import traceback
            logger.error(traceback.format_exc())
        raise click.ClickException(f"Batch processing failed: {e}")


def process_urls_parallel(
    urls: List[str], 
    options: ConversionOptions, 
    parallel: int, 
    delay: float,
    continue_on_error: bool,
    verbose: bool
) -> List[Any]:
    """Process URLs in parallel with rate limiting."""
    
    results = []
    
    # Use ThreadPoolExecutor for parallel processing
    with ThreadPoolExecutor(max_workers=parallel) as executor:
        # Submit all tasks
        future_to_url = {}
        
        for i, url in enumerate(urls):
            # Add delay between submissions
            if i > 0 and delay > 0:
                time.sleep(delay)
            
            future = executor.submit(convert_single_url, url, options)
            future_to_url[future] = url
        
        # Collect results with progress bar
        with tqdm(total=len(urls), desc="Converting articles") as pbar:
            for future in as_completed(future_to_url):
                url = future_to_url[future]
                
                try:
                    result = future.result()
                    results.append(result)
                    
                    if isinstance(result, ConversionSuccess):
                        pbar.set_postfix_str(f"✓ {result.title[:40]}...")
                    else:
                        pbar.set_postfix_str(f"✗ Failed: {url[:40]}...")
                    
                except Exception as e:
                    error_result = {
                        'url': url,
                        'error': str(e),
                        'error_type': type(e).__name__
                    }
                    results.append(error_result)
                    
                    if verbose:
                        click.echo(f"\nError processing {url}: {e}")
                    
                    if not continue_on_error:
                        # Cancel remaining futures
                        for remaining_future in future_to_url:
                            if not remaining_future.done():
                                remaining_future.cancel()
                        break
                
                pbar.update(1)
    
    return results


def convert_single_url(url: str, options: ConversionOptions) -> Any:
    """Convert a single URL."""
    try:
        converter = HabrConverter(options)
        return converter.convert_article(url)
    except Exception as e:
        return {
            'url': url,
            'error': str(e),
            'error_type': type(e).__name__
        }


if __name__ == '__main__':
    batch()