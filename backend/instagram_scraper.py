import aiohttp
import re
import json
from typing import Dict, List, Optional
from urllib.parse import urlparse, parse_qs, quote
import logging

logger = logging.getLogger(__name__)


class InstagramScraper:
    """In-house Instagram scraper using oEmbed API and fallback scraping"""
    
    def __init__(self):
        self.oembed_url = "https://graph.facebook.com/v21.0/instagram_oembed"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive',
        }
    
    def clean_url(self, url: str) -> str:
        """Clean Instagram URL by removing tracking parameters"""
        # Remove tracking parameters like igsh, igshid, utm_*, etc.
        parsed = urlparse(url)
        
        # Extract the clean path
        path = parsed.path
        
        # Remove common tracking parameters
        # Reconstruct clean URL
        clean_url = f"https://www.instagram.com{path}"
        
        # Remove trailing slashes and add back one
        clean_url = clean_url.rstrip('/') + '/'
        
        logger.info(f"Cleaned URL: {url} -> {clean_url}")
        return clean_url
    
    def extract_shortcode(self, url: str) -> Optional[str]:
        """Extract Instagram shortcode from URL"""
        # Patterns: /p/SHORTCODE/, /reel/SHORTCODE/, /reels/SHORTCODE/
        patterns = [
            r'/p/([A-Za-z0-9_-]+)',
            r'/reel/([A-Za-z0-9_-]+)',
            r'/reels/([A-Za-z0-9_-]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None
    
    async def fetch_via_oembed(self, url: str) -> Optional[Dict]:
        """Try to fetch post data via Instagram's oEmbed API"""
        try:
            params = {
                'url': url,
                'access_token': 'test',  # oEmbed might work without token
                'fields': 'thumbnail_url,author_name,provider_url'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(self.oembed_url, params=params, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info("Successfully fetched via oEmbed")
                        return data
        except Exception as e:
            logger.warning(f"oEmbed fetch failed: {e}")
        
        return None
    
    async def fetch_via_embed_page(self, url: str) -> Optional[Dict]:
        """Fetch data via Instagram's embed page"""
        try:
            # Instagram's embed endpoint
            embed_url = f"{url.rstrip('/')}embed/"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(embed_url, headers=self.headers, timeout=15) as response:
                    if response.status == 200:
                        html = await response.text()
                        
                        # Look for JSON data in script tags
                        json_pattern = r'window\.__additionalDataLoaded\([^,]+,({.*?})\);'
                        matches = re.findall(json_pattern, html, re.DOTALL)
                        
                        if matches:
                            try:
                                data = json.loads(matches[0])
                                logger.info("Successfully extracted from embed page")
                                return data
                            except json.JSONDecodeError:
                                pass
                        
                        # Alternative: look for data-media-id or other attributes
                        media_id_match = re.search(r'data-media-id="(\d+)"', html)
                        if media_id_match:
                            return {'media_id': media_id_match.group(1)}
                            
        except Exception as e:
            logger.warning(f"Embed page fetch failed: {e}")
        
        return None
    
    
    async def fetch_post_data(self, url: str) -> Dict:
        """Fetch Instagram post data from URL"""
        clean_url = self.clean_url(url)
        shortcode = self.extract_shortcode(clean_url)
        
        if not shortcode:
            raise ValueError("Invalid Instagram URL. Could not extract shortcode.")
        
        logger.info(f"Fetching data for shortcode: {shortcode}")
        
        # Try oEmbed first (fastest, most reliable for public posts)
        oembed_data = await self.fetch_via_oembed(clean_url)
        if oembed_data:
            # oEmbed gives us limited data, so we construct a basic response
            return {
                'type': 'unknown',  # Can't determine from oEmbed alone
                'media': [],  # oEmbed doesn't provide media URLs directly
                'thumbnail': oembed_data.get('thumbnail_url', ''),
                'caption': '',
                'author': oembed_data.get('author_name', ''),
                'oembed_only': True,  # Flag to indicate limited data
                'shortcode': shortcode
            }
        
        # Try embed page
        embed_data = await self.fetch_via_embed_page(clean_url)
        if embed_data:
            return self._parse_embed_data(embed_data, shortcode)
        
        # If all methods fail, return error
        raise Exception("Unable to extract Instagram data. Instagram may be blocking requests or the post is private.")
                    if response.status != 200:
                        raise Exception(f"Failed to fetch Instagram page. Status: {response.status}")
                    
                    html = await response.text()
                    
                    # Method 1: Try to extract from window._sharedData
                    shared_data = self._extract_shared_data(html)
                    if shared_data:
                        return self._parse_shared_data(shared_data, shortcode)
                    
                    # Method 2: Try to extract from script tags with type="application/ld+json"
                    json_ld_data = self._extract_json_ld(html)
                    if json_ld_data:
                        return self._parse_json_ld(json_ld_data)
                    
                    # Method 3: Try to extract from additional_data or other script tags
                    additional_data = self._extract_additional_data(html)
                    if additional_data:
                        return self._parse_additional_data(additional_data, shortcode)
                    
                    raise Exception("Could not extract post data from Instagram page. Page structure may have changed.")
                    
            except aiohttp.ClientError as e:
                logger.error(f"Network error fetching Instagram data: {e}")
                raise Exception(f"Network error: {str(e)}")
            except Exception as e:
                logger.error(f"Error fetching Instagram data: {e}")
                raise
    
    def _extract_shared_data(self, html: str) -> Optional[Dict]:
        """Extract data from window._sharedData"""
        pattern = r'window\._sharedData\s*=\s*({.+?});</script>'
        match = re.search(pattern, html)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                logger.warning("Failed to parse _sharedData JSON")
        return None
    
    def _extract_json_ld(self, html: str) -> Optional[Dict]:
        """Extract data from JSON-LD script tag"""
        pattern = r'<script type="application/ld\+json">(.+?)</script>'
        match = re.search(pattern, html, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                logger.warning("Failed to parse JSON-LD")
        return None
    
    def _extract_additional_data(self, html: str) -> Optional[Dict]:
        """Extract data from other script tags containing post data"""
        # Look for script tags that might contain media data
        patterns = [
            r'window\.__additionalDataLoaded\([^,]+,({.+?})\);',
            r'{"require":\[\["PolarisPostActionLoadPostQueryResponse"[^\]]+\]\]}',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, html)
            if match:
                try:
                    json_str = match.group(1) if match.groups() else match.group(0)
                    return json.loads(json_str)
                except (json.JSONDecodeError, IndexError):
                    continue
        
        return None
    
    def _parse_shared_data(self, data: Dict, shortcode: str) -> Dict:
        """Parse media information from _sharedData"""
        try:
            # Navigate through the nested structure
            entry_data = data.get('entry_data', {})
            post_page = entry_data.get('PostPage', [{}])[0]
            media = post_page.get('graphql', {}).get('shortcode_media', {})
            
            if not media:
                raise Exception("Could not find media data in response")
            
            return self._extract_media_info(media)
            
        except Exception as e:
            logger.error(f"Error parsing shared data: {e}")
            raise Exception("Failed to parse Instagram data")
    
    def _parse_json_ld(self, data: Dict) -> Dict:
        """Parse media information from JSON-LD"""
        try:
            media_type = data.get('@type', '')
            
            result = {
                'type': 'image' if 'ImageObject' in media_type else 'video',
                'media': [],
                'thumbnail': data.get('thumbnailUrl', ''),
                'caption': data.get('description', ''),
                'author': data.get('author', {}).get('name', ''),
            }
            
            # Extract media URLs
            if 'video' in result['type']:
                video_url = data.get('contentUrl', '')
                if video_url:
                    result['media'].append({
                        'type': 'video',
                        'url': video_url,
                        'thumbnail': data.get('thumbnailUrl', '')
                    })
            else:
                image_url = data.get('contentUrl', '')
                if image_url:
                    result['media'].append({
                        'type': 'image',
                        'url': image_url,
                        'thumbnail': image_url
                    })
            
            return result
            
        except Exception as e:
            logger.error(f"Error parsing JSON-LD: {e}")
            raise Exception("Failed to parse Instagram data")
    
    def _parse_additional_data(self, data: Dict, shortcode: str) -> Dict:
        """Parse media information from additional data structures"""
        # This is a fallback parser for other data structures
        # Implementation depends on Instagram's current structure
        raise Exception("Additional data parsing not yet implemented")
    
    def _extract_media_info(self, media: Dict) -> Dict:
        """Extract media information from Instagram media object"""
        result = {
            'type': 'unknown',
            'media': [],
            'thumbnail': '',
            'caption': '',
            'author': '',
        }
        
        try:
            # Check if it's a video
            is_video = media.get('is_video', False)
            
            # Get caption
            edge_caption = media.get('edge_media_to_caption', {}).get('edges', [])
            if edge_caption:
                result['caption'] = edge_caption[0].get('node', {}).get('text', '')
            
            # Get author
            owner = media.get('owner', {})
            result['author'] = owner.get('username', '')
            
            # Check if it's a carousel (multiple media items)
            edge_sidecar = media.get('edge_sidecar_to_children', {})
            if edge_sidecar:
                result['type'] = 'carousel'
                edges = edge_sidecar.get('edges', [])
                
                for edge in edges:
                    node = edge.get('node', {})
                    if node.get('is_video'):
                        result['media'].append({
                            'type': 'video',
                            'url': node.get('video_url', ''),
                            'thumbnail': node.get('display_url', '')
                        })
                    else:
                        result['media'].append({
                            'type': 'image',
                            'url': node.get('display_url', ''),
                            'thumbnail': node.get('display_url', '')
                        })
            
            # Single video
            elif is_video:
                result['type'] = 'video'
                result['media'].append({
                    'type': 'video',
                    'url': media.get('video_url', ''),
                    'thumbnail': media.get('display_url', '')
                })
                result['thumbnail'] = media.get('display_url', '')
            
            # Single image
            else:
                result['type'] = 'image'
                result['media'].append({
                    'type': 'image',
                    'url': media.get('display_url', ''),
                    'thumbnail': media.get('display_url', '')
                })
                result['thumbnail'] = media.get('display_url', '')
            
            return result
            
        except Exception as e:
            logger.error(f"Error extracting media info: {e}")
            raise Exception("Failed to extract media information")
