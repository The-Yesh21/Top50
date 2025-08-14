"""
Web scraping functions for Amazon and Flipkart
Separated to avoid circular imports
"""

import requests
from bs4 import BeautifulSoup
import random
import re
import time
from datetime import datetime
from urllib.parse import quote_plus
import logging
from fake_useragent import UserAgent

logger = logging.getLogger(__name__)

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

def scrape_amazon_search(queries=None, max_deals_per_query=8):
    """Enhanced Amazon scraping with better selectors, supporting multiple queries"""
    if queries is None:
        queries = ["deals"]

    all_deals = []
    session = get_session()

    for query in queries:
        deals_for_query = []
        try:
            # Multiple Amazon search strategies
            search_urls = [
                f"https://www.amazon.in/s?k={quote_plus(query)}&ref=sr_pg_1",
                f"https://www.amazon.in/s?k={quote_plus(query)}&i=electronics&ref=sr_nr_n_1"
            ]

            for search_url in search_urls:
                if len(deals_for_query) >= max_deals_per_query:
                    break

                logger.info(f"Scraping Amazon: {search_url}")
            
            # Set Amazon-specific cookies
            session.cookies.update({
                'skin': 'noskin',
                'i18n-prefs': 'INR',
                'lc-acbin': 'en_IN'
            })
            
            response = make_request_with_retry(session, search_url)
            
            if not response:
                logger.error("Failed to get Amazon response")
                continue
                
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Multiple selector strategies for Amazon
            product_selectors = [
                '[data-component-type="s-search-result"]',
                '.s-result-item[data-asin]',
                '[data-asin]:not([data-asin=""])',
                '.sg-col-inner .s-widget-container',
                '.s-search-result'
            ]
            
            products = []
            for selector in product_selectors:
                products = soup.select(selector)
                if products:
                    logger.info(f"Found {len(products)} products with selector: {selector}")
                    break
            
            if not products:
                logger.warning("No products found on Amazon")
                continue
            
            for product in products[:max_deals_per_query]:
                if len(deals_for_query) >= max_deals_per_query:
                    break
                
                try:
                    # Extract ASIN
                    asin = product.get('data-asin', '')
                    
                    # Extract title with multiple strategies
                    title = ""
                    title_selectors = [
                        'h2 a span',
                        'h2 span',
                        '[data-cy="title-recipe-title"]',
                        '.a-size-medium span',
                        '.s-size-mini span',
                        '.a-text-normal',
                        'a[title]'
                    ]
                    
                    for selector in title_selectors:
                        elements = product.select(selector)
                        for elem in elements:
                            candidate_title = ""
                            if elem.get('title'):
                                candidate_title = clean_text(elem['title'])
                            else:
                                candidate_title = clean_text(elem.get_text())
                            
                            if candidate_title and len(candidate_title) > 10:
                                title = candidate_title
                                break
                        if title:
                            break
                    
                    # Extract price with multiple strategies
                    price = "Check price"
                    price_selectors = [
                        '.a-price .a-offscreen',
                        '.a-price-whole',
                        '.a-price-range .a-offscreen',
                        '.a-color-price',
                        '[data-a-color="price"]'
                    ]
                    
                    for selector in price_selectors:
                        price_elem = product.select_one(selector)
                        if price_elem:
                            price_text = price_elem.get_text()
                            if price_text and any(c.isdigit() for c in price_text):
                                price = extract_price(price_text)
                                if price != "Check price":
                                    break
                    
                    # Extract discount/badge info
                    discount = "Deal"
                    discount_selectors = [
                        '.a-badge-text',
                        '.a-color-success',
                        '.a-text-bold .a-color-success',
                        '[data-a-color="success"]'
                    ]
                    
                    for selector in discount_selectors:
                        disc_elem = product.select_one(selector)
                        if disc_elem:
                            disc_text = clean_text(disc_elem.get_text())
                            if disc_text and len(disc_text) < 30:
                                discount = disc_text
                                break
                    
                    # Create product URL
                    product_url = ""
                    if asin:
                        product_url = f"https://www.amazon.in/dp/{asin}"
                    else:
                        # Try to find product link
                        link_elem = product.select_one('h2 a, a[href*="/dp/"], a[href*="/gp/product/"]')
                        if link_elem and link_elem.get('href'):
                            href = link_elem['href']
                            if href.startswith('/'):
                                product_url = f"https://www.amazon.in{href}"
                            else:
                                product_url = href
                    
                    # Validate and add deal
                    if title and len(title) > 10 and product_url:
                        # Clean up title
                        if len(title) > 100:
                            title = title[:97] + "..."
                        
                        deal = {
                            'title': title,
                            'price': price,
                            'discount': discount,
                            'platform': 'Amazon',
                            'url': product_url,
                            'image_url': ''
                        }
                        
                        # Extract product image
                        image_url = ""
                        image_selectors = [
                            '.s-image',
                            'img[data-src]',
                            '.a-dynamic-image',
                            'img.s-image',
                            '.rush-component img',
                            '[data-component-type="s-product-image"] img'
                        ]
                        
                        for selector in image_selectors:
                            img_elem = product.select_one(selector)
                            if img_elem:
                                # Try different image source attributes
                                img_src = img_elem.get('src') or img_elem.get('data-src') or img_elem.get('data-a-dynamic-image')
                                if img_src:
                                    # Clean and validate image URL
                                    if img_src.startswith('//'):
                                        img_src = 'https:' + img_src
                                    elif img_src.startswith('/'):
                                        img_src = 'https://www.amazon.in' + img_src
                                    
                                    # Ensure it's a valid image URL
                                    if any(ext in img_src.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp', '.gif']):
                                        image_url = img_src
                                        break
                        
                        deal['image_url'] = image_url
                        deals_for_query.append(deal)
                        logger.info(f"✅ Added Amazon deal: {title[:50]}... - {price}")
                
                except Exception as e:
                    logger.error(f"Error parsing Amazon product: {e}")
                    continue
            
            # Add delay between different search URLs - reduced
            if search_urls.index(search_url) < len(search_urls) - 1:
                time.sleep(random.uniform(1, 2))
        
        except Exception as e:
            logger.error(f"Error scraping Amazon for query '{query}': {e}")

        all_deals.extend(deals_for_query)

    return all_deals

def scrape_flipkart_search(queries=None, max_deals_per_query=6):
    """Enhanced Flipkart scraping, supporting multiple queries"""
    if queries is None:
        queries = ["mobile"]

    all_deals = []
    session = get_session()

    for query in queries:
        deals_for_query = []
        try:
            search_url = f"https://www.flipkart.com/search?q={quote_plus(query)}"
            logger.info(f"Scraping Flipkart: {search_url}")
        
            response = make_request_with_retry(session, search_url)
            
            if not response:
                logger.error("Failed to get Flipkart response")
                continue
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Multiple selector strategies for Flipkart
            product_selectors = [
                '._1AtVbE',
                '._13oc-S',
                '._3pLy-c.row',
                '._1fQZEK',
                '[data-id]',
                '._2kHMtA'
            ]
            
            products = []
            for selector in product_selectors:
                products = soup.select(selector)
                if len(products) > 2:  # Need meaningful number of products
                    logger.info(f"Found {len(products)} products with selector: {selector}")
                    break
            
            if not products:
                logger.warning("No products found on Flipkart")
                continue
            
            for product in products[:max_deals_per_query]:
                if len(deals_for_query) >= max_deals_per_query:
                    break
                
                try:
                    # Extract title
                    title = ""
                    title_selectors = [
                        '._4rR01T',
                        '.s1Q9rs',
                        '._3wU53n',
                        '._2WkVRV',
                        '.IRpwTa',
                        'a[title]',
                        '._2mylT6'
                    ]
                    
                    for selector in title_selectors:
                        elements = product.select(selector)
                        for elem in elements:
                            candidate_title = ""
                            if elem.get('title'):
                                candidate_title = clean_text(elem['title'])
                            else:
                                candidate_title = clean_text(elem.get_text())
                            
                            if candidate_title and len(candidate_title) > 10:
                                title = candidate_title
                                break
                        if title:
                            break
                    
                    # Extract price with enhanced selectors
                    price = "Check price"
                    price_selectors = [
                        '._30jeq3._1_WHN1',  # Main price class
                        '._1_WHN1',           # Alternative price class
                        '._30jeq3',           # Generic price class
                        '._3I9_wc',           # Another price variant
                        '.KzDlHZ',            # Price class variant
                        '._25b264',           # New price class
                        '._1vC4OE',           # Updated price class
                        '.Nx9bqj',            # Another price selector
                        '._2rQ-NK',            # Price variant
                        '[data-testid="price"]', # Test attribute
                        '.Nx9bqj.CxhGGd',     # Combined price class
                    ]
                    
                    for selector in price_selectors:
                        price_elem = product.select_one(selector)
                        if price_elem:
                            price_text = price_elem.get_text().strip()
                            if price_text and any(c.isdigit() for c in price_text):
                                price = extract_price(price_text)
                                if price != "Check price":
                                    break
                    
                    # If no price found, try to find it in any element with rupee symbol
                    if price == "Check price":
                        all_text_elements = product.find_all(string=re.compile(r'₹\s*\d+'))
                        for text in all_text_elements:
                            if text and any(c.isdigit() for c in text):
                                price = extract_price(text)
                                if price != "Check price":
                                    break
                    
                    # Extract discount with enhanced selectors and percentage calculation
                    discount = "Deal"
                    discount_selectors = [
                        '._3Ay6Sb',           # Main discount class
                        '._2Tpdn3',           # Alternative discount class
                        '.VGWI6T',            # Discount variant
                        '._3LWZlK',           # Another discount class
                        '.UkUFwK',            # New discount selector
                        '._1uv9cb',           # Percentage discount
                        '._16Jk6d',           # Deal badge
                        '.zV_nla',            # Discount percentage
                        '._2ZdXDB',           # Discount text
                        '[class*="discount"]', # Any class with 'discount'
                    ]
                    
                    # First try to find percentage discount
                    for selector in discount_selectors:
                        disc_elem = product.select_one(selector)
                        if disc_elem:
                            disc_text = clean_text(disc_elem.get_text())
                            if disc_text and len(disc_text) < 30:
                                # Check if it contains percentage
                                if '%' in disc_text and any(c.isdigit() for c in disc_text):
                                    discount = disc_text
                                    break
                                elif 'off' in disc_text.lower() and any(c.isdigit() for c in disc_text):
                                    discount = disc_text
                                    break
                                elif not discount or discount == "Deal":
                                    discount = disc_text
                    
                    # If no specific discount found, try to calculate from prices
                    if discount == "Deal" and price != "Check price":
                        # Look for original/struck price
                        orig_price_selectors = [
                            '._3I9_wc._2p6lqe',   # Original price (struck)
                            '._3auQ3N._1POkHa',   # Struck price variant
                            '.yRaY8j._1POkHa',    # Another struck price
                            '._2p6lqe',           # Generic struck price
                        ]
                        
                        for orig_selector in orig_price_selectors:
                            orig_elem = product.select_one(orig_selector)
                            if orig_elem:
                                orig_price_text = orig_elem.get_text().strip()
                                if orig_price_text and any(c.isdigit() for c in orig_price_text):
                                    try:
                                        # Extract numbers from prices
                                        current_price_num = int(re.sub(r'[^\d]', '', price))
                                        orig_price_num = int(re.sub(r'[^\d]', '', orig_price_text))
                                        
                                        if orig_price_num > current_price_num:
                                            discount_percent = round(((orig_price_num - current_price_num) / orig_price_num) * 100)
                                            discount = f"{discount_percent}% off"
                                            break
                                    except:
                                        continue
                    
                    # Extract product URL
                    product_url = ""
                    link_selectors = [
                        'a[href*="/p/"]',
                        'a._1fQZEK',
                        'a._2rpwqI',
                        'a[href*="/product/"]'
                    ]
                    
                    for selector in link_selectors:
                        link_elem = product.select_one(selector)
                        if link_elem and link_elem.get('href'):
                            href = link_elem['href']
                            if href.startswith('/'):
                                product_url = f"https://www.flipkart.com{href}"
                            else:
                                product_url = href
                            break
                    
                    # Validate and add deal
                    if title and len(title) > 10 and product_url:
                        if len(title) > 100:
                            title = title[:97] + "..."
                        
                        deal = {
                            'title': title,
                            'price': price,
                            'discount': discount,
                            'platform': 'Flipkart',
                            'url': product_url,
                            'image_url': ''
                        }
                        
                        # Extract product image
                        image_url = ""
                        image_selectors = [
                            '._396cs4 img',
                            '._2r_T1I img',
                            '._1efS5D img',
                            'img._2r_T1I',
                            'img._396cs4',
                            '.CXW8mj img',
                            'img[src*="rukmini"]',
                            'img[src*="flipkart"]'
                        ]
                        
                        for selector in image_selectors:
                            img_elem = product.select_one(selector)
                            if img_elem:
                                # Try different image source attributes
                                img_src = img_elem.get('src') or img_elem.get('data-src') or img_elem.get('data-original')
                                if img_src:
                                    # Clean and validate image URL
                                    if img_src.startswith('//'):
                                        img_src = 'https:' + img_src
                                    elif img_src.startswith('/'):
                                        img_src = 'https://www.flipkart.com' + img_src
                                    
                                    # Ensure it's a valid image URL
                                    if any(ext in img_src.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp', '.gif']):
                                        image_url = img_src
                                        break
                        
                        deal['image_url'] = image_url
                        deals_for_query.append(deal)
                        logger.info(f"✅ Added Flipkart deal: {title[:50]}... - {price}")
            
                except Exception as e:
                    logger.error(f"Error parsing Flipkart product: {e}")
        
        except Exception as e:
            logger.error(f"Error scraping Flipkart for query '{query}': {str(e)}")
            continue

        all_deals.extend(deals_for_query)

    return all_deals
