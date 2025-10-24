import aiohttp
import re
import logging
import os
from typing import Dict, Optional, List
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class InstagramScraperRapidAPI:
    """Instagram scraper using RapidAPI"""
    
    def __init__(self):
        self.api_key = os.environ.get('RAPIDAPI_KEY', '')
        self.api_host = os.environ.get('RAPIDAPI_HOST', 'instagram-scraper-api2.p.rapidapi.com')
        
        if not self.api_key:
            logger.warning("RAPIDAPI_KEY not found in environment variables")
        
        self.headers = {
            'X-RapidAPI-Key': self.api_key,
            'X-RapidAPI-Host': self.api_host,
        }
    
    def clean_url(self, url: str) -> str:
        """Clean Instagram URL by removing tracking parameters"""
        parsed = urlparse(url)
        path = parsed.path.rstrip('/') + '/'
        clean_url = f"https://www.instagram.com{path}"
        logger.info(f"Cleaned URL: {url} -> {clean_url}")
        return clean_url
    
    def extract_shortcode(self, url: str) -> Optional[str]:
        """Extract Instagram shortcode from URL"""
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
    
    async def fetch_post_data(self, url: str) -> Dict:
        """Fetch Instagram post data using RapidAPI"""
        
        if not self.api_key:
            raise Exception("RapidAPI key not configured. Please add RAPIDAPI_KEY to .env file")
        
        clean_url = self.clean_url(url)
        shortcode = self.extract_shortcode(clean_url)
        
        if not shortcode:
            raise ValueError("Invalid Instagram URL. Could not extract shortcode.")
        
        logger.info(f"Fetching data for shortcode: {shortcode} via RapidAPI")
        
        # RapidAPI endpoint - adjust based on your subscribed API
        api_url = f"https://{self.api_host}/v1/post_info"
        
        params = {
            'code_or_id_or_url': shortcode
        }
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(api_url, headers=self.headers, params=params, timeout=30) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_rapidapi_response(data, clean_url)
                    elif response.status == 401:
                        raise Exception("RapidAPI authentication failed. Please check your API key.")
                    elif response.status == 403:
                        raise Exception("RapidAPI access forbidden. Please check your subscription.")
                    elif response.status == 429:
                        raise Exception("RapidAPI rate limit exceeded. Please wait or upgrade your plan.")
                    else:
                        error_text = await response.text()
                        logger.error(f"RapidAPI error {response.status}: {error_text}")
                        raise Exception(f"RapidAPI request failed with status {response.status}")
                        
            except aiohttp.ClientError as e:
                logger.error(f"Network error calling RapidAPI: {e}")
                raise Exception(f"Network error: {str(e)}")
    
    def _parse_rapidapi_response(self, data: Dict, clean_url: str) -> Dict:
        """Parse RapidAPI response into our standard format"""
        
        try:
            # Different RapidAPI services have different response structures
            # Try to handle common formats
            
            # Format 1: Direct data structure
            if 'data' in data:
                post_data = data['data']
            else:
                post_data = data
            
            # Extract media items
            media_items = []
            post_type = 'unknown'
            thumbnail = ''
            caption = ''
            author = ''
            
            # Check for carousel (multiple media)
            if 'carousel_media' in post_data:
                post_type = 'carousel'
                for item in post_data['carousel_media']:
                    media_type = 'video' if item.get('media_type') == 2 else 'image'
                    media_url = item.get('video_versions', [{}])[0].get('url') if media_type == 'video' else item.get('image_versions2', {}).get('candidates', [{}])[0].get('url')
                    thumb_url = item.get('image_versions2', {}).get('candidates', [{}])[0].get('url', '')
                    
                    if media_url:
                        media_items.append({
                            'type': media_type,
                            'url': media_url,
                            'thumbnail': thumb_url or media_url
                        })
            
            # Single video
            elif 'video_versions' in post_data:
                post_type = 'video'
                video_url = post_data['video_versions'][0]['url']
                thumb_url = post_data.get('image_versions2', {}).get('candidates', [{}])[0].get('url', '')
                
                media_items.append({
                    'type': 'video',
                    'url': video_url,
                    'thumbnail': thumb_url or video_url
                })
                thumbnail = thumb_url
            
            # Single image
            elif 'image_versions2' in post_data:
                post_type = 'image'
                image_url = post_data['image_versions2']['candidates'][0]['url']
                
                media_items.append({
                    'type': 'image',
                    'url': image_url,
                    'thumbnail': image_url
                })
                thumbnail = image_url
            
            # Alternative structure: video_url / display_url fields
            elif 'video_url' in post_data:
                post_type = 'video'
                media_items.append({
                    'type': 'video',
                    'url': post_data['video_url'],
                    'thumbnail': post_data.get('display_url', post_data['video_url'])
                })
                thumbnail = post_data.get('display_url', '')
            
            elif 'display_url' in post_data:
                post_type = 'image'
                media_items.append({
                    'type': 'image',
                    'url': post_data['display_url'],
                    'thumbnail': post_data['display_url']
                })
                thumbnail = post_data['display_url']
            
            # Extract caption
            if 'caption' in post_data:
                caption_data = post_data['caption']
                if isinstance(caption_data, dict):
                    caption = caption_data.get('text', '')
                elif isinstance(caption_data, str):
                    caption = caption_data
            
            # Extract author
            if 'user' in post_data:
                author = post_data['user'].get('username', '')
            elif 'owner' in post_data:
                author = post_data['owner'].get('username', '')
            
            # If no media found, return error
            if not media_items:
                logger.error(f"No media found in RapidAPI response: {data}")
                raise Exception("No media found in post. The post may be private or deleted.")
            
            return {
                'type': post_type,
                'media': media_items,
                'thumbnail': thumbnail,
                'caption': caption,
                'author': author,
                'clean_url': clean_url
            }
            
        except KeyError as e:
            logger.error(f"Error parsing RapidAPI response: {e}")
            logger.error(f"Response data: {data}")
            raise Exception(f"Failed to parse Instagram data. Response structure unexpected: {str(e)}")
