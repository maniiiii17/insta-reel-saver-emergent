# 🚀 RapidAPI Setup Guide for Instagram Reels Saver

## ⚠️ Important: Why RapidAPI?

Instagram actively blocks web scraping by:
- Serving fully client-side rendered React apps
- Requiring authentication for GraphQL APIs  
- Implementing bot detection and rate limiting

**RapidAPI provides reliable, legal access to Instagram data.**

---

## 📋 Step-by-Step Setup

### 1. Create RapidAPI Account

1. Go to [https://rapidapi.com/](https://rapidapi.com/)
2. Click **"Sign Up"** (free account available)
3. Verify your email

### 2. Subscribe to Instagram API

**Recommended APIs** (choose one):

**Option A: Instagram Scraper API 2** (Recommended)
- URL: https://rapidapi.com/social-api1-instagram/api/instagram-scraper-api2
- Free tier: 100 requests/month
- Paid: Starting from $5/month for 1000 requests

**Option B: Instagram Bulk Profile Scraper**
- URL: https://rapidapi.com/omarmhaimdat/api/instagram-bulk-profile-scrapper
- Free tier available

**Steps to Subscribe:**
1. Click on your chosen API
2. Click **"Subscribe to Test"** or **"Pricing"**
3. Select a plan (start with Free/Basic)
4. Complete subscription

### 3. Get Your API Key

1. After subscribing, go to the API page
2. Look for **"Code Snippets"** section
3. You'll see headers like:
   ```
   X-RapidAPI-Key: YOUR_KEY_HERE
   X-RapidAPI-Host: instagram-scraper-api2.p.rapidapi.com
   ```
4. **Copy your API Key** (the long string after `X-RapidAPI-Key:`)

### 4. Configure the Application

1. Open `/app/backend/.env` file
2. Replace `YOUR_RAPIDAPI_KEY_HERE` with your actual key:
   ```env
   RAPIDAPI_KEY="abc123xyz456..."
   ```
3. Update the host if using a different API:
   ```env
   RAPIDAPI_HOST="instagram-scraper-api2.p.rapidapi.com"
   ```

### 5. Restart Backend

```bash
sudo supervisorctl restart backend
```

---

## 🧪 Testing

### Test API Connection

```bash
curl -X POST http://localhost:8001/api/extract \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.instagram.com/reel/SHORTCODE/"}'
```

### Expected Response

**Success:**
```json
{
  "id": "...",
  "type": "video",
  "media": [
    {
      "type": "video",
      "url": "https://...",
      "thumbnail": "https://..."
    }
  ],
  "caption": "...",
  "author": "username"
}
```

**Error (No API Key):**
```json
{
  "detail": "RapidAPI key not configured. Please add RAPIDAPI_KEY to .env file"
}
```

---

## 💰 Pricing Comparison

| API Service | Free Tier | Basic Plan | Requests/Month |
|-------------|-----------|------------|----------------|
| Instagram Scraper API 2 | 100 | $5/mo | 1,000 |
| Instagram Bulk Scraper | 500 | $10/mo | 10,000 |
| Instagram Data API | 50 | $3/mo | 500 |

**Recommendation:** Start with free tier, upgrade if you exceed limits.

---

## 🔧 Troubleshooting

### "401 Unauthorized"
- ✅ Check API key is correct in `.env`
- ✅ Ensure no extra spaces or quotes
- ✅ Verify subscription is active on RapidAPI

### "403 Forbidden"  
- ✅ Check you're subscribed to the API
- ✅ Verify plan hasn't expired
- ✅ Try a different Instagram API on RapidAPI

### "429 Rate Limit"
- ✅ You've exceeded your plan's request limit
- ✅ Wait for limit to reset (usually monthly)
- ✅ Or upgrade to higher tier

### "No media found"
- ✅ Post might be private
- ✅ Post might be deleted
- ✅ Try a different public reel URL

---

## 📝 Alternative APIs

If the recommended APIs don't work, try these alternatives on RapidAPI:

1. **Instagram Data API** - by SocialAPIs
2. **Instagram Scraper** - by social-media-api
3. **Instagram GraphQL API** - by rakibulalam
4. **Instagram Private API** - by letscrape

**Note:** Each API has different response structures. The scraper is built to handle common formats, but you may need to adjust `_parse_rapidapi_response()` in `/app/backend/instagram_scraper_rapidapi.py`.

---

## 🎯 Next Steps

Once API key is configured:

1. ✅ Test extraction with real Instagram URLs
2. ✅ Test carousel posts (multiple images)
3. ✅ Test PWA installation on mobile
4. ✅ Test "Share from Instagram" functionality

---

## 📞 Support

**RapidAPI Issues:**
- https://docs.rapidapi.com/
- support@rapidapi.com

**App Issues:**
- Check backend logs: `tail -f /var/log/supervisor/backend.*.log`
- Verify .env configuration
- Ensure backend is running: `sudo supervisorctl status`

---

**Ready to go!** Add your API key to `.env` and start downloading Instagram content! 🎉
