# Habr Article to Markdown Converter

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-passing-brightgreen.svg)](tests/)

A powerful command-line tool for converting Habr.com articles to well-formatted Markdown files with complete asset management. The tool extracts clean article content, downloads associated media files, and organizes them in a structured directory format that preserves the original article's layout and references.

## 🌟 Features

- **Clean Content Extraction**: Removes navigation, comments, advertisements, and other non-content elements
- **Multi-Format Support**: Convert to Markdown, HTML, or plain text
- **Asset Management**: Automatically downloads images, videos, and other media assets
- **Batch Processing**: Process multiple articles from a URL list with parallel downloads
- **URL Format Support**: Handles all Habr URL formats including company articles and legacy formats
- **Article Validation**: Verify converted articles and check for missing assets or broken links
- **Structured Metadata**: Preserves article metadata in YAML frontmatter
- **Comprehensive Logging**: Detailed logging with verbose mode support
- **Error Handling**: Robust error handling with meaningful error messages

## 📦 Installation

### From PyPI (Recommended)

```bash
pip install habr-converter
```

### From Source

```bash
git clone https://github.com/your-username/habr-to-md.git
cd habr-to-md
pip install -e .
```

### Development Installation

```bash
git clone https://github.com/your-username/habr-to-md.git
cd habr-to-md
pip install -e ".[dev]"
```

## 🚀 Quick Start

### Convert a Single Article

```bash
# Basic conversion
habr-converter convert https://habr.com/ru/articles/948510/

# Convert with custom output directory
habr-converter convert https://habr.com/ru/articles/948510/ --output-dir ./my-articles

# Convert to HTML format
habr-converter convert https://habr.com/ru/articles/948510/ --format html

# Convert without downloading assets
habr-converter convert https://habr.com/ru/articles/948510/ --no-download-assets
```

### Batch Convert Multiple Articles

First, create a text file with URLs (one per line):

```text
# urls.txt
https://habr.com/ru/articles/948510/
https://habr.com/p/123456/
https://habr.com/ru/companies/yandex/articles/789012/
```

Then run batch conversion:

```bash
# Basic batch conversion
habr-converter batch urls.txt

# Batch with parallel processing
habr-converter batch urls.txt --parallel 5 --delay 2

# Batch with custom output directory and format
habr-converter batch urls.txt --output-dir ./articles --format markdown
```

### Validate Converted Articles

```bash
# Validate articles in directory
habr-converter validate ./converted

# Validate with link checking disabled
habr-converter validate ./converted --no-check-links

# Generate JSON validation report
habr-converter validate ./converted --report-format json --output report.json
```

## 📖 Detailed Usage

### Convert Command

The `convert` command processes a single Habr article from URL to your desired format.

```bash
habr-converter convert <habr-url> [OPTIONS]
```

#### Supported URL Formats

| Format Type | URL Pattern | Example |
|-------------|-------------|---------|
| Standard | `https://habr.com/ru/articles/{id}/` | `https://habr.com/ru/articles/948510/` |
| Short | `https://habr.com/p/{id}/` | `https://habr.com/p/948510/` |
| Company | `https://habr.com/ru/companies/{company}/articles/{id}/` | `https://habr.com/ru/companies/yandex/articles/948510/` |
| Legacy Company | `https://habr.com/ru/company/{company}/blog/{id}/` | `https://habr.com/ru/company/yandex/blog/948510/` |

#### Convert Options

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--output-dir` | `-o` | `./converted` | Output directory for converted files |
| `--format` | `-f` | `markdown` | Output format (markdown, html, text) |
| `--download-assets` | `-d` | `True` | Download images and attachments |
| `--preserve-structure` | `-p` | `True` | Maintain original article structure |
| `--clean-html` | `-c` | `True` | Remove unnecessary HTML elements |
| `--timeout` | `-t` | `30` | Request timeout in seconds |
| `--user-agent` | `-u` | (default) | Custom user agent string |
| `--headers` | `-h` | None | Custom HTTP headers (JSON format) |
| `--verbose` | `-v` | `False` | Enable verbose logging |
| `--no-metadata` | | `False` | Exclude metadata from output |
| `--max-asset-size` | | `50MB` | Maximum asset file size |
| `--report` | | None | Generate conversion report file |

#### Examples

```bash
# Convert with verbose logging
habr-converter convert https://habr.com/ru/articles/948510/ --verbose

# Convert with custom headers
habr-converter convert https://habr.com/ru/articles/948510/ \
  --headers '{"X-Custom": "value"}'

# Convert to HTML without assets
habr-converter convert https://habr.com/ru/articles/948510/ \
  --format html --no-download-assets

# Convert with conversion report
habr-converter convert https://habr.com/ru/articles/948510/ \
  --report conversion-report.json
```

### Batch Command

The `batch` command processes multiple articles from a URL list file.

```bash
habr-converter batch <input-file> [OPTIONS]
```

#### Input File Format

Create a text file with one URL per line. Comments (lines starting with `#`) and empty lines are ignored:

```text
# My favorite Habr articles
https://habr.com/ru/articles/948510/
https://habr.com/p/123456/

# Company articles
https://habr.com/ru/companies/yandex/articles/789012/
https://habr.com/ru/company/google/blog/456789/
```

#### Batch Options

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--output-dir` | `-o` | `./converted` | Base output directory |
| `--parallel` | `-p` | `3` | Number of parallel conversions |
| `--delay` | `-d` | `1.0` | Delay between requests (seconds) |
| `--resume` | `-r` | `False` | Resume interrupted processing |
| `--skip-existing` | `-s` | `True` | Skip existing articles |
| `--continue-on-error` | | `True` | Continue if one conversion fails |

#### Examples

```bash
# Batch with high parallelism
habr-converter batch urls.txt --parallel 10 --delay 0.5

# Batch without skipping existing files
habr-converter batch urls.txt --no-skip-existing

# Batch with processing report
habr-converter batch urls.txt --report batch-report.json
```

### Validate Command

The `validate` command verifies the integrity of converted articles and their assets.

```bash
habr-converter validate <article-directory> [OPTIONS]
```

#### Validate Options

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--check-links` | `-l` | `True` | Verify external links are accessible |
| `--check-assets` | `-a` | `True` | Verify referenced assets exist |
| `--report-format` | `-f` | `text` | Report format (text, json, html) |
| `--output` | `-o` | None | Output file for validation report |
| `--timeout` | `-t` | `10` | Timeout for link checking |

#### Examples

```bash
# Basic validation
habr-converter validate ./converted

# Validation without link checking (faster)
habr-converter validate ./converted --no-check-links

# Generate detailed JSON report
habr-converter validate ./converted \
  --report-format json --output validation-report.json
```

## 📁 Output Structure

The tool organizes converted content in a structured format with each article in its own directory:

```
converted/
├── 948510_article-title/             # Article directory (ID_title)
│   ├── 948510_article-title.md      # Main article file
│   └── attachments/                  # Assets directory
│       ├── image1_a1b2c3d4.jpg     # Downloaded images
│       ├── image2_e5f6g7h8.png
│       └── video1_i9j0k1l2.mp4
├── 123456_another-article/
│   ├── 123456_another-article.md
│   └── attachments/
│       └── diagram_m3n4o5p6.svg
└── batch-report.json               # Processing report (if requested)
```

### Markdown Output Format

Articles are converted to Markdown with YAML frontmatter:

```markdown
---
title: "Article Title"
author: "author_name"
published_date: "2024-01-15T10:30:00Z"
original_url: "https://habr.com/ru/articles/948510/"
article_id: "948510"
tags: ["python", "web-development", "tutorial"]
estimated_reading_time: "5 min"
views: "1500"
likes: "42"
bookmarks: "15"
comments: "8"
---

# Article Title

Article content starts here...

![Image description](attachments/image1_a1b2c3d4.jpg)

## Section Heading

More content...
```

## ⚙️ Configuration

### Environment Variables

You can configure default behavior using environment variables:

```bash
export HABR_CONVERTER_OUTPUT_DIR="./my-articles"
export HABR_CONVERTER_TIMEOUT="60"
export HABR_CONVERTER_USER_AGENT="MyBot/1.0"
export HABR_CONVERTER_PARALLEL="5"
```

### Custom Headers

For advanced use cases, you can specify custom HTTP headers:

```bash
# Single header
habr-converter convert URL --headers '{"Authorization": "Bearer token"}'

# Multiple headers
habr-converter convert URL --headers '{
  "Authorization": "Bearer token",
  "X-Custom-Header": "value"
}'
```

## 🧪 Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=habr_converter

# Run specific test categories
pytest tests/unit/          # Unit tests only
pytest tests/integration/   # Integration tests only

# Run with verbose output
pytest -v
```

### Test Structure

```
tests/
├── conftest.py              # Test configuration and fixtures
├── unit/                    # Unit tests
│   ├── test_url_parser.py
│   ├── test_content_extractor.py
│   ├── test_asset_downloader.py
│   ├── test_markdown_converter.py
│   └── test_cli.py
├── integration/             # Integration tests
│   └── test_workflow.py
└── fixtures/                # Test data files
    ├── sample_article.html
    └── sample_urls.txt
```

## 🐛 Troubleshooting

### Common Issues

**1. Network Timeouts**
```bash
# Increase timeout
habr-converter convert URL --timeout 60
```

**2. Rate Limiting**
```bash
# Add delay between requests
habr-converter batch urls.txt --delay 3
```

**3. Asset Download Failures**
```bash
# Skip asset downloading
habr-converter convert URL --no-download-assets

# Increase asset size limit
habr-converter convert URL --max-asset-size 104857600  # 100MB
```

**4. Memory Issues with Large Articles**
```bash
# Process with smaller parallel workers
habr-converter batch urls.txt --parallel 1
```

### Debug Mode

Enable verbose logging for troubleshooting:

```bash
habr-converter convert URL --verbose --log-file debug.log
```

### Error Codes

- `0`: Success
- `1`: General error
- `2`: Invalid URL
- `3`: Network error
- `4`: File system error
- `5`: Validation error

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

### Development Setup

```bash
# Clone the repository
git clone https://github.com/your-username/habr-to-md.git
cd habr-to-md

# Install in development mode
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install

# Run tests
pytest

# Format code
black src/ tests/
flake8 src/ tests/
```

### Reporting Issues

Please report issues on our [GitHub Issues](https://github.com/your-username/habr-to-md/issues) page.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Habr.com](https://habr.com) for providing excellent technical content
- [Beautiful Soup](https://www.crummy.com/software/BeautifulSoup/) for HTML parsing
- [Click](https://click.palletsprojects.com/) for the CLI framework
- [html2text](https://github.com/Alir3z4/html2text/) for HTML to Markdown conversion

## 📊 Statistics

- **Lines of Code**: ~3,000
- **Test Coverage**: >90%
- **Supported Python Versions**: 3.8+
- **Dependencies**: 11 core, 7 development

---

**Happy converting!** 🎉

If you find this tool useful, please consider giving it a ⭐ on GitHub!