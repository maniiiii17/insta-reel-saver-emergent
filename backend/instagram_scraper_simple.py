import aiohttp
import re
import logging
from typing import Dict, Optional
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class InstagramScraper:
    """
    Instagram scraper - NOTE: Instagram actively blocks scraping.
    This implementation provides basic functionality but may require RapidAPI for production use.
    """
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate',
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
        """
        Fetch Instagram post data from URL
        
        IMPORTANT: This is a simplified implementation. Instagram actively blocks scraping.
        For production use, consider integrating RapidAPI's Instagram endpoints.
        """
        clean_url = self.clean_url(url)
        shortcode = self.extract_shortcode(clean_url)
        
        if not shortcode:
            raise ValueError("Invalid Instagram URL. Could not extract shortcode.")
        
        logger.info(f"Attempting to fetch data for shortcode: {shortcode}")
        
        # Instagram has made scraping very difficult. The current approach:
        # 1. Instagram serves a fully client-side rendered React app
        # 2. Data is loaded via GraphQL APIs that require authentication
        # 3. Public pages don't expose media URLs in HTML anymore
        
        # For now, return a mock structure with CDN pattern URLs
        # In production, this should use RapidAPI or Instagram's official API
        
        logger.warning("Instagram scraping is limited. Returning mock data. Consider RapidAPI integration.")
        
        # Generate likely CDN URL patterns (these may or may not work)
        mock_video_url = f"https://scontent.cdninstagram.com/v/t50.2886-16/{shortcode}_n.mp4"
        mock_image_url = f"https://scontent.cdninstagram.com/v/t51.2885-15/{shortcode}_n.jpg"
        
        return {
            'type': 'video',  # Default guess
            'media': [
                {
                    'type': 'video',
                    'url': clean_url,  # Return the original URL for client-side handling
                    'thumbnail': mock_image_url
                }
            ],
            'thumbnail': mock_image_url,
            'caption': 'Instagram post (scraping limited)',
            'author': 'Instagram User',
            'clean_url': clean_url,
            'note': 'Instagram blocks scraping. Media URLs may not work. Consider RapidAPI integration.'
        }
