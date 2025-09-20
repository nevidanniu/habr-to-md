# Habr Article to Markdown Converter CLI Tool

## Overview

The Habr Article to Markdown Converter is a Python command-line interface (CLI) utility specifically designed to convert Habr.com articles into well-formatted Markdown files with proper asset management. The tool extracts clean article content (excluding navigation, comments, and advertisements), downloads associated media files, and organizes them in a structured directory format that preserves the original article's layout and references.

### Core Value Proposition
- Automated conversion of Habr.com articles to portable Markdown format
- Clean content extraction excluding navigation, comments, and advertisements
- Preservation of media assets with proper local references
- Structured organization of converted content for easy archival and sharing
- Support for all Habr URL formats including company articles and legacy formats

## Tool Overview & Core Value

### Primary Use Cases
- Archival of Habr articles for research and documentation
- Offline reading of technical articles from Habr
- Content migration from Habr to other platforms
- Creating portable collections of Habr technical content
- Building local knowledge bases from Habr articles

### Target Audience
- Content creators and writers
- Researchers and academics
- Documentation teams
- Content archivists

## Command Reference

### Primary Commands

#### `habr-converter convert`
Converts a single Habr article from URL to Markdown format.

**Usage:**
```
habr-converter convert <habr-url> [options]
```

#### `habr-converter batch`
Processes multiple Habr articles from a list of URLs.

**Usage:**
```
habr-converter batch <input-file> [options]
```

#### `habr-converter validate`
Validates the integrity of converted articles and their assets.

**Usage:**
```
habr-converter validate <article-directory>
```

## Command Details

### Convert Command

#### Arguments
| Argument | Type | Required | Description |
|----------|------|----------|-------------|
| habr-url | string | Yes | Valid Habr.com article URL |

#### Supported URL Formats
| Format Type | URL Pattern | Example |
|-------------|-------------|----------|
| Standard articles | `https://habr.com/ru/articles/{id}/` | `https://habr.com/ru/articles/948510/` |
| Short format | `https://habr.com/p/{id}/` | `https://habr.com/p/948510/` |
| Company articles | `https://habr.com/ru/companies/{company}/articles/{id}/` | `https://habr.com/ru/companies/yandex/articles/948510/` |
| Legacy company format | `https://habr.com/ru/company/{company}/blog/{id}/` | `https://habr.com/ru/company/yandex/blog/948510/` |

#### Options and Flags
| Flag | Short | Type | Default | Description |
|------|-------|------|---------|-------------|
| --output-dir | -o | string | ./converted | Directory where converted articles will be saved |
| --format | -f | string | markdown | Output format (markdown, html, text) |
| --download-assets | -d | boolean | true | Download images and attachments |
| --preserve-structure | -p | boolean | true | Maintain original article structure |
| --clean-html | -c | boolean | true | Remove unnecessary HTML elements |
| --timeout | -t | integer | 30 | Request timeout in seconds |
| --user-agent | -u | string | default | Custom user agent string |
| --headers | -h | string | none | Custom HTTP headers (JSON format) |
| --verbose | -v | boolean | false | Enable verbose logging |

#### Example Usage
```
habr-converter convert https://habr.com/ru/articles/948510/ --output-dir ./articles --verbose
habr-converter convert https://habr.com/p/123456/ -o ./converted -v
habr-converter convert https://habr.com/ru/companies/yandex/articles/789012/ --clean-html
```

### Batch Command

#### Arguments
| Argument | Type | Required | Description |
|----------|------|----------|-------------|
| input-file | string | Yes | Path to file containing Habr URLs (one per line) |

#### Options and Flags
| Flag | Short | Type | Default | Description |
|------|-------|------|---------|-------------|
| --output-dir | -o | string | ./converted | Base directory for all converted articles |
| --parallel | -p | integer | 3 | Number of parallel conversions |
| --delay | -d | integer | 1 | Delay between requests in seconds |
| --resume | -r | boolean | false | Resume interrupted batch processing |
| --skip-existing | -s | boolean | true | Skip articles that already exist |

#### Input File Format
The input file should contain one Habr URL per line. Supported formats:
- `https://habr.com/ru/articles/{id}/`
- `https://habr.com/p/{id}/`
- `https://habr.com/ru/companies/{company}/articles/{id}/`
- `https://habr.com/ru/company/{company}/blog/{id}/`

### Validate Command

#### Arguments
| Argument | Type | Required | Description |
|----------|------|----------|-------------|
| article-directory | string | Yes | Path to converted article directory |

#### Options and Flags
| Flag | Short | Type | Default | Description |
|------|-------|------|---------|-------------|
| --check-links | -l | boolean | true | Verify all links are accessible |
| --check-assets | -a | boolean | true | Verify all assets exist |
| --report-format | -f | string | text | Report format (text, json, html) |

## Architecture

### Component Overview

```

```


```

```


```


```

```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```


```

```
graph TD