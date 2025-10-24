# InstaReels Saver - Instagram Reels & Post Downloader

A Progressive Web App (PWA) for downloading Instagram Reels and Posts with carousel support.

## ⚡ Quick Start

1. **Add RapidAPI Key** (Required for Instagram data extraction)
   - See [RAPIDAPI_SETUP.md](/app/RAPIDAPI_SETUP.md) for detailed instructions
   - Add your key to `/app/backend/.env`:
     ```env
     RAPIDAPI_KEY="your_key_here"
     ```

2. **Restart Backend**
   ```bash
   sudo supervisorctl restart backend
   ```

3. **Start Using**
   - Open: https://code-comfort-zone.preview.emergentagent.com/
   - Paste any Instagram Reel/Post URL
   - Download media!

## Features

✅ **URL Cleaning** - Automatically removes tracking parameters (igsh, utm_*, etc.)
✅ **RapidAPI Integration** - Reliable Instagram data extraction
✅ **Carousel Support** - Download all images/videos from carousel posts
✅ **Individual Downloads** - Download each media item separately
✅ **Batch Download** - Download all media as a ZIP file
✅ **PWA Enabled** - Install on mobile and share directly from Instagram
✅ **Server-Side + CDN Fallback** - Attempts server download, falls back to CDN
✅ **Modern UI** - Clean, responsive interface with Tailwind CSS

## Tech Stack

- **Backend**: FastAPI (Python) + MongoDB + RapidAPI
- **Frontend**: React + Tailwind CSS + shadcn/ui components
- **Data Source**: RapidAPI Instagram endpoints
- **PWA**: Service Worker + Web App Manifest + Share Target API

## How to Use

### Web Interface
1. Copy any Instagram Reel or Post URL
2. Paste it into the input field
3. Click "Extract Media"
4. Download individual files or all as ZIP

### PWA Installation (Mobile)
1. Open the app in your mobile browser
2. Click "Install App" button (or "Add to Home Screen")
3. Once installed, you can share Instagram content directly to the app:
   - Open Instagram → Find a Reel/Post
   - Tap Share → Select "InstaReels Saver"
   - The app will open with the URL pre-filled

## Important Notes

### Why RapidAPI?
Instagram actively blocks web scraping. RapidAPI provides:
- ✅ Reliable, legal access to Instagram data
- ✅ No bot detection issues
- ✅ Consistent API structure
- ✅ 100+ free requests/month

See [RAPIDAPI_SETUP.md](/app/RAPIDAPI_SETUP.md) for setup instructions.

## Testing

### Test Backend API
```bash
# Health check
curl http://localhost:8001/api/

# Test extraction (replace with real Instagram URL)
curl -X POST http://localhost:8001/api/extract \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.instagram.com/reel/SHORTCODE/"}'
```

---

**Disclaimer**: This tool is for personal use only. Respect Instagram's Terms of Service.
