"""
Asset Downloader for Habr articles.

Downloads and manages images, videos, and other media assets from articles,
organizing them in a structured directory format with proper local references.
"""

import os
import re
import logging
import hashlib
from typing import List, Dict, Any, Optional, Set
from pathlib import Path
from urllib.parse import urlparse, urljoin
from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup, Tag


@dataclass
class AssetInfo:
    """Information about a downloaded asset."""
    
    original_url: str
    local_path: str
    filename: str
    file_size: int
    content_type: Optional[str]
    download_success: bool
    error_message: Optional[str] = None


class AssetDownloader:
    """Downloads and manages assets from Habr articles."""
    
    def __init__(self, timeout: int = 30, user_agent: Optional[str] = None,
                 max_file_size: int = 50 * 1024 * 1024) -> None:  # 50MB default
        """
        Initialize the asset downloader.
        
        Args:
            timeout: Request timeout in seconds
            user_agent: Custom user agent string
            max_file_size: Maximum file size to download in bytes
        """
        self.timeout = timeout
        self.max_file_size = max_file_size
        self.session = requests.Session()
        
        # Set up headers
        default_user_agent = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        )
        
        headers = {
            'User-Agent': user_agent or default_user_agent,
            'Accept': '*/*',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
        
        self.session.headers.update(headers)
        self.logger = logging.getLogger(__name__)
        
        # Supported file extensions
        self.supported_image_extensions = {
            '.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg', '.bmp', '.ico'
        }
        self.supported_video_extensions = {
            '.mp4', '.webm', '.ogg', '.avi', '.mov', '.wmv'
        }
        self.supported_audio_extensions = {
            '.mp3', '.wav', '.ogg', '.aac', '.flac'
        }
        
        # Downloaded assets tracking
        self.downloaded_assets: Dict[str, AssetInfo] = {}
    
    def download_assets(self, content_html: str, article_dir: Path) -> tuple[str, List[AssetInfo]]:
        """
        Download all assets from HTML content and update references.
        
        Args:
            content_html: HTML content containing asset references
            article_dir: Article directory (already contains article title)
            
        Returns:
            Tuple of (updated_html, list_of_asset_info)
        """
        # Create attachments directory within the article directory
        assets_dir = article_dir / "attachments"
        assets_dir.mkdir(parents=True, exist_ok=True)
        
        # Parse HTML
        soup = BeautifulSoup(content_html, 'html.parser')
        
        # Find all assets
        asset_urls = self._find_asset_urls(soup)
        
        # Download assets
        downloaded_assets = []
        url_mapping = {}
        
        for asset_url in asset_urls:
            try:
                asset_info = self._download_single_asset(
                    asset_url, assets_dir
                )
                downloaded_assets.append(asset_info)
                
                if asset_info.download_success:
                    # Create relative path from article directory
                    relative_path = f"attachments/{asset_info.filename}"
                    url_mapping[asset_url] = relative_path
                    
            except Exception as e:
                self.logger.error(f"Failed to download asset {asset_url}: {e}")
                downloaded_assets.append(AssetInfo(
                    original_url=asset_url,
                    local_path="",
                    filename="",
                    file_size=0,
                    content_type=None,
                    download_success=False,
                    error_message=str(e)
                ))
        
        # Update HTML with local references
        updated_html = self._update_asset_references(soup, url_mapping)
        
        return updated_html, downloaded_assets
    
    def _find_asset_urls(self, soup: BeautifulSoup) -> Set[str]:
        """Find all asset URLs in HTML content."""
        asset_urls = set()
        
        # Find images
        for img in soup.find_all('img', src=True):
            src = img['src'].strip()
            if self._is_downloadable_asset(src):
                asset_urls.add(src)
        
        # Find videos
        for video in soup.find_all('video', src=True):
            src = video['src'].strip()
            if self._is_downloadable_asset(src):
                asset_urls.add(src)
        
        # Find video sources
        for source in soup.find_all('source', src=True):
            src = source['src'].strip()
            if self._is_downloadable_asset(src):
                asset_urls.add(src)
        
        # Find audio
        for audio in soup.find_all('audio', src=True):
            src = audio['src'].strip()
            if self._is_downloadable_asset(src):
                asset_urls.add(src)
        
        # Find links to media files
        for link in soup.find_all('a', href=True):
            href = link['href'].strip()
            if self._is_downloadable_asset(href, check_extension=True):
                asset_urls.add(href)
        
        return asset_urls
    
    def _is_downloadable_asset(self, url: str, check_extension: bool = False) -> bool:
        """Check if URL points to a downloadable asset."""
        if not url or url.startswith('data:') or url.startswith('#'):
            return False
        
        # Parse URL
        try:
            parsed = urlparse(url)
        except Exception:
            return False
        
        # Check if it's a supported domain (allow all for now)
        if not parsed.netloc and not url.startswith('/'):
            return False
        
        # Check file extension if requested
        if check_extension:
            path = parsed.path.lower()
            all_extensions = (
                self.supported_image_extensions | 
                self.supported_video_extensions | 
                self.supported_audio_extensions
            )
            return any(path.endswith(ext) for ext in all_extensions)
        
        return True
    
    def _download_single_asset(self, url: str, assets_dir: Path) -> AssetInfo:
        """Download a single asset."""
        # Check if already downloaded
        if url in self.downloaded_assets:
            return self.downloaded_assets[url]
        
        try:
            # Make HEAD request first to check size and type
            head_response = self.session.head(url, timeout=self.timeout, allow_redirects=True)
            
            content_length = head_response.headers.get('content-length')
            if content_length and int(content_length) > self.max_file_size:
                raise ValueError(f"File too large: {content_length} bytes")
            
            content_type = head_response.headers.get('content-type', '').split(';')[0]
            
            # Generate filename
            filename = self._generate_filename(url, content_type)
            local_path = assets_dir / filename
            
            # Download file
            response = self.session.get(url, timeout=self.timeout, stream=True)
            response.raise_for_status()
            
            downloaded_size = 0
            with open(local_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        downloaded_size += len(chunk)
                        if downloaded_size > self.max_file_size:
                            f.close()
                            local_path.unlink()  # Delete partial file
                            raise ValueError(f"File too large during download: {downloaded_size} bytes")
                        f.write(chunk)
            
            asset_info = AssetInfo(
                original_url=url,
                local_path=str(local_path),
                filename=filename,
                file_size=downloaded_size,
                content_type=content_type,
                download_success=True
            )
            
            self.downloaded_assets[url] = asset_info
            self.logger.info(f"Downloaded asset: {filename} ({downloaded_size} bytes)")
            
            return asset_info
            
        except Exception as e:
            self.logger.error(f"Failed to download {url}: {e}")
            return AssetInfo(
                original_url=url,
                local_path="",
                filename="",
                file_size=0,
                content_type=None,
                download_success=False,
                error_message=str(e)
            )
    
    def _generate_filename(self, url: str, content_type: Optional[str]) -> str:
        """Generate a safe filename for the asset."""
        # Parse URL
        parsed = urlparse(url)
        original_filename = os.path.basename(parsed.path)
        
        # Clean filename
        if original_filename:
            # Remove query parameters and fragments
            original_filename = original_filename.split('?')[0].split('#')[0]
            # Replace unsafe characters
            safe_filename = re.sub(r'[^\w\-_.]', '_', original_filename)
        else:
            safe_filename = "asset"
        
        # Ensure extension
        if not any(safe_filename.lower().endswith(ext) for ext in 
                  self.supported_image_extensions | 
                  self.supported_video_extensions | 
                  self.supported_audio_extensions):
            
            # Try to determine extension from content type
            extension = self._get_extension_from_content_type(content_type)
            if extension:
                safe_filename += extension
            else:
                safe_filename += ".unknown"
        
        # Add hash to prevent conflicts
        url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
        name_parts = safe_filename.rsplit('.', 1)
        if len(name_parts) == 2:
            safe_filename = f"{name_parts[0]}_{url_hash}.{name_parts[1]}"
        else:
            safe_filename = f"{safe_filename}_{url_hash}"
        
        return safe_filename
    
    def _get_extension_from_content_type(self, content_type: Optional[str]) -> Optional[str]:
        """Get file extension from content type."""
        if not content_type:
            return None
        
        content_type_map = {
            'image/jpeg': '.jpg',
            'image/jpg': '.jpg',
            'image/png': '.png',
            'image/gif': '.gif',
            'image/webp': '.webp',
            'image/svg+xml': '.svg',
            'image/bmp': '.bmp',
            'image/x-icon': '.ico',
            'video/mp4': '.mp4',
            'video/webm': '.webm',
            'video/ogg': '.ogg',
            'audio/mpeg': '.mp3',
            'audio/wav': '.wav',
            'audio/ogg': '.ogg',
            'audio/aac': '.aac',
        }
        
        return content_type_map.get(content_type.lower())
    
    def _update_asset_references(self, soup: BeautifulSoup, 
                                url_mapping: Dict[str, str]) -> str:
        """Update asset references in HTML to point to local files."""
        # Update image sources
        for img in soup.find_all('img', src=True):
            original_src = img['src'].strip()
            if original_src in url_mapping:
                img['src'] = url_mapping[original_src]
        
        # Update video sources
        for video in soup.find_all('video', src=True):
            original_src = video['src'].strip()
            if original_src in url_mapping:
                video['src'] = url_mapping[original_src]
        
        # Update source elements
        for source in soup.find_all('source', src=True):
            original_src = source['src'].strip()
            if original_src in url_mapping:
                source['src'] = url_mapping[original_src]
        
        # Update audio sources
        for audio in soup.find_all('audio', src=True):
            original_src = audio['src'].strip()
            if original_src in url_mapping:
                audio['src'] = url_mapping[original_src]
        
        # Update links to media files
        for link in soup.find_all('a', href=True):
            original_href = link['href'].strip()
            if original_href in url_mapping:
                link['href'] = url_mapping[original_href]
        
        return str(soup)
    
    def get_download_summary(self) -> Dict[str, Any]:
        """Get summary of download operations."""
        total_assets = len(self.downloaded_assets)
        successful_downloads = sum(1 for asset in self.downloaded_assets.values() 
                                 if asset.download_success)
        failed_downloads = total_assets - successful_downloads
        total_size = sum(asset.file_size for asset in self.downloaded_assets.values() 
                        if asset.download_success)
        
        return {
            'total_assets': total_assets,
            'successful_downloads': successful_downloads,
            'failed_downloads': failed_downloads,
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2)
        }