from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import aiohttp
import aiofiles
import zipfile
import io
from instagram_scraper_rapidapi import InstagramScraperRapidAPI


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Initialize Instagram scraper with RapidAPI
scraper = InstagramScraperRapidAPI()

# Create temp directory for downloads
TEMP_DIR = ROOT_DIR / 'temp_downloads'
TEMP_DIR.mkdir(exist_ok=True)


# Define Models
class ExtractRequest(BaseModel):
    url: str

class MediaItem(BaseModel):
    type: str
    url: str
    thumbnail: str

class ExtractResponse(BaseModel):
    id: str
    type: str
    media: List[MediaItem]
    thumbnail: str
    caption: str
    author: str
    clean_url: str

class DownloadHistory(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    url: str
    media_type: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# Routes
@api_router.get("/")
async def root():
    return {"message": "Instagram Reels Saver API", "version": "1.0"}


@api_router.post("/extract", response_model=ExtractResponse)
async def extract_media(request: ExtractRequest):
    """Extract media information from Instagram URL"""
    try:
        # Clean URL and extract data
        data = await scraper.fetch_post_data(request.url)
        
        # Generate unique ID for this extraction
        extraction_id = str(uuid.uuid4())
        
        # Store in database
        history = DownloadHistory(
            id=extraction_id,
            url=request.url,
            media_type=data['type']
        )
        doc = history.model_dump()
        doc['timestamp'] = doc['timestamp'].isoformat()
        await db.download_history.insert_one(doc)
        
        return ExtractResponse(
            id=extraction_id,
            type=data['type'],
            media=[MediaItem(**item) for item in data['media']],
            thumbnail=data.get('thumbnail', ''),
            caption=data.get('caption', ''),
            author=data.get('author', ''),
            clean_url=scraper.clean_url(request.url)
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logging.error(f"Error extracting media: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to extract media: {str(e)}")


@api_router.get("/download")
async def download_media(url: str, media_type: str = "video"):
    """Download single media file (server-side with CDN fallback)"""
    try:
        # Attempt server-side download
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=scraper.headers, timeout=30) as response:
                if response.status == 200:
                    content = await response.read()
                    
                    # Determine content type and filename
                    content_type = response.headers.get('Content-Type', 'application/octet-stream')
                    extension = 'mp4' if 'video' in media_type else 'jpg'
                    filename = f"instagram_{uuid.uuid4().hex[:8]}.{extension}"
                    
                    # Return as streaming response
                    return StreamingResponse(
                        io.BytesIO(content),
                        media_type=content_type,
                        headers={
                            'Content-Disposition': f'attachment; filename="{filename}"'
                        }
                    )
                else:
                    # Fallback: return CDN URL for client-side download
                    return {"fallback": True, "url": url, "message": "Use client-side download"}
                    
    except Exception as e:
        logging.error(f"Error downloading media: {e}")
        # Return CDN URL as fallback
        return {"fallback": True, "url": url, "message": str(e)}


@api_router.post("/download-zip")
async def download_zip(media_urls: List[str]):
    """Download multiple media files as ZIP"""
    try:
        # Create ZIP file in memory
        zip_buffer = io.BytesIO()
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            async with aiohttp.ClientSession() as session:
                for idx, url in enumerate(media_urls):
                    try:
                        async with session.get(url, headers=scraper.headers, timeout=30) as response:
                            if response.status == 200:
                                content = await response.read()
                                
                                # Determine file extension
                                content_type = response.headers.get('Content-Type', '')
                                if 'video' in content_type:
                                    extension = 'mp4'
                                elif 'image' in content_type:
                                    extension = 'jpg'
                                else:
                                    extension = 'bin'
                                
                                # Add to ZIP
                                filename = f"media_{idx + 1}.{extension}"
                                zip_file.writestr(filename, content)
                    except Exception as e:
                        logging.warning(f"Failed to download {url}: {e}")
                        continue
        
        # Prepare ZIP for download
        zip_buffer.seek(0)
        
        return StreamingResponse(
            zip_buffer,
            media_type='application/zip',
            headers={
                'Content-Disposition': f'attachment; filename="instagram_media_{uuid.uuid4().hex[:8]}.zip"'
            }
        )
        
    except Exception as e:
        logging.error(f"Error creating ZIP: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create ZIP: {str(e)}")


@api_router.get("/history")
async def get_history():
    """Get download history"""
    try:
        history = await db.download_history.find({}, {"_id": 0}).sort("timestamp", -1).limit(50).to_list(50)
        
        for item in history:
            if isinstance(item.get('timestamp'), str):
                item['timestamp'] = datetime.fromisoformat(item['timestamp'])
        
        return history
    except Exception as e:
        logging.error(f"Error fetching history: {e}")
        return []


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()