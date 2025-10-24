import { useState, useEffect } from 'react';
import '@/App.css';
import axios from 'axios';
import { Download, Loader2, Image as ImageIcon, Video, Package, AlertCircle, CheckCircle } from 'lucide-react';
import { BrowserRouter, Routes, Route, useNavigate, useSearchParams } from 'react-router-dom';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Share Target Handler Component
function ShareHandler() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  useEffect(() => {
    const sharedUrl = searchParams.get('url') || searchParams.get('text') || searchParams.get('title');
    if (sharedUrl && sharedUrl.includes('instagram.com')) {
      // Navigate to home with the URL
      navigate(`/?shared=${encodeURIComponent(sharedUrl)}`);
    } else {
      navigate('/');
    }
  }, [navigate, searchParams]);

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-50 via-pink-50 to-orange-50 flex items-center justify-center">
      <div className="text-center">
        <Loader2 className="w-12 h-12 animate-spin text-purple-600 mx-auto mb-4" />
        <p className="text-gray-600">Processing shared content...</p>
      </div>
    </div>
  );
}

// Main Home Component
function Home() {
  const [searchParams] = useSearchParams();
  const [url, setUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [downloading, setDownloading] = useState({});
  const [installPrompt, setInstallPrompt] = useState(null);

  // Handle shared URL from Instagram
  useEffect(() => {
    const sharedUrl = searchParams.get('shared');
    if (sharedUrl) {
      setUrl(decodeURIComponent(sharedUrl));
      // Clear URL params
      window.history.replaceState({}, document.title, '/');
    }
  }, [searchParams]);

  // Register Service Worker
  useEffect(() => {
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker
        .register('/service-worker.js')
        .then((registration) => {
          console.log('Service Worker registered:', registration);
        })
        .catch((error) => {
          console.log('Service Worker registration failed:', error);
        });
    }

    // Handle PWA install prompt
    window.addEventListener('beforeinstallprompt', (e) => {
      e.preventDefault();
      setInstallPrompt(e);
    });
  }, []);

  const handleInstallPWA = async () => {
    if (!installPrompt) return;

    installPrompt.prompt();
    const { outcome } = await installPrompt.userChoice;
    
    if (outcome === 'accepted') {
      console.log('PWA installed');
    }
    setInstallPrompt(null);
  };

  const handleExtract = async (e) => {
    e.preventDefault();
    
    if (!url.trim()) {
      setError('Please enter an Instagram URL');
      return;
    }

    setLoading(true);
    setError('');
    setResult(null);

    try {
      const response = await axios.post(`${API}/extract`, { url });
      setResult(response.data);
    } catch (err) {
      const errorMessage = err.response?.data?.detail || 'Failed to extract media. Please check the URL and try again.';
      
      // Check if it's an API key configuration error
      if (errorMessage.includes('RapidAPI key not configured') || errorMessage.includes('API key')) {
        setError('⚙️ Configuration Required: Please add your RapidAPI key to the backend .env file. See README for instructions.');
      } else {
        setError(errorMessage);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadSingle = async (mediaUrl, index, type) => {
    setDownloading({ ...downloading, [index]: true });

    try {
      const response = await axios.get(`${API}/download`, {
        params: { url: mediaUrl, media_type: type },
        responseType: 'blob',
      });

      // Check if it's a fallback response (JSON)
      if (response.headers['content-type']?.includes('application/json')) {
        const reader = new FileReader();
        reader.onload = () => {
          const data = JSON.parse(reader.result);
          if (data.fallback) {
            // Open CDN URL directly
            window.open(mediaUrl, '_blank');
          }
        };
        reader.readAsText(response.data);
      } else {
        // Server-side download successful
        const blob = new Blob([response.data]);
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = `instagram_${type}_${index + 1}.${type === 'video' ? 'mp4' : 'jpg'}`;
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.URL.revokeObjectURL(downloadUrl);
      }
    } catch (err) {
      console.error('Download error:', err);
      // Fallback to direct URL
      window.open(mediaUrl, '_blank');
    } finally {
      setDownloading({ ...downloading, [index]: false });
    }
  };

  const handleDownloadAll = async () => {
    if (!result || result.media.length === 0) return;

    setDownloading({ all: true });

    try {
      const mediaUrls = result.media.map(m => m.url);
      const response = await axios.post(`${API}/download-zip`, mediaUrls, {
        responseType: 'blob',
      });

      const blob = new Blob([response.data], { type: 'application/zip' });
      const downloadUrl = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = downloadUrl;
      link.download = `instagram_media_${Date.now()}.zip`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(downloadUrl);
    } catch (err) {
      console.error('Zip download error:', err);
      alert('Failed to create ZIP file. Try downloading individually.');
    } finally {
      setDownloading({ all: false });
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-50 via-pink-50 to-orange-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-4xl mx-auto px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gradient-to-br from-purple-500 to-pink-500 rounded-xl flex items-center justify-center">
                <Download className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900">InstaReels Saver</h1>
                <p className="text-xs text-gray-500">Download Instagram Reels & Posts</p>
              </div>
            </div>
            
            {/* Install PWA Button */}
            {installPrompt && (
              <button
                onClick={handleInstallPWA}
                className="bg-purple-500 hover:bg-purple-600 text-white px-3 py-2 rounded-lg text-sm font-medium transition-colors flex items-center space-x-1"
                data-testid="install-pwa-button"
              >
                <Download className="w-4 h-4" />
                <span>Install App</span>
              </button>
            )}
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-4xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        {/* Input Form */}
        <div className="bg-white rounded-2xl shadow-lg p-6 mb-6">
          <form onSubmit={handleExtract} className="space-y-4">
            <div>
              <label htmlFor="url" className="block text-sm font-medium text-gray-700 mb-2">
                Instagram URL
              </label>
              <div className="relative">
                <input
                  id="url"
                  type="text"
                  data-testid="url-input"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  placeholder="https://www.instagram.com/reel/..."
                  className="w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-purple-500 focus:border-transparent outline-none transition"
                  disabled={loading}
                />
              </div>
            </div>

            <button
              type="submit"
              data-testid="extract-button"
              disabled={loading}
              className="w-full bg-gradient-to-r from-purple-500 to-pink-500 text-white font-semibold py-3 px-6 rounded-xl hover:from-purple-600 hover:to-pink-600 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 flex items-center justify-center space-x-2"
            >
              {loading ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  <span>Extracting...</span>
                </>
              ) : (
                <>
                  <Download className="w-5 h-5" />
                  <span>Extract Media</span>
                </>
              )}
            </button>
          </form>

          {/* Error Message */}
          {error && (
            <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-xl flex items-start space-x-3" data-testid="error-message">
              <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
              <p className="text-sm text-red-700">{error}</p>
            </div>
          )}
        </div>

        {/* Results */}
        {result && (
          <div className="space-y-6">
            {/* Info Card */}
            <div className="bg-white rounded-2xl shadow-lg p-6">
              <div className="flex items-start space-x-4">
                <div className="flex-1">
                  <div className="flex items-center space-x-2 mb-2">
                    <span className="text-sm font-medium text-gray-500">@{result.author}</span>
                    <span className="px-2 py-1 bg-purple-100 text-purple-700 text-xs font-medium rounded-full">
                      {result.type === 'carousel' ? 'Carousel' : result.type === 'video' ? 'Video' : 'Image'}
                    </span>
                  </div>
                  {result.caption && (
                    <p className="text-sm text-gray-600 line-clamp-3">{result.caption}</p>
                  )}
                </div>
              </div>

              {/* Download All Button */}
              {result.media.length > 1 && (
                <button
                  onClick={handleDownloadAll}
                  data-testid="download-all-button"
                  disabled={downloading.all}
                  className="mt-4 w-full bg-gradient-to-r from-blue-500 to-cyan-500 text-white font-semibold py-3 px-6 rounded-xl hover:from-blue-600 hover:to-cyan-600 disabled:opacity-50 transition-all duration-200 flex items-center justify-center space-x-2"
                >
                  {downloading.all ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      <span>Creating ZIP...</span>
                    </>
                  ) : (
                    <>
                      <Package className="w-5 h-5" />
                      <span>Download All ({result.media.length} files)</span>
                    </>
                  )}
                </button>
              )}
            </div>

            {/* Media Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {result.media.map((media, index) => (
                <div key={index} className="bg-white rounded-2xl shadow-lg overflow-hidden group">
                  {/* Thumbnail */}
                  <div className="relative aspect-square bg-gray-100">
                    <img
                      src={media.thumbnail}
                      alt={`Media ${index + 1}`}
                      className="w-full h-full object-cover"
                      data-testid={`media-thumbnail-${index}`}
                    />
                    <div className="absolute inset-0 bg-black bg-opacity-0 group-hover:bg-opacity-30 transition-all duration-200 flex items-center justify-center">
                      {media.type === 'video' && (
                        <div className="bg-white bg-opacity-90 rounded-full p-3">
                          <Video className="w-6 h-6 text-gray-800" />
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="p-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        {media.type === 'video' ? (
                          <Video className="w-4 h-4 text-gray-500" />
                        ) : (
                          <ImageIcon className="w-4 h-4 text-gray-500" />
                        )}
                        <span className="text-sm text-gray-600 capitalize">{media.type}</span>
                      </div>
                      <button
                        onClick={() => handleDownloadSingle(media.url, index, media.type)}
                        data-testid={`download-button-${index}`}
                        disabled={downloading[index]}
                        className="flex items-center space-x-1 bg-purple-500 hover:bg-purple-600 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors disabled:opacity-50"
                      >
                        {downloading[index] ? (
                          <Loader2 className="w-4 h-4 animate-spin" />
                        ) : (
                          <Download className="w-4 h-4" />
                        )}
                        <span>Download</span>
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Instructions */}
        {!result && !loading && (
          <div className="bg-white rounded-2xl shadow-lg p-8 text-center">
            <div className="w-16 h-16 bg-gradient-to-br from-purple-100 to-pink-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <Download className="w-8 h-8 text-purple-600" />
            </div>
            <h2 className="text-2xl font-bold text-gray-900 mb-2">How to use</h2>
            <ol className="text-left text-gray-600 space-y-2 max-w-md mx-auto">
              <li className="flex items-start space-x-2">
                <span className="flex-shrink-0 w-6 h-6 bg-purple-500 text-white rounded-full flex items-center justify-center text-sm font-medium">1</span>
                <span>Copy the Instagram Reel or Post URL</span>
              </li>
              <li className="flex items-start space-x-2">
                <span className="flex-shrink-0 w-6 h-6 bg-purple-500 text-white rounded-full flex items-center justify-center text-sm font-medium">2</span>
                <span>Paste the URL in the input above</span>
              </li>
              <li className="flex items-start space-x-2">
                <span className="flex-shrink-0 w-6 h-6 bg-purple-500 text-white rounded-full flex items-center justify-center text-sm font-medium">3</span>
                <span>Click Extract Media and download your content</span>
              </li>
            </ol>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="max-w-4xl mx-auto px-4 py-6 text-center text-sm text-gray-500">
        <p>Made with ❤️ for downloading public Instagram content</p>
        <p className="mt-2 text-xs">Install this app on your phone to share directly from Instagram!</p>
      </footer>
    </div>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/share" element={<ShareHandler />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;