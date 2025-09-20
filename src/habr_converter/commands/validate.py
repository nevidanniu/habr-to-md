"""
Validate command implementation.

Handles the 'validate' command for verifying converted articles and their assets.
"""

import re
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from urllib.parse import urlparse

import click
import requests
from bs4 import BeautifulSoup

from ..utils.logging import setup_logging, get_logger
from ..utils.file_utils import write_json_report, write_text_report, format_file_size


@dataclass
class ValidationIssue:
    """Represents a validation issue found in an article."""
    
    type: str  # 'missing_asset', 'broken_link', 'invalid_reference', etc.
    severity: str  # 'error', 'warning', 'info'
    message: str
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    url: Optional[str] = None


@dataclass
class ArticleValidationResult:
    """Result of validating a single article."""
    
    article_path: Path
    article_id: Optional[str]
    title: Optional[str]
    is_valid: bool
    issues: List[ValidationIssue]
    asset_count: int
    missing_assets: int
    broken_links: int
    file_size: int


class ArticleValidator:
    """Validates converted articles and their assets."""
    
    def __init__(self, check_links: bool = True, check_assets: bool = True,
                 timeout: int = 10) -> None:
        """
        Initialize the validator.
        
        Args:
            check_links: Whether to verify external links
            check_assets: Whether to verify asset files exist
            timeout: Timeout for link checking
        """
        self.check_links = check_links
        self.check_assets = check_assets
        self.timeout = timeout
        self.logger = get_logger(__name__)
        
        # Session for link checking
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def validate_article(self, article_path: Path) -> ArticleValidationResult:
        """
        Validate a single article file.
        
        Args:
            article_path: Path to the article file
            
        Returns:
            ArticleValidationResult with validation results
        """
        issues = []
        
        # Check if file exists and is readable
        if not article_path.exists():
            issues.append(ValidationIssue(
                type='missing_file',
                severity='error',
                message=f"Article file not found: {article_path}",
                file_path=str(article_path)
            ))
            return ArticleValidationResult(
                article_path=article_path,
                article_id=None,
                title=None,
                is_valid=False,
                issues=issues,
                asset_count=0,
                missing_assets=0,
                broken_links=0,
                file_size=0
            )
        
        try:
            # Read file content
            content = article_path.read_text(encoding='utf-8')
            file_size = article_path.stat().st_size
            
            # Extract metadata
            article_id, title = self._extract_metadata(content)
            
            # Validate content structure
            issues.extend(self._validate_content_structure(content, article_path))
            
            # Find and validate assets
            asset_references = self._find_asset_references(content)
            asset_count = len(asset_references)
            missing_assets = 0
            
            if self.check_assets:
                missing_assets = self._validate_assets(
                    asset_references, article_path, issues
                )
            
            # Find and validate links
            link_references = self._find_link_references(content)
            broken_links = 0
            
            if self.check_links:
                broken_links = self._validate_links(
                    link_references, article_path, issues
                )
            
            # Determine overall validity
            error_count = len([i for i in issues if i.severity == 'error'])
            is_valid = error_count == 0
            
            return ArticleValidationResult(
                article_path=article_path,
                article_id=article_id,
                title=title,
                is_valid=is_valid,
                issues=issues,
                asset_count=asset_count,
                missing_assets=missing_assets,
                broken_links=broken_links,
                file_size=file_size
            )
            
        except Exception as e:
            issues.append(ValidationIssue(
                type='read_error',
                severity='error',
                message=f"Failed to read article file: {e}",
                file_path=str(article_path)
            ))
            
            return ArticleValidationResult(
                article_path=article_path,
                article_id=None,
                title=None,
                is_valid=False,
                issues=issues,
                asset_count=0,
                missing_assets=0,
                broken_links=0,
                file_size=0
            )
    
    def _extract_metadata(self, content: str) -> Tuple[Optional[str], Optional[str]]:
        """Extract article ID and title from content."""
        article_id = None
        title = None
        
        # Try to extract from YAML frontmatter
        if content.startswith('---'):
            yaml_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
            if yaml_match:
                yaml_content = yaml_match.group(1)
                
                # Extract article_id
                id_match = re.search(r'^article_id:\s*"?([^"\n]+)"?', yaml_content, re.MULTILINE)
                if id_match:
                    article_id = id_match.group(1).strip()
                
                # Extract title
                title_match = re.search(r'^title:\s*"([^"]+)"', yaml_content, re.MULTILINE)
                if title_match:
                    title = title_match.group(1)
                else:
                    # Try without quotes
                    title_match = re.search(r'^title:\s*([^\n]+)', yaml_content, re.MULTILINE)
                    if title_match:
                        title = title_match.group(1).strip()
        
        # Fallback: try to extract from filename
        if not article_id:
            filename = Path(content).stem if hasattr(content, 'stem') else ""
            id_match = re.match(r'^(\d+)_', filename)
            if id_match:
                article_id = id_match.group(1)
        
        # Fallback: try to extract title from first heading
        if not title:
            heading_match = re.search(r'^# (.+)$', content, re.MULTILINE)
            if heading_match:
                title = heading_match.group(1).strip()
        
        return article_id, title
    
    def _validate_content_structure(self, content: str, article_path: Path) -> List[ValidationIssue]:
        """Validate basic content structure."""
        issues = []
        
        # Check for empty content
        if not content.strip():
            issues.append(ValidationIssue(
                type='empty_content',
                severity='error',
                message="Article content is empty",
                file_path=str(article_path)
            ))
            return issues
        
        # Check for basic markdown structure (if it's a markdown file)
        if article_path.suffix.lower() == '.md':
            # Should have at least one heading
            if not re.search(r'^#+ ', content, re.MULTILINE):
                issues.append(ValidationIssue(
                    type='missing_headings',
                    severity='warning',
                    message="No headings found in markdown content",
                    file_path=str(article_path)
                ))
            
            # Check for malformed markdown links
            malformed_links = re.findall(r'\[([^\]]*)\]\([^)]*\s[^)]*\)', content)
            if malformed_links:
                issues.append(ValidationIssue(
                    type='malformed_links',
                    severity='warning',
                    message=f"Found {len(malformed_links)} potentially malformed links with spaces in URLs",
                    file_path=str(article_path)
                ))
            
            # Check for unclosed code blocks
            code_block_count = len(re.findall(r'^```', content, re.MULTILINE))
            if code_block_count % 2 != 0:
                issues.append(ValidationIssue(
                    type='unclosed_code_blocks',
                    severity='error',
                    message="Unclosed code blocks detected (odd number of ``` markers)",
                    file_path=str(article_path)
                ))
        
        return issues
    
    def _find_asset_references(self, content: str) -> List[str]:
        """Find all asset references in content."""
        asset_refs = []
        
        # Find markdown image references
        img_refs = re.findall(r'!\[[^\]]*\]\(([^)]+)\)', content)
        asset_refs.extend(img_refs)
        
        # Find HTML image references
        html_imgs = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', content, re.IGNORECASE)
        asset_refs.extend(html_imgs)
        
        # Find other media references
        media_refs = re.findall(r'<(?:video|audio)[^>]+src=["\']([^"\']+)["\']', content, re.IGNORECASE)
        asset_refs.extend(media_refs)
        
        # Filter out external URLs and data URLs
        local_assets = []
        for ref in asset_refs:
            if not ref.startswith(('http://', 'https://', 'data:', 'mailto:', '#')):
                local_assets.append(ref)
        
        return local_assets
    
    def _validate_assets(self, asset_refs: List[str], article_path: Path, 
                        issues: List[ValidationIssue]) -> int:
        """Validate that referenced assets exist."""
        missing_count = 0
        article_dir = article_path.parent
        
        for asset_ref in asset_refs:
            # Try new structure first (attachments/ folder)
            if asset_ref.startswith('attachments/'):
                asset_path = article_dir / asset_ref
            else:
                # Fallback to old structure or direct path
                asset_path = article_dir / asset_ref
            
            if not asset_path.exists():
                missing_count += 1
                issues.append(ValidationIssue(
                    type='missing_asset',
                    severity='error',
                    message=f"Referenced asset not found: {asset_ref}",
                    file_path=str(article_path),
                    url=asset_ref
                ))
            else:
                # Check if asset is readable
                try:
                    asset_path.stat()
                except Exception as e:
                    issues.append(ValidationIssue(
                        type='unreadable_asset',
                        severity='warning',
                        message=f"Asset exists but cannot be accessed: {asset_ref} ({e})",
                        file_path=str(article_path),
                        url=asset_ref
                    ))
        
        return missing_count
    
    def _find_link_references(self, content: str) -> List[str]:
        """Find all external link references in content."""
        links = []
        
        # Find markdown links
        md_links = re.findall(r'\[([^\]]*)\]\(([^)]+)\)', content)
        for _, url in md_links:
            if url.startswith(('http://', 'https://')):
                links.append(url)
        
        # Find HTML links
        html_links = re.findall(r'<a[^>]+href=["\']([^"\']+)["\']', content, re.IGNORECASE)
        for url in html_links:
            if url.startswith(('http://', 'https://')):
                links.append(url)
        
        return list(set(links))  # Remove duplicates
    
    def _validate_links(self, links: List[str], article_path: Path, 
                       issues: List[ValidationIssue]) -> int:
        """Validate that external links are accessible."""
        broken_count = 0
        
        for link in links:
            try:
                response = self.session.head(link, timeout=self.timeout, allow_redirects=True)
                if response.status_code >= 400:
                    broken_count += 1
                    issues.append(ValidationIssue(
                        type='broken_link',
                        severity='warning',
                        message=f"Link returned status {response.status_code}: {link}",
                        file_path=str(article_path),
                        url=link
                    ))
            except Exception as e:
                broken_count += 1
                issues.append(ValidationIssue(
                    type='broken_link',
                    severity='warning',
                    message=f"Link check failed: {link} ({e})",
                    file_path=str(article_path),
                    url=link
                ))
        
        return broken_count


@click.command()
@click.argument('article_directory', type=click.Path(exists=True, path_type=Path))
@click.option(
    '--check-links/--no-check-links', '-l',
    default=True,
    help='Verify all external links are accessible'
)
@click.option(
    '--check-assets/--no-check-assets', '-a',
    default=True,
    help='Verify all referenced assets exist'
)
@click.option(
    '--report-format', '-f',
    type=click.Choice(['text', 'json', 'html'], case_sensitive=False),
    default='text',
    help='Report output format'
)
@click.option(
    '--output', '-o',
    type=click.Path(path_type=Path),
    help='Output file for the validation report'
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Enable verbose output'
)
@click.option(
    '--timeout', '-t',
    type=int,
    default=10,
    help='Timeout for link checking in seconds'
)
def validate(
    article_directory: Path,
    check_links: bool,
    check_assets: bool,
    report_format: str,
    output: Optional[Path],
    verbose: bool,
    timeout: int
) -> None:
    """Validate converted articles and their assets."""
    
    # Set up logging
    setup_logging(verbose=verbose)
    logger = get_logger(__name__)
    
    try:
        logger.info(f"Starting validation of articles in {article_directory}")
        
        # Find all article files in subdirectories
        article_files = []
        
        # Look for articles in subdirectories (new structure)
        for subdir in article_directory.iterdir():
            if subdir.is_dir():
                for pattern in ['*.md', '*.html', '*.txt']:
                    article_files.extend(subdir.glob(pattern))
        
        # Also check root directory for backward compatibility
        for pattern in ['*.md', '*.html', '*.txt']:
            article_files.extend(article_directory.glob(pattern))
        
        if not article_files:
            click.echo("No article files found in the specified directory.")
            return
        
        click.echo(f"Found {len(article_files)} article files to validate")
        click.echo(f"Check links: {check_links}")
        click.echo(f"Check assets: {check_assets}")
        click.echo()
        
        # Initialize validator
        validator = ArticleValidator(
            check_links=check_links,
            check_assets=check_assets,
            timeout=timeout
        )
        
        # Validate each article
        validation_results = []
        
        with click.progressbar(article_files, label='Validating articles') as files:
            for article_file in files:
                result = validator.validate_article(article_file)
                validation_results.append(result)
        
        # Analyze results
        valid_articles = [r for r in validation_results if r.is_valid]
        invalid_articles = [r for r in validation_results if not r.is_valid]
        
        total_issues = sum(len(r.issues) for r in validation_results)
        total_errors = sum(len([i for i in r.issues if i.severity == 'error']) 
                          for r in validation_results)
        total_warnings = sum(len([i for i in r.issues if i.severity == 'warning']) 
                            for r in validation_results)
        
        # Display summary
        click.echo()
        click.echo("="*60)
        click.echo("VALIDATION SUMMARY")
        click.echo("="*60)
        click.echo(f"Total articles: {len(validation_results)}")
        click.echo(click.style(f"✓ Valid articles: {len(valid_articles)}", fg='green'))
        
        if invalid_articles:
            click.echo(click.style(f"✗ Invalid articles: {len(invalid_articles)}", fg='red'))
        
        click.echo(f"Total issues found: {total_issues}")
        if total_errors > 0:
            click.echo(click.style(f"  Errors: {total_errors}", fg='red'))
        if total_warnings > 0:
            click.echo(click.style(f"  Warnings: {total_warnings}", fg='yellow'))
        
        # Display statistics
        if validation_results:
            total_size = sum(r.file_size for r in validation_results)
            total_assets = sum(r.asset_count for r in validation_results)
            total_missing_assets = sum(r.missing_assets for r in validation_results)
            total_broken_links = sum(r.broken_links for r in validation_results)
            
            click.echo()
            click.echo("STATISTICS")
            click.echo("-" * 30)
            click.echo(f"Total file size: {format_file_size(total_size)}")
            click.echo(f"Total assets referenced: {total_assets}")
            if check_assets and total_missing_assets > 0:
                click.echo(click.style(f"Missing assets: {total_missing_assets}", fg='red'))
            if check_links and total_broken_links > 0:
                click.echo(click.style(f"Broken links: {total_broken_links}", fg='yellow'))
        
        # Show detailed issues if verbose
        if verbose and invalid_articles:
            click.echo()
            click.echo("DETAILED ISSUES")
            click.echo("-" * 40)
            
            for result in invalid_articles:
                click.echo(f"\nFile: {result.article_path.name}")
                if result.title:
                    click.echo(f"Title: {result.title}")
                
                for issue in result.issues:
                    color = 'red' if issue.severity == 'error' else 'yellow'
                    click.echo(click.style(f"  {issue.severity.upper()}: {issue.message}", fg=color))
        
        # Generate report if requested
        if output or report_format != 'text':
            report_data = {
                'validation_summary': {
                    'total_articles': len(validation_results),
                    'valid_articles': len(valid_articles),
                    'invalid_articles': len(invalid_articles),
                    'total_issues': total_issues,
                    'total_errors': total_errors,
                    'total_warnings': total_warnings,
                    'check_links': check_links,
                    'check_assets': check_assets,
                },
                'statistics': {
                    'total_file_size_bytes': sum(r.file_size for r in validation_results),
                    'total_assets': sum(r.asset_count for r in validation_results),
                    'missing_assets': sum(r.missing_assets for r in validation_results),
                    'broken_links': sum(r.broken_links for r in validation_results),
                },
                'articles': [
                    {
                        'file_path': str(r.article_path),
                        'article_id': r.article_id,
                        'title': r.title,
                        'is_valid': r.is_valid,
                        'file_size': r.file_size,
                        'asset_count': r.asset_count,
                        'missing_assets': r.missing_assets,
                        'broken_links': r.broken_links,
                        'issues': [
                            {
                                'type': i.type,
                                'severity': i.severity,
                                'message': i.message,
                                'file_path': i.file_path,
                                'line_number': i.line_number,
                                'url': i.url,
                            }
                            for i in r.issues
                        ]
                    }
                    for r in validation_results
                ]
            }
            
            if output:
                if report_format.lower() == 'json':
                    write_json_report(report_data, output)
                else:
                    # Generate text report
                    report_text = generate_text_report(report_data)
                    write_text_report(report_text, output)
                
                click.echo(f"Validation report saved to: {output}")
        
        logger.info("Validation completed")
        
        # Exit with error code if there are validation errors
        if total_errors > 0:
            raise click.ClickException("Validation failed: errors found in articles")
        
    except click.ClickException:
        raise
    except Exception as e:
        logger.error(f"Validation failed: {e}")
        if verbose:
            import traceback
            logger.error(traceback.format_exc())
        raise click.ClickException(f"Validation failed: {e}")


def generate_text_report(report_data: Dict[str, Any]) -> str:
    """Generate a text format validation report."""
    summary = report_data['validation_summary']
    stats = report_data['statistics']
    articles = report_data['articles']
    
    lines = [
        "HABR CONVERTER VALIDATION REPORT",
        "=" * 50,
        "",
        "SUMMARY",
        "-" * 20,
        f"Total articles: {summary['total_articles']}",
        f"Valid articles: {summary['valid_articles']}",
        f"Invalid articles: {summary['invalid_articles']}",
        f"Total issues: {summary['total_issues']}",
        f"  Errors: {summary['total_errors']}",
        f"  Warnings: {summary['total_warnings']}",
        "",
        "STATISTICS",
        "-" * 20,
        f"Total file size: {format_file_size(stats['total_file_size_bytes'])}",
        f"Total assets: {stats['total_assets']}",
        f"Missing assets: {stats['missing_assets']}",
        f"Broken links: {stats['broken_links']}",
        "",
    ]
    
    # Add detailed article information
    if articles:
        lines.extend([
            "ARTICLE DETAILS",
            "-" * 30,
            ""
        ])
        
        for article in articles:
            status = "✓ VALID" if article['is_valid'] else "✗ INVALID"
            lines.extend([
                f"File: {Path(article['file_path']).name}",
                f"Status: {status}",
                f"Title: {article['title'] or 'N/A'}",
                f"Article ID: {article['article_id'] or 'N/A'}",
                f"File size: {format_file_size(article['file_size'])}",
                f"Assets: {article['asset_count']} (missing: {article['missing_assets']})",
                f"Broken links: {article['broken_links']}",
            ])
            
            if article['issues']:
                lines.append("Issues:")
                for issue in article['issues']:
                    lines.append(f"  {issue['severity'].upper()}: {issue['message']}")
            
            lines.append("")
    
    return "\n".join(lines)


if __name__ == '__main__':
    validate()