#!/usr/bin/env python3
"""
Test script to verify MongoDB setup for DealScout
Run this after setting up your .env file to test the connection
"""

import os
import sys
from dotenv import load_dotenv

def test_environment():
    """Test environment variables"""
    print("🔧 Testing environment setup...")
    
    # Load environment variables
    load_dotenv()
    
    mongodb_uri = os.getenv('MONGODB_URI')
    database_name = os.getenv('DATABASE_NAME', 'dealscout')
    collection_name = os.getenv('COLLECTION_NAME', 'deals')
    
    print(f"📊 Database Name: {database_name}")
    print(f"📦 Collection Name: {collection_name}")
    
    if not mongodb_uri or mongodb_uri == 'mongodb+srv://your_username:your_password@your_cluster.mongodb.net/':
        print("❌ MongoDB URI not configured!")
        print("📝 Please update your .env file with your MongoDB Atlas connection string")
        print("💡 Check MONGODB_SETUP.md for detailed instructions")
        return False
    
    print("✅ MongoDB URI is configured")
    return True

def test_mongodb_connection():
    """Test MongoDB connection"""
    print("\n🔌 Testing MongoDB connection...")
    
    try:
        from database import init_database
        db = init_database()
        
        if db:
            print("✅ Successfully connected to MongoDB!")
            
            # Test basic operations
            print("\n📊 Testing basic operations...")
            
            # Get stats
            stats = db.get_stats()
            print(f"📈 Database stats: {stats}")
            
            # Test inserting a sample deal
            sample_deal = {
                'title': 'Test Product - MongoDB Integration',
                'price': '₹999',
                'discount': 'Test Deal',
                'platform': 'Test',
                'url': 'https://example.com/test'
            }
            
            print("\n🧪 Inserting test deal...")
            inserted = db.insert_deals([sample_deal])
            print(f"✅ Inserted {inserted} test deal(s)")
            
            # Retrieve deals
            print("\n📥 Retrieving deals...")
            deals = db.get_recent_deals(limit=5)
            print(f"📊 Found {len(deals)} deals in database")
            
            for deal in deals[:3]:  # Show first 3
                print(f"  📦 {deal['title'][:50]}... - {deal['price']} ({deal['platform']})")
            
            print("\n✅ MongoDB setup is working correctly!")
            print("🎉 You can now run your DealScout application!")
            return True
            
        else:
            print("❌ Failed to connect to MongoDB")
            return False
            
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("💡 Make sure you've installed all dependencies: pip install -r requirements.txt")
        return False
    except Exception as e:
        print(f"❌ Connection error: {e}")
        print("💡 Check your MongoDB URI and network settings")
        return False

def test_scraper():
    """Test scraper functionality"""
    print("\n🤖 Testing scraper functionality...")
    
    try:
        from app import scrape_amazon_search
        
        print("🔍 Testing Amazon scraper with sample query...")
        sample_deals = scrape_amazon_search(['smartphone'], 2)
        
        if sample_deals:
            print(f"✅ Scraper working! Found {len(sample_deals)} deals")
            for deal in sample_deals[:2]:
                print(f"  📦 {deal['title'][:50]}... - {deal['price']}")
        else:
            print("⚠️ Scraper returned no deals (this might be normal due to anti-bot measures)")
            
    except Exception as e:
        print(f"⚠️ Scraper test error: {e}")
        print("💡 This is normal - the scraper will work better when running continuously")

def main():
    """Main test function"""
    print("🚀 DealScout MongoDB Setup Test")
    print("=" * 50)
    
    # Test environment
    if not test_environment():
        print("\n❌ Environment test failed!")
        print("📖 Please check MONGODB_SETUP.md for setup instructions")
        return False
    
    # Test MongoDB connection
    if not test_mongodb_connection():
        print("\n❌ MongoDB connection test failed!")
        print("📖 Please check MONGODB_SETUP.md for troubleshooting")
        return False
    
    # Test scraper (optional)
    test_scraper()
    
    print("\n" + "=" * 50)
    print("🎉 All tests completed!")
    print("🌐 Your DealScout application is ready to run!")
    print("🏃‍♂️ Run: python app.py")
    print("🎛️ Admin: http://localhost:5000/admin")
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n👋 Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
