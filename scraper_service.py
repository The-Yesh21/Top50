"""
Background scraper service for continuous deal collection
"""
import time
import schedule
import logging
from datetime import datetime
import threading
from database import get_database
from scrapers import scrape_amazon_search, scrape_flipkart_search

logger = logging.getLogger(__name__)

class ScraperService:
    def __init__(self):
        self.db = get_database()
        self.is_running = False
        self.last_scrape_time = None
        
    def scrape_and_store_deals(self):
        """Scrape deals from both platforms and store in MongoDB"""
        if not self.db:
            logger.error("❌ Database not connected")
            return
        
        logger.info("🚀 Starting scheduled scraping...")
        
        try:
            # Search terms for comprehensive scraping
            search_terms = [
                'smartphone deals',
                'electronics sale', 
                'headphones bluetooth',
                'laptop deals',
                'fashion deals',
                'mobile phone',
                'wireless earbuds',
                'smart watch',
                'tablets',
                'camera deals',
                'home appliances',
                'fitness tracker',
                'speakers bluetooth',
                'gaming accessories',
                'power bank'
            ]
            
            all_deals = []
            
            # Scrape Amazon - get 50+ deals
            logger.info("🛒 Scraping Amazon for 50+ deals...")
            amazon_deals = scrape_amazon_search(search_terms[:10], 5)  # 10 terms, 5 deals each = 50 deals
            all_deals.extend(amazon_deals)
            
            # Small delay between platforms
            time.sleep(2)
            
            # Scrape Flipkart - get 50+ deals  
            logger.info("🛍️ Scraping Flipkart for 50+ deals...")
            flipkart_deals = scrape_flipkart_search(search_terms[:10], 5)  # 10 terms, 5 deals each = 50 deals
            all_deals.extend(flipkart_deals)
            
            # Store in MongoDB
            if all_deals:
                inserted_count = self.db.insert_deals(all_deals)
                logger.info(f"✅ Scraping completed: {len(all_deals)} deals processed, {inserted_count} new deals added")
                
                # Cleanup old deals
                self.db.cleanup_old_deals(days_old=7)
            else:
                logger.warning("⚠️ No deals found during scraping")
            
            self.last_scrape_time = datetime.now()
            
        except Exception as e:
            logger.error(f"❌ Error during scraping: {e}")
    
    def start_background_scraping(self):
        """Start background scraping with scheduling"""
        if self.is_running:
            logger.info("⚠️ Scraper service already running")
            return
        
        self.is_running = True
        logger.info("🎯 Starting background scraper service...")
        
        # Schedule scraping every 30 minutes
        schedule.every(30).minutes.do(self.scrape_and_store_deals)
        
        # Also schedule daily cleanup
        schedule.every().day.at("02:00").do(lambda: self.db.cleanup_old_deals(days_old=7))
        
        # Initial scrape
        self.scrape_and_store_deals()
        
        # Run scheduler in background thread
        def run_scheduler():
            while self.is_running:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        
        scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
        scheduler_thread.start()
        
        logger.info("✅ Background scraper service started successfully")
    
    def stop_background_scraping(self):
        """Stop background scraping"""
        self.is_running = False
        schedule.clear()
        logger.info("🛑 Background scraper service stopped")
    
    def get_status(self):
        """Get scraper service status"""
        return {
            "is_running": self.is_running,
            "last_scrape_time": self.last_scrape_time.isoformat() if self.last_scrape_time else None,
            "scheduled_jobs": len(schedule.jobs)
        }

# Global scraper service instance
scraper_service = None

def get_scraper_service():
    """Get scraper service instance"""
    global scraper_service
    if scraper_service is None:
        scraper_service = ScraperService()
    return scraper_service

def start_scraper_service():
    """Initialize and start the scraper service"""
    service = get_scraper_service()
    service.start_background_scraping()
    return service

if __name__ == "__main__":
    # Run scraper service standalone
    logging.basicConfig(level=logging.INFO)
    service = start_scraper_service()
    
    try:
        print("🎯 Scraper service running... Press Ctrl+C to stop")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping scraper service...")
        service.stop_background_scraping()
        print("✅ Scraper service stopped")
