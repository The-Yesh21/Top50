from flask import Flask, render_template, request, jsonify, redirect, url_for
import requests
from bs4 import BeautifulSoup
import json
import time
from datetime import datetime, timedelta
import random
import re
from urllib.parse import urljoin, urlparse, quote_plus
import urllib3
from fake_useragent import UserAgent
import logging
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Import database functions
from database import get_database, init_database
from scraper_service import get_scraper_service
from scrapers import scrape_amazon_search, scrape_flipkart_search

# Cache for storing scraped data (fallback for when DB is unavailable)
cache = {}
CACHE_TIMEOUT = 300  # Cache timeout in seconds (5 minutes)

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# No MongoDB - using simple in-memory storage

app = Flask(__name__)

# Custom Jinja2 filter for regex replacement
@app.template_filter('regex_replace')
def regex_replace_filter(s, pattern, repl):
    return re.sub(pattern, repl, s)

# Initialize UserAgent for more realistic user agents
try:
    ua = UserAgent()
except:
    ua = None

# Fallback user agents if fake_useragent fails
FALLBACK_USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15'
]

def get_random_user_agent():
    """Get a random user agent"""
    if ua:
        try:
            return ua.random
        except:
            pass
    return random.choice(FALLBACK_USER_AGENTS)

def get_session():
    """Create a session with enhanced anti-bot measures"""
    session = requests.Session()
    
    # Enhanced headers to mimic real browser
    session.headers.update({
        'User-Agent': get_random_user_agent(),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'en-US,en;q=0.9,hi;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'Cache-Control': 'max-age=0',
        'DNT': '1',
        'Sec-CH-UA': '"Not A(Brand";v="99", "Google Chrome";v="121", "Chromium";v="121"',
        'Sec-CH-UA-Mobile': '?0',
        'Sec-CH-UA-Platform': '"Windows"'
    })
    
    return session

def make_request_with_retry(session, url, max_retries=3):
    """Make request with retry logic and different strategies"""
    for attempt in range(max_retries):
        try:
            # Add random delay - reduced for faster loading
            time.sleep(random.uniform(0.5, 1.5))
            
            # Rotate user agent on retry
            if attempt > 0:
                session.headers['User-Agent'] = get_random_user_agent()
            
            response = session.get(
                url,
                timeout=30,
                verify=False,
                allow_redirects=True
            )
            
            logger.info(f"Attempt {attempt + 1}: Status {response.status_code} for {url[:50]}...")
            
            if response.status_code == 200:
                return response
            elif response.status_code == 503:
                # Service unavailable - longer wait
                time.sleep(random.uniform(5, 10))
            elif response.status_code in [429, 403]:
                # Rate limited or forbidden - wait and change user agent
                time.sleep(random.uniform(10, 20))
                
        except Exception as e:
            logger.error(f"Request attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(random.uniform(5, 10))
    
    return None

def get_cached_data(key):
    """Retrieve data from cache if not expired."""
    if key in cache:
        data, timestamp = cache[key]
        if datetime.now() - timestamp < timedelta(seconds=CACHE_TIMEOUT):
            logger.info(f"Cache hit for {key}")
            return data
    logger.info(f"Cache miss or expired for {key}")
    return None

def set_cache_data(key, data):
    """Store data in cache with current timestamp."""
    cache[key] = (data, datetime.now())
    logger.info(f"Data cached for {key}")

def clean_text(text):
    """Clean and normalize text"""
    if not text:
        return ""
    return ' '.join(text.strip().split())

def extract_price(price_text):
    """Extract price from text with better patterns"""
    if not price_text:
        return "Price not available"
    
    # Clean the text first
    cleaned = re.sub(r'[^\d.,₹\-\s]', ' ', str(price_text))
    
    # Look for Indian Rupee patterns
    patterns = [
        r'₹[\s]*[\d,]+(?:\.[\d]{1,2})?',  # ₹1,234.56
        r'[\d,]+(?:\.[\d]{1,2})?[\s]*₹',  # 1,234.56₹
        r'Rs\.?[\s]*[\d,]+(?:\.[\d]{1,2})?',  # Rs.1,234.56
        r'INR[\s]*[\d,]+(?:\.[\d]{1,2})?',  # INR 1,234.56
        r'[\d,]+(?:\.[\d]{1,2})?'  # Just numbers
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, cleaned)
        if matches:
            price = matches[0].strip()
            # Ensure ₹ symbol
            if not any(symbol in price for symbol in ['₹', 'Rs', 'INR']):
                price = f"₹{price}"
            return price
    
    return "Check price"


def get_sample_deals():
    """Enhanced sample deals as fallback"""
    return {
        'amazon': [
            {
                'title': 'Samsung Galaxy M34 5G (Midnight Blue, 128GB) with 6000mAh Battery',
                'price': '₹16,999',
                'discount': 'Great Indian Festival',
                'platform': 'Amazon',
                'url': 'https://www.amazon.in/dp/B0C9J9XK8P',
                'image_url': 'https://m.media-amazon.com/images/I/61C4b+iWd0L._SL1500_.jpg'
            },
            {
                'title': 'OnePlus Nord CE 3 Lite 5G (Pastel Lime, 128GB) | 67W SUPERVOOC',
                'price': '₹19,999',
                'discount': 'Limited Time Deal',
                'platform': 'Amazon',
                'url': 'https://www.amazon.in/dp/B0C1J9XK8P',
                'image_url': 'https://m.media-amazon.com/images/I/41Ld00Xgo3L._SL1000_.jpg'
            },
            {
                'title': 'boAt Airdopes 141 Bluetooth TWS Earbuds with 42H Playtime',
                'price': '₹1,299',
                'discount': '35% off',
                'platform': 'Amazon',
                'url': 'https://www.amazon.in/dp/B09N3ZN6BY',
                'image_url': 'https://m.media-amazon.com/images/I/61u3g9JTdXL._SL1500_.jpg'
            },
            {
                'title': 'Fire TV Stick 4K Max streaming device, Wi-Fi 6',
                'price': '₹4,999',
                'discount': 'Deal of the Day',
                'platform': 'Amazon',
                'url': 'https://www.amazon.in/dp/B08MQZXN1X',
                'image_url': 'https://m.media-amazon.com/images/I/51TjJOTfslL._SL1000_.jpg'
            },
            {
                'title': 'Apple AirPods (3rd Generation) with Lightning Charging Case',
                'price': '₹18,900',
                'discount': 'Prime Deal',
                'platform': 'Amazon',
                'url': 'https://www.amazon.in/dp/B09JQL3NWT',
                'image_url': 'https://m.media-amazon.com/images/I/61SUj2aKoEL._SL1500_.jpg'
            }
        ],
        'flipkart': [
            {
                'title': 'Realme Narzo 60 5G (Mars Orange, 128 GB) (8 GB RAM)',
                'price': '₹17,999',
                'discount': 'Big Billion Days',
                'platform': 'Flipkart',
                'url': 'https://www.flipkart.com/realme-narzo-60-5g-mars-orange-128-gb/p/itm4b8c5c8c8c8c8',
                'image_url': 'https://rukminim2.flixcart.com/image/416/416/xif0q/mobile/a/c/k/-original-imagtc2d27zt9gdt.jpeg'
            },
            {
                'title': 'Mi Smart Band 8 (Black Strap, Regular) 1.62 AMOLED Display',
                'price': '₹2,499',
                'discount': '30% off',
                'platform': 'Flipkart',
                'url': 'https://www.flipkart.com/mi-smart-band-8-black/p/itm4b8c5c8c8c8c8',
                'image_url': 'https://rukminim2.flixcart.com/image/416/416/xif0q/smartwatch/w/m/4/-original-imagqnhzgm7hwkna.jpeg'
            },
            {
                'title': 'JBL Flip 6 Portable Bluetooth Speaker, Bold Sound',
                'price': '₹7,999',
                'discount': 'Flipkart Plus',
                'platform': 'Flipkart',
                'url': 'https://www.flipkart.com/jbl-flip-6-portable-bluetooth-speaker/p/itm4b8c5c8c8c8c8',
                'image_url': 'https://rukminim2.flixcart.com/image/416/416/kx6isnk0/speaker/mobile-tablet-speaker/v/8/s/flip-6-jbl-original-imag9wkyhajktqv7.jpeg'
            },
            {
                'title': 'ASUS VivoBook 15 (2022) Core i3 12th Gen 15.6-inch FHD',
                'price': '₹35,990',
                'discount': 'Bank Offer',
                'platform': 'Flipkart',
                'url': 'https://www.flipkart.com/asus-vivobook-15-core-i3-12th-gen/p/itm4b8c5c8c8c8c8',
                'image_url': 'https://rukminim2.flixcart.com/image/416/416/l2p23rk0/computer/e/x/p/-original-imagdxupaxgzqfnq.jpeg'
            }
        ]
    }

@app.route('/loading')
def loading():
    """Loading page with countdown"""
    return render_template('loading.html')

@app.route('/')
def index():
    """Main page showing deals from MongoDB - fast loading!"""
    logger.info("🔄 Loading deals from database...")
    
    # Check if we should force fresh scraping (for testing)
    force_fresh = request.args.get('fresh', '0') == '1'
    
    # Initialize database if needed
    db = get_database()
    
    if not db:
        logger.warning("❌ Database not available, using fallback...")
        return render_fallback_deals()
    
    try:
        # Get recent deals from MongoDB with progressive fallback
        all_deals = []
        time_periods = [24, 72, 168, 720]  # 24h, 3 days, 7 days, 30 days
        
        for hours in time_periods:
            all_deals = db.get_recent_deals(limit=200, hours_ago=hours)
            if len(all_deals) >= 50:  # We have enough deals
                logger.info(f"📊 Found {len(all_deals)} deals from last {hours} hours")
                break
            elif len(all_deals) > 0:
                logger.info(f"📊 Found only {len(all_deals)} deals from last {hours} hours, trying longer period...")
        
        # Separate by platform
        amazon_deals = [deal for deal in all_deals if deal['platform'] == 'Amazon']
        flipkart_deals = [deal for deal in all_deals if deal['platform'] == 'Flipkart']
        
        # Log the actual counts for debugging
        logger.info(f"🔍 Deal breakdown: Amazon={len(amazon_deals)}, Flipkart={len(flipkart_deals)}, Total={len(all_deals)}")
        
        # If still no deals OR forcing fresh, handle appropriately
        if len(all_deals) == 0 or force_fresh:
            if len(all_deals) == 0:
                logger.info("🚀 No deals in database, starting background scraper...")
                scraper_service = get_scraper_service()
                scraper_service.start_background_scraping()
            
            # Show empty state with option to scrape
            return render_template('index.html', 
                                 amazon_deals=[],
                                 flipkart_deals=[],
                                 all_deals=[],
                                 scraping_status={
                                     'amazon_count': 0,
                                     'flipkart_count': 0,
                                     'total_count': 0,
                                     'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                                     'source': 'empty_database',
                                     'message': 'Database is empty after cleanup. Use admin panel to scrape fresh deals.'
                                 })
        
        logger.info(f"✅ Loaded {len(all_deals)} deals from database (Amazon: {len(amazon_deals)}, Flipkart: {len(flipkart_deals)})")
        
        return render_template('index.html', 
                             amazon_deals=amazon_deals,
                             flipkart_deals=flipkart_deals,
                             all_deals=all_deals,
                             scraping_status={
                                 'amazon_count': len(amazon_deals),
                                 'flipkart_count': len(flipkart_deals),
                                 'total_count': len(all_deals),
                                 'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                                 'source': 'database'
                             })
    
    except Exception as e:
        logger.error(f"❌ Error loading deals from database: {e}")
        return render_fallback_deals()

def render_fallback_deals():
    """Render page with sample deals as fallback"""
    logger.info("📋 Using fallback sample deals")
    sample_deals = get_sample_deals()
    amazon_deals = sample_deals['amazon']
    flipkart_deals = sample_deals['flipkart']
    all_deals = amazon_deals + flipkart_deals
    
    return render_template('index.html', 
                         amazon_deals=amazon_deals,
                         flipkart_deals=flipkart_deals,
                         all_deals=all_deals,
                         scraping_status={
                             'amazon_count': len(amazon_deals),
                             'flipkart_count': len(flipkart_deals),
                             'total_count': len(all_deals),
                             'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                             'source': 'fallback'
                         })

@app.route('/api/deals')
def api_deals():
    """API endpoint to get deals from MongoDB"""
    db = get_database()
    
    if not db:
        return jsonify({
            'error': 'Database not available',
            'fallback': True,
            'deals': get_sample_deals()
        })
    
    try:
        # Use same progressive fallback as main page for consistency
        all_deals = []
        time_periods = [24, 72, 168, 720]  # 24h, 3 days, 7 days, 30 days
        
        for hours in time_periods:
            all_deals = db.get_recent_deals(limit=200, hours_ago=hours)
            if len(all_deals) >= 50:  # We have enough deals
                break
        
        amazon_deals = [deal for deal in all_deals if deal['platform'] == 'Amazon']
        flipkart_deals = [deal for deal in all_deals if deal['platform'] == 'Flipkart']
        
        return jsonify({
            'amazon_deals': amazon_deals,
            'flipkart_deals': flipkart_deals,
            'total_deals': len(all_deals),
            'source': 'database',
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error getting deals from API: {e}")
        return jsonify({
            'error': str(e),
            'fallback': True,
            'deals': get_sample_deals()
        })

@app.route('/api/scrape-and-store')
def api_scrape_and_store():
    """API endpoint to manually trigger scraping and storing"""
    db = get_database()
    
    if not db:
        return jsonify({
            'error': 'Database not available'
        })
    
    try:
        start_time = time.time()
        
        # Scrape fresh deals - get 50+ from each platform with diverse categories
        search_terms = [
            'smartphone', 'mobile phone', 'iphone', 'samsung galaxy',
            'laptop', 'notebook', 'macbook', 'dell laptop',
            'headphones', 'earbuds', 'bluetooth headphones', 'wireless earphones',
            'smart watch', 'fitness tracker', 'apple watch', 'smartwatch',
            'tablet', 'ipad', 'android tablet',
            'camera', 'dslr', 'webcam', 'action camera',
            'speaker', 'bluetooth speaker', 'home theater',
            'television', 'smart tv', 'led tv', '4k tv',
            'gaming', 'gaming laptop', 'gaming headset', 'gaming mouse',
            'home appliances', 'kitchen appliances', 'air conditioner', 'refrigerator',
            'fashion', 'clothing', 'shoes', 'bags',
            'books', 'kindle', 'study material',
            'fitness', 'gym equipment', 'yoga mat', 'protein',
            'electronics', 'gadgets', 'accessories', 'power bank'
        ]
        
        logger.info("🛒 Scraping Amazon for 50+ deals...")
        amazon_deals = scrape_amazon_search(search_terms, 5)  # 10 terms x 5 deals = 50 deals
        
        time.sleep(random.uniform(2, 3))
        
        logger.info("🛍️ Scraping Flipkart for 50+ deals...")
        flipkart_deals = scrape_flipkart_search(search_terms, 5)  # 10 terms x 5 deals = 50 deals
        
        all_deals = amazon_deals + flipkart_deals
        
        # Store in database
        if all_deals:
            inserted_count = db.insert_deals(all_deals)
            end_time = time.time()
            
            return jsonify({
                'success': True,
                'scraped_deals': len(all_deals),
                'inserted_deals': inserted_count,
                'scraping_time': f"{end_time - start_time:.2f}s",
                'timestamp': datetime.now().isoformat()
            })
        else:
            return jsonify({
                'success': False,
                'message': 'No deals found during scraping',
                'scraping_time': f"{time.time() - start_time:.2f}s"
            })
    
    except Exception as e:
        logger.error(f"Error in scrape and store: {e}")
        return jsonify({
            'error': str(e)
        })

@app.route('/api/stats')
def api_stats():
    """API endpoint to get database statistics"""
    db = get_database()
    
    if not db:
        return jsonify({
            'error': 'Database not available'
        })
    
    try:
        stats = db.get_stats()
        scraper_service = get_scraper_service()
        scraper_status = scraper_service.get_status()
        
        return jsonify({
            'database_stats': stats,
            'scraper_status': scraper_status,
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return jsonify({
            'error': str(e)
        })

@app.route('/api/cleanup')
def api_cleanup():
    """API endpoint to manually cleanup old deals"""
    db = get_database()
    
    if not db:
        return jsonify({
            'error': 'Database not available'
        })
    
    try:
        days = request.args.get('days', 7, type=int)
        cleanup_type = request.args.get('type', 'delete')  # 'delete' or 'deactivate'
        
        if cleanup_type == 'delete':
            deleted_count = db.cleanup_old_deals(days_old=days)
            message = f'Permanently deleted {deleted_count} deals older than {days} days'
        else:
            # Just mark as inactive instead of deleting
            deactivated_count = db.deactivate_old_deals(days_old=days)
            message = f'Deactivated {deactivated_count} deals older than {days} days'
            deleted_count = deactivated_count
        
        return jsonify({
            'success': True,
            'deleted_count': deleted_count,
            'days_cleaned': days,
            'cleanup_type': cleanup_type,
            'message': message,
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        logger.error(f"Error during cleanup: {e}")
        return jsonify({
            'error': str(e)
        })

@app.route('/api/delete-all-deals')
def api_delete_all_deals():
    """API endpoint to delete all deals from database"""
    db = get_database()
    
    if not db:
        return jsonify({
            'error': 'Database not available'
        })
    
    try:
        # Get confirmation parameter
        confirm = request.args.get('confirm', '').lower()
        if confirm != 'yes':
            return jsonify({
                'error': 'This action requires confirmation. Add ?confirm=yes to the URL'
            })
        
        # Delete all active deals
        result = db.collection.delete_many({"is_active": True})
        
        logger.info(f"🗑️ Deleted all {result.deleted_count} deals from database")
        
        return jsonify({
            'success': True,
            'deleted_count': result.deleted_count,
            'message': f'Successfully deleted all {result.deleted_count} deals from database',
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        logger.error(f"Error deleting all deals: {e}")
        return jsonify({
            'error': str(e)
        })

@app.route('/api/force-refresh')
def api_force_refresh():
    """API endpoint to force refresh page data from database"""
    db = get_database()
    
    if not db:
        return jsonify({
            'error': 'Database not available'
        })
    
    try:
        # Get fresh stats and recent deals
        stats = db.get_stats()
        recent_deals = db.get_recent_deals(limit=10, hours_ago=24)
        
        return jsonify({
            'success': True,
            'stats': stats,
            'sample_deals': recent_deals[:5],  # Just first 5 as sample
            'message': 'Database refreshed successfully',
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        logger.error(f"Error force refreshing: {e}")
        return jsonify({
            'error': str(e)
        })
    


@app.route('/search')
def search():
    """Enhanced search functionality"""
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({'error': 'No search query provided'})
    
    logger.info(f"🔍 Enhanced search for: {query}")
    
    # Search on both platforms with enhanced methods
    amazon_results = scrape_amazon_search([query], 6)
    time.sleep(random.uniform(2, 4))
    flipkart_results = scrape_flipkart_search([query], 4)
    
    all_results = amazon_results + flipkart_results
    
    return jsonify({
        'query': query,
        'results': all_results,
        'total_results': len(all_results),
        'total_deals': len(all_results),  # Add this for consistency with refresh endpoint
        'amazon_count': len(amazon_results),
        'flipkart_count': len(flipkart_results),
        'timestamp': datetime.now().isoformat()
    })

@app.route('/admin')
def admin():
    """Admin interface for MongoDB management"""
    return render_template('admin.html')

@app.route('/debug')
def debug_scraping():
    """Debug endpoint to test scraping"""
    logger.info("🔧 Debug scraping test")
    
    # Test with a simple query
    test_query = "smartphone"
    
    amazon_test = scrape_amazon_search([test_query], 2)
    flipkart_test = scrape_flipkart_search([test_query], 2)
    
    return jsonify({
        'debug': True,
        'test_query': test_query,
        'amazon_results': len(amazon_test),
        'flipkart_results': len(flipkart_test),
        'amazon_sample': amazon_test[:1] if amazon_test else None,
        'flipkart_sample': flipkart_test[:1] if flipkart_test else None,
        'timestamp': datetime.now().isoformat()
    })

if __name__ == '__main__':
    logger.info("🚀 Starting Enhanced Flask Deal Scraper...")
    logger.info("🛡️ Enhanced anti-bot measures and retry logic enabled")
    
    # Use a more stable server configuration
    try:
        app.run(debug=True, host='127.0.0.1', port=5000, threaded=True, use_reloader=False)
    except KeyboardInterrupt:
        logger.info("👋 Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
    finally:
        logger.info("👋 Application shutdown complete")
