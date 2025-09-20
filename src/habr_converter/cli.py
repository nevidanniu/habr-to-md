"""
Main CLI interface for the Habr converter.

This module provides the command-line interface entry point and coordinates
all the available commands (convert, batch, validate).
"""

import sys
from pathlib import Path

import click

from .commands.convert import convert
from .commands.batch import batch
from .commands.validate import validate
from . import __version__


@click.group()
@click.version_option(version=__version__, prog_name='habr-converter')
@click.help_option('--help', '-h')
def cli() -> None:
    """
    Habr Article to Markdown Converter
    
    A command-line tool to convert Habr.com articles to Markdown format
    with proper asset management and clean content extraction.
    
    Supported URL formats:
    - Standard: https://habr.com/ru/articles/{id}/
    - Short: https://habr.com/p/{id}/
    - Company: https://habr.com/ru/companies/{company}/articles/{id}/
    - Legacy: https://habr.com/ru/company/{company}/blog/{id}/
    
    Examples:
      habr-converter convert https://habr.com/ru/articles/948510/
      habr-converter batch urls.txt --parallel 5
      habr-converter validate ./converted
    """
    pass


# Add commands to the CLI group
cli.add_command(convert)
cli.add_command(batch)
cli.add_command(validate)


@cli.command()
def info() -> None:
    """Display information about supported URL formats and features."""
    
    click.echo(click.style("Habr Article to Markdown Converter", fg='cyan', bold=True))
    click.echo(f"Version: {__version__}")
    click.echo()
    
    click.echo(click.style("Supported URL Formats:", fg='green', bold=True))
    click.echo("  • Standard articles: https://habr.com/ru/articles/{id}/")
    click.echo("  • Short format: https://habr.com/p/{id}/")
    click.echo("  • Company articles: https://habr.com/ru/companies/{company}/articles/{id}/")
    click.echo("  • Legacy company: https://habr.com/ru/company/{company}/blog/{id}/")
    click.echo()
    
    click.echo(click.style("Features:", fg='green', bold=True))
    click.echo("  • Clean content extraction (removes ads, navigation, comments)")
    click.echo("  • Asset downloading (images, videos, attachments)")
    click.echo("  • Multiple output formats (Markdown, HTML, plain text)")
    click.echo("  • Batch processing with parallel downloads")
    click.echo("  • Article validation and link checking")
    click.echo("  • Structured metadata preservation")
    click.echo("  • Comprehensive error handling and logging")
    click.echo()
    
    click.echo(click.style("Quick Start:", fg='yellow', bold=True))
    click.echo("  1. Convert single article:")
    click.echo("     habr-converter convert https://habr.com/ru/articles/123456/")
    click.echo()
    click.echo("  2. Batch convert from URL list:")
    click.echo("     habr-converter batch urls.txt --output-dir ./articles")
    click.echo()
    click.echo("  3. Validate converted articles:")
    click.echo("     habr-converter validate ./articles")
    click.echo()
    
    click.echo(click.style("Documentation:", fg='blue', bold=True))
    click.echo("  Use --help with any command for detailed options")
    click.echo("  Example: habr-converter convert --help")


def main() -> None:
    """Main entry point for the CLI application."""
    try:
        cli()
    except KeyboardInterrupt:
        click.echo("\nOperation cancelled by user.", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {e}", err=True)
        sys.exit(1)


if __name__ == '__main__':
    main()