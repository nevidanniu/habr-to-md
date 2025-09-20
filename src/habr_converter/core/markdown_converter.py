"""
Markdown Converter for Habr articles.

Converts HTML content to well-formatted Markdown with proper formatting
and asset references, preserving the original article structure.
"""

import re
import html
import logging
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass

import html2text
from bs4 import BeautifulSoup
from markdownify import markdownify

from .content_extractor import ArticleContent
from .asset_downloader import AssetInfo


@dataclass
class ConversionResult:
    """Result of HTML to Markdown conversion."""
    
    markdown_content: str
    metadata: Dict[str, Any]
    assets_summary: Dict[str, Any]
    word_count: int
    estimated_reading_time: int


class MarkdownConverter:
    """Converts HTML content to Markdown format."""
    
    def __init__(self, preserve_structure: bool = True, 
                 include_metadata: bool = True) -> None:
        """
        Initialize the Markdown converter.
        
        Args:
            preserve_structure: Whether to maintain original article structure
            include_metadata: Whether to include article metadata in output
        """
        self.preserve_structure = preserve_structure
        self.include_metadata = include_metadata
        self.logger = logging.getLogger(__name__)
        
        # Configure html2text converter
        self.h2t = html2text.HTML2Text()
        self.h2t.ignore_links = False
        self.h2t.ignore_images = False
        self.h2t.ignore_emphasis = False
        self.h2t.body_width = 0  # Don't wrap lines
        self.h2t.unicode_snob = True
        self.h2t.escape_snob = True
        self.h2t.bypass_tables = False
        self.h2t.single_line_break = False
    
    def convert(self, article_content: ArticleContent, 
                downloaded_assets: List[AssetInfo]) -> ConversionResult:
        """
        Convert article content to Markdown.
        
        Args:
            article_content: Extracted article content
            downloaded_assets: List of downloaded assets
            
        Returns:
            ConversionResult with converted content and metadata
        """
        try:
            # Prepare HTML content
            cleaned_html, code_blocks = self._prepare_html_for_conversion(article_content.content_html)
            
            # Convert to Markdown
            markdown_content = self._convert_html_to_markdown(cleaned_html)
            
            # Restore code blocks
            markdown_content = self._restore_code_blocks(markdown_content, code_blocks)
            
            # Post-process Markdown
            markdown_content = self._post_process_markdown(markdown_content)
            
            # Add metadata header if requested
            if self.include_metadata:
                metadata_header = self._generate_metadata_header(article_content)
                markdown_content = metadata_header + "\n\n" + markdown_content
            
            # Calculate word count and reading time
            word_count = self._count_words(markdown_content)
            reading_time = self._estimate_reading_time(word_count)
            
            # Prepare assets summary
            assets_summary = self._generate_assets_summary(downloaded_assets)
            
            # Prepare metadata
            metadata = {
                'title': article_content.title,
                'author': article_content.author,
                'published_date': article_content.published_date,
                'article_url': article_content.article_url,
                'article_id': article_content.article_id,
                'company_name': article_content.company_name,
                'tags': article_content.tags,
                'views': article_content.views,
                'likes': article_content.likes,
                'bookmarks': article_content.bookmarks,
                'comments_count': article_content.comments_count,
                'reading_time_original': article_content.reading_time,
            }
            
            return ConversionResult(
                markdown_content=markdown_content,
                metadata=metadata,
                assets_summary=assets_summary,
                word_count=word_count,
                estimated_reading_time=reading_time
            )
            
        except Exception as e:
            self.logger.error(f"Failed to convert content to Markdown: {e}")
            raise ValueError(f"Markdown conversion failed: {e}")
    
    def _prepare_html_for_conversion(self, html_content: str):
        """Prepare HTML content for Markdown conversion."""
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Handle code blocks specially and extract them
        code_blocks = self._prepare_code_blocks(soup)
        
        # Handle tables
        self._prepare_tables(soup)
        
        # Handle spoilers/details
        self._prepare_spoilers(soup)
        
        # Handle blockquotes
        self._prepare_blockquotes(soup)
        
        # Clean up whitespace
        return str(soup), code_blocks
    
    def _prepare_code_blocks(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """Prepare code blocks for better Markdown conversion."""
        # Handle pre/code blocks by replacing them with special placeholders
        # that won't be mangled by html2text
        code_blocks = []
        
        for i, pre in enumerate(soup.find_all('pre')):
            code = pre.find('code')
            if code:
                # Try to detect language from class
                language = ""
                if code.has_attr('class'):
                    for cls in code['class']:
                        if cls.startswith('language-'):
                            language = cls[9:]
                            break
                        elif cls.startswith('hljs-'):
                            continue
                        else:
                            language = cls
                            break
                
                # Get the raw text content while preserving line breaks
                code_text = code.get_text(separator='\n', strip=False)
                
                # Clean up extra newlines but preserve the structure
                lines = code_text.split('\n')
                # Remove empty lines at start and end, but preserve internal structure
                while lines and not lines[0].strip():
                    lines.pop(0)
                while lines and not lines[-1].strip():
                    lines.pop()
                
                code_text = '\n'.join(lines)
                
                # Store the code block for later insertion
                code_blocks.append({
                    'language': language,
                    'content': code_text
                })
                
                # Replace with a placeholder that html2text won't mangle
                placeholder = "{{CODE_BLOCK_PLACEHOLDER_" + str(i) + "}}"
                pre.replace_with(BeautifulSoup(f"<div>{placeholder}</div>", 'html.parser'))
        
        # Handle inline code
        for code in soup.find_all('code'):
            if not code.find_parent('pre'):
                code_text = code.get_text()
                code.replace_with(f"`{code_text}`")
        
        return code_blocks
    
    def _prepare_tables(self, soup: BeautifulSoup) -> None:
        """Prepare tables for Markdown conversion."""
        for table in soup.find_all('table'):
            # Add class to preserve table formatting
            if not table.has_attr('class'):
                table['class'] = []
            if isinstance(table['class'], list):
                table['class'].append('markdown-table')
            else:
                table['class'] = [table['class'], 'markdown-table']
    
    def _prepare_spoilers(self, soup: BeautifulSoup) -> None:
        """Handle Habr spoilers/cut elements."""
        # Handle <cut> tags (Habr-specific)
        for cut in soup.find_all('cut'):
            cut_text = cut.get('title', 'Spoiler')
            content = cut.get_text()
            spoiler_html = f"""
            <details>
                <summary>{cut_text}</summary>
                {content}
            </details>
            """
            cut.replace_with(BeautifulSoup(spoiler_html, 'html.parser'))
        
        # Handle existing details/summary
        for details in soup.find_all('details'):
            if not details.find('summary'):
                summary = soup.new_tag('summary')
                summary.string = 'Details'
                details.insert(0, summary)
    
    def _prepare_blockquotes(self, soup: BeautifulSoup) -> None:
        """Prepare blockquotes for better formatting."""
        for blockquote in soup.find_all('blockquote'):
            # Ensure proper paragraph structure
            if not blockquote.find(['p', 'div']):
                text = blockquote.get_text(strip=True)
                if text:
                    blockquote.clear()
                    p = soup.new_tag('p')
                    p.string = text
                    blockquote.append(p)
    
    def _convert_html_to_markdown(self, html_content: str) -> str:
        """Convert HTML to Markdown using html2text."""
        try:
            markdown = self.h2t.handle(html_content)
            return markdown
        except Exception as e:
            self.logger.warning(f"html2text conversion failed, trying markdownify: {e}")
            # Fallback to markdownify
            try:
                markdown = markdownify(
                    html_content,
                    heading_style="ATX",
                    bullets="-",
                    strong_mark="**",
                    em_mark="_"
                )
                return markdown
            except Exception as e2:
                self.logger.error(f"All Markdown conversion methods failed: {e2}")
                # Last resort: clean HTML tags
                soup = BeautifulSoup(html_content, 'html.parser')
                return soup.get_text()
    
    def _restore_code_blocks(self, markdown_content: str, code_blocks: List[Dict[str, str]]) -> str:
        """Restore code blocks from placeholders."""
        # Debug: print how many code blocks we have
        self.logger.debug(f"Restoring {len(code_blocks)} code blocks")
        
        for i, block in enumerate(code_blocks):
            # Handle the escaped pattern that html2text creates
            escaped_placeholder = "\\{\\{CODE\\_BLOCK\\_PLACEHOLDER\\_" + str(i) + "\\}\\}"
            language = block['language']
            content = block['content']
            
            # Debug: check if placeholder exists
            if escaped_placeholder in markdown_content:
                self.logger.debug(f"Found escaped placeholder {i} for language {language}")
            else:
                self.logger.debug(f"Missing placeholder {i} in content")
            
            # Create the markdown code block
            markdown_block = f"```{language}\n{content}\n```"
            
            # Replace the escaped placeholder
            markdown_content = markdown_content.replace(escaped_placeholder, markdown_block)
        
        return markdown_content
    
    def _post_process_markdown(self, markdown: str) -> str:
        """Post-process Markdown content for better formatting."""
        # Remove author information that appears before article title
        markdown = self._remove_author_info_before_title(markdown)
        
        # Fix multiple consecutive newlines
        markdown = re.sub(r'\n{3,}', '\n\n', markdown)
        
        # Fix code blocks that might be broken
        markdown = self._fix_code_blocks(markdown)
        
        # Fix list formatting
        markdown = self._fix_lists(markdown)
        
        # Fix table formatting
        markdown = self._fix_tables(markdown)
        
        # Fix image references
        markdown = self._fix_image_references(markdown)
        
        # Fix link formatting
        markdown = self._fix_links(markdown)
        
        # Remove trailing whitespace from lines
        lines = markdown.split('\n')
        lines = [line.rstrip() for line in lines]
        markdown = '\n'.join(lines)
        
        # Ensure single trailing newline
        markdown = markdown.rstrip() + '\n'
        
        return markdown
    
    def _remove_author_info_before_title(self, markdown: str) -> str:
        """Remove author information that appears before the main article title."""
        lines = markdown.split('\n')
        processed_lines = []
        
        i = 0
        while i < len(lines):
            line = lines[i]
            
            # Check for the start of author info block: line with just "["
            if (line.strip() == '[' and 
                i + 3 < len(lines) and
                lines[i + 1].strip() == '' and
                lines[i + 2].strip().startswith('![') and
                i + 4 < len(lines) and
                lines[i + 3].strip().startswith('](') and
                ('час' in lines[i + 3] or 'мин' in lines[i + 3] or 'дн' in lines[i + 3])):
                
                # Skip the entire author info block
                # This includes: "[", empty line, image line, author link line
                i += 4
                
                # Also skip any following empty lines
                while i < len(lines) and not lines[i].strip():
                    i += 1
                
                continue
            
            # Keep the line
            processed_lines.append(line)
            i += 1
        
        return '\n'.join(processed_lines)
    
    def _fix_code_blocks(self, markdown: str) -> str:
        """Fix code block formatting issues."""
        # Fix escaped backticks - this is the main issue
        markdown = re.sub(r'\\`', '`', markdown)
        
        # Fix code blocks that have been incorrectly condensed to single lines
        def fix_multiline_code(match):
            language = match.group(1) or ''
            content = match.group(2)
            
            # For Swift code blocks specifically, preserve multiline structure
            if language.lower() == 'swift':
                # Split content into lines for processing
                lines = content.split('\n')
                fixed_lines = []
                
                i = 0
                while i < len(lines):
                    line = lines[i].rstrip()
                    
                    # Check for pattern: "//" followed by comment content (standalone comment block)
                    if (line.strip() == '//' and 
                          i + 1 < len(lines) and 
                          lines[i + 1].strip() and 
                          not lines[i + 1].strip().startswith('//')):  # Next line is comment content
                        
                        comment_content = lines[i + 1].strip()
                        # Keep standalone comments on separate lines for Swift
                        fixed_lines.append(f"// {comment_content}")
                        i += 2  # Skip the comment content line
                        continue
                    
                    # Check for pattern: code line followed by "//" and then comment content
                    elif (i + 2 < len(lines) and 
                        line.strip() and not line.strip().startswith('//') and  # Current line is code
                        lines[i + 1].strip() == '//' and  # Next line is just "//"
                        lines[i + 2].strip() and not lines[i + 2].strip().startswith('//')):  # Line after that is comment content
                        
                        comment_content = lines[i + 2].strip()
                        # For Swift, keep comments on separate lines unless they are very short outputs
                        if len(comment_content) <= 5 and (comment_content.isalnum() or comment_content in ['H', 'e', 'l', 'o', '!']):
                            # Very short output comments can be inline
                            fixed_lines.append(f"{line}  // {comment_content}")
                        else:
                            # Keep longer comments on separate lines
                            fixed_lines.append(line)
                            fixed_lines.append(f"// {comment_content}")
                        i += 3  # Skip the "//" line and comment content line
                        continue
                    
                    fixed_lines.append(line)
                    i += 1
                
                return f'```{language}\n' + '\n'.join(fixed_lines) + '\n```'
            else:
                # For non-Swift code blocks, use simpler logic
                lines = content.split('\n')
                fixed_lines = []
                
                i = 0
                while i < len(lines):
                    line = lines[i].rstrip()
                    
                    # Check for pattern: "//" followed by comment content (standalone comment block)
                    if (line.strip() == '//' and 
                          i + 1 < len(lines) and 
                          lines[i + 1].strip() and 
                          not lines[i + 1].strip().startswith('//')):  # Next line is comment content
                        
                        comment_content = lines[i + 1].strip()
                        fixed_lines.append(f"// {comment_content}")
                        i += 2  # Skip the comment content line
                        continue
                    
                    # Check for pattern: code line followed by "//" and then comment content
                    elif (i + 2 < len(lines) and 
                        line.strip() and not line.strip().startswith('//') and  # Current line is code
                        lines[i + 1].strip() == '//' and  # Next line is just "//"
                        lines[i + 2].strip() and not lines[i + 2].strip().startswith('//')):  # Line after that is comment content
                        
                        comment_content = lines[i + 2].strip()
                        # If the comment content is short (likely output), make it inline
                        if len(comment_content) <= 30:
                            fixed_lines.append(f"{line}  // {comment_content}")
                        else:
                            fixed_lines.append(line)
                            fixed_lines.append(f"// {comment_content}")
                        i += 3  # Skip the "//" line and comment content line
                        continue
                    
                    fixed_lines.append(line)
                    i += 1
                
                return f'```{language}\n' + '\n'.join(fixed_lines) + '\n```'
        
        # Apply fix to code blocks
        markdown = re.sub(r'```(\w*)\n(.*?)\n```', fix_multiline_code, markdown, flags=re.DOTALL)
        
        # Ensure code blocks have proper spacing
        markdown = re.sub(r'([^\n])\n```', r'\1\n\n```', markdown)
        markdown = re.sub(r'```\n([^\n])', r'```\n\n\1', markdown)
        
        return markdown
    
    def _fix_lists(self, markdown: str) -> str:
        """Fix list formatting issues."""
        lines = markdown.split('\n')
        fixed_lines = []
        
        for i, line in enumerate(lines):
            # Add blank line before lists
            if (line.strip().startswith(('-', '*', '+')) or 
                re.match(r'^\s*\d+\.', line.strip())):
                if (i > 0 and fixed_lines and 
                    not fixed_lines[-1].strip() == '' and
                    not fixed_lines[-1].strip().startswith(('-', '*', '+')) and
                    not re.match(r'^\s*\d+\.', fixed_lines[-1].strip())):
                    fixed_lines.append('')
            
            fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)
    
    def _fix_tables(self, markdown: str) -> str:
        """Fix table formatting issues."""
        # Ensure tables have proper spacing
        lines = markdown.split('\n')
        fixed_lines = []
        
        in_table = False
        for i, line in enumerate(lines):
            is_table_line = '|' in line and line.strip().startswith('|') and line.strip().endswith('|')
            
            if is_table_line and not in_table:
                # Starting a table, add blank line before
                if i > 0 and fixed_lines and fixed_lines[-1].strip():
                    fixed_lines.append('')
                in_table = True
            elif not is_table_line and in_table:
                # Ending a table, add blank line after
                in_table = False
                fixed_lines.append(line)
                if line.strip():
                    fixed_lines.append('')
                continue
            
            fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)
    
    def _fix_image_references(self, markdown: str) -> str:
        """Fix image reference formatting."""
        # Ensure images are on their own lines
        markdown = re.sub(r'([^\n])(\!\[.*?\]\(.*?\))', r'\1\n\n\2\n', markdown)
        markdown = re.sub(r'(\!\[.*?\]\(.*?\))([^\n])', r'\1\n\n\2', markdown)
        
        return markdown
    
    def _fix_links(self, markdown: str) -> str:
        """Fix link formatting issues."""
        # Fix malformed links
        markdown = re.sub(r'\[(.*?)\]\s*\(\s*(.*?)\s*\)', r'[\1](\2)', markdown)
        
        return markdown
    
    def _generate_metadata_header(self, article_content: ArticleContent) -> str:
        """Generate YAML frontmatter metadata header."""
        metadata_lines = [
            "---",
            f"title: \"{self._escape_yaml_string(article_content.title)}\"",
            f"author: \"{self._escape_yaml_string(article_content.author)}\"",
        ]
        
        if article_content.published_date:
            metadata_lines.append(f"published_date: \"{article_content.published_date}\"")
        
        if article_content.company_name:
            metadata_lines.append(f"company: \"{self._escape_yaml_string(article_content.company_name)}\"")
        
        metadata_lines.extend([
            f"original_url: \"{article_content.article_url}\"",
            f"article_id: \"{article_content.article_id}\"",
        ])
        
        if article_content.tags:
            tags_str = ", ".join(f'"{self._escape_yaml_string(tag)}"' for tag in article_content.tags)
            metadata_lines.append(f"tags: [{tags_str}]")
        
        if article_content.reading_time:
            metadata_lines.append(f"estimated_reading_time: \"{article_content.reading_time}\"")
        
        if article_content.views:
            metadata_lines.append(f"views: \"{article_content.views}\"")
        
        if article_content.likes:
            metadata_lines.append(f"likes: \"{article_content.likes}\"")
        
        if article_content.bookmarks:
            metadata_lines.append(f"bookmarks: \"{article_content.bookmarks}\"")
        
        if article_content.comments_count:
            metadata_lines.append(f"comments: \"{article_content.comments_count}\"")
        
        metadata_lines.append("---")
        
        return "\n".join(metadata_lines)
    
    def _escape_yaml_string(self, text: str) -> str:
        """Escape string for YAML format."""
        if not text:
            return ""
        
        # Escape quotes
        text = text.replace('"', '\\"')
        
        return text
    
    def _count_words(self, text: str) -> int:
        """Count words in text."""
        # Remove markdown formatting
        text = re.sub(r'[#*_`\[\]()]+', '', text)
        # Split on whitespace and count
        words = text.split()
        return len([word for word in words if word.strip()])
    
    def _estimate_reading_time(self, word_count: int) -> int:
        """Estimate reading time in minutes (assuming 200 words per minute)."""
        return max(1, round(word_count / 200))
    
    def _generate_assets_summary(self, downloaded_assets: List[AssetInfo]) -> Dict[str, Any]:
        """Generate summary of downloaded assets."""
        total_assets = len(downloaded_assets)
        successful_downloads = sum(1 for asset in downloaded_assets if asset.download_success)
        failed_downloads = total_assets - successful_downloads
        total_size = sum(asset.file_size for asset in downloaded_assets if asset.download_success)
        
        return {
            'total_assets': total_assets,
            'successful_downloads': successful_downloads,
            'failed_downloads': failed_downloads,
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2) if total_size > 0 else 0,
            'assets': [
                {
                    'filename': asset.filename,
                    'original_url': asset.original_url,
                    'size_bytes': asset.file_size,
                    'success': asset.download_success,
                    'error': asset.error_message
                }
                for asset in downloaded_assets
            ]
        }