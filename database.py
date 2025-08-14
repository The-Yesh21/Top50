"""
MongoDB database operations for DealScout
"""
import os
import logging
from datetime import datetime, timedelta
from pymongo import MongoClient, DESCENDING
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from bson.objectid import ObjectId
import certifi

logger = logging.getLogger(__name__)

class MongoDB:
    def __init__(self, connection_string, database_name, collection_name):
        self.connection_string = connection_string
        self.database_name = database_name
        self.collection_name = collection_name
        self.client = None
        self.db = None
        self.collection = None
        
    def connect(self):
        """Connect to MongoDB"""
        try:
            # Use certifi for SSL certificate verification
            self.client = MongoClient(
                self.connection_string,
                serverSelectionTimeoutMS=5000,  # 5 second timeout
                tlsCAFile=certifi.where()  # Use certifi certificates
            )
            
            # Test the connection
            self.client.admin.command('ping')
            self.db = self.client[self.database_name]
            self.collection = self.db[self.collection_name]
            
            # Create indexes for better performance
            self.create_indexes()
            
            logger.info(f"✅ Connected to MongoDB database: {self.database_name}")
            return True
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"❌ Failed to connect to MongoDB: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Unexpected error connecting to MongoDB: {e}")
            return False
    
    def create_indexes(self):
        """Create database indexes for better performance"""
        try:
            # Index on platform and timestamp
            self.collection.create_index([
                ("platform", 1),
                ("timestamp", DESCENDING)
            ])
            
            # Index on title for search
            self.collection.create_index("title")
            
            # Index on timestamp for cleanup
            self.collection.create_index("timestamp")
            
            # Unique index on title + platform to prevent duplicates
            self.collection.create_index([
                ("title", 1),
                ("platform", 1)
            ], unique=True)
            
            logger.info("📊 Database indexes created successfully")
            
        except Exception as e:
            logger.error(f"Failed to create indexes: {e}")
    
    def insert_deals(self, deals):
        """Insert deals into MongoDB with upsert to avoid duplicates"""
        if self.collection is None:
            logger.error("❌ Database not connected")
            return 0
        
        inserted_count = 0
        updated_count = 0
        
        for deal in deals:
            try:
                # Add timestamp
                deal_doc = {
                    **deal,
                    "timestamp": datetime.utcnow(),
                    "date_added": datetime.utcnow().strftime("%Y-%m-%d"),
                    "is_active": True
                }
                
                # Upsert based on title and platform
                result = self.collection.update_one(
                    {
                        "title": deal["title"],
                        "platform": deal["platform"]
                    },
                    {
                        "$set": deal_doc,
                        "$setOnInsert": {"first_seen": datetime.utcnow()}
                    },
                    upsert=True
                )
                
                if result.upserted_id:
                    inserted_count += 1
                elif result.modified_count > 0:
                    updated_count += 1
                    
            except Exception as e:
                logger.error(f"Error inserting deal: {e}")
                continue
        
        logger.info(f"📝 Inserted {inserted_count} new deals, updated {updated_count} existing deals")
        return inserted_count
    
    def get_recent_deals(self, limit=100, platform=None, hours_ago=24):
        """Get recent deals from MongoDB"""
        if self.collection is None:
            logger.error("❌ Database not connected")
            return []
        
        try:
            # Build query
            query = {
                "is_active": True,
                "timestamp": {
                    "$gte": datetime.utcnow() - timedelta(hours=hours_ago)
                }
            }
            
            if platform:
                query["platform"] = platform
            
            # Get deals sorted by timestamp (newest first)
            cursor = self.collection.find(query).sort("timestamp", DESCENDING).limit(limit)
            deals = list(cursor)
            
            # Convert ObjectId to string for JSON serialization
            for deal in deals:
                deal["_id"] = str(deal["_id"])
                # Format timestamp for display
                if "timestamp" in deal:
                    deal["timestamp_display"] = deal["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
            
            logger.info(f"📊 Retrieved {len(deals)} recent deals")
            return deals
            
        except Exception as e:
            logger.error(f"Error retrieving deals: {e}")
            return []
    
    def search_deals(self, query, limit=50):
        """Search deals by title"""
        if self.collection is None:
            logger.error("❌ Database not connected")
            return []
        
        try:
            # Create text search query
            search_query = {
                "$and": [
                    {"is_active": True},
                    {
                        "$or": [
                            {"title": {"$regex": query, "$options": "i"}},
                            {"platform": {"$regex": query, "$options": "i"}},
                            {"discount": {"$regex": query, "$options": "i"}}
                        ]
                    }
                ]
            }
            
            cursor = self.collection.find(search_query).sort("timestamp", DESCENDING).limit(limit)
            deals = list(cursor)
            
            # Convert ObjectId to string
            for deal in deals:
                deal["_id"] = str(deal["_id"])
                if "timestamp" in deal:
                    deal["timestamp_display"] = deal["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
            
            logger.info(f"🔍 Found {len(deals)} deals for search: {query}")
            return deals
            
        except Exception as e:
            logger.error(f"Error searching deals: {e}")
            return []
    
    def cleanup_old_deals(self, days_old=7):
        """Remove old deals to keep database clean"""
        if self.collection is None:
            logger.error("❌ Database not connected")
            return 0
        
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)
            
            result = self.collection.delete_many({
                "timestamp": {"$lt": cutoff_date},
                "is_active": True  # Only delete active deals
            })
            
            logger.info(f"🗑️ Cleaned up {result.deleted_count} old deals")
            return result.deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up old deals: {e}")
            return 0
    
    def deactivate_old_deals(self, days_old=7):
        """Mark old deals as inactive instead of deleting them"""
        if self.collection is None:
            logger.error("❌ Database not connected")
            return 0
        
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)
            
            result = self.collection.update_many(
                {
                    "timestamp": {"$lt": cutoff_date},
                    "is_active": True
                },
                {
                    "$set": {
                        "is_active": False,
                        "deactivated_at": datetime.utcnow()
                    }
                }
            )
            
            logger.info(f"🔄 Deactivated {result.modified_count} old deals")
            return result.modified_count
            
        except Exception as e:
            logger.error(f"Error deactivating old deals: {e}")
            return 0
    
    def get_stats(self):
        """Get database statistics"""
        if self.collection is None:
            return {}
        
        try:
            total_deals = self.collection.count_documents({"is_active": True})
            amazon_deals = self.collection.count_documents({"platform": "Amazon", "is_active": True})
            flipkart_deals = self.collection.count_documents({"platform": "Flipkart", "is_active": True})
            
            # Recent deals (last 24 hours)
            recent_cutoff = datetime.utcnow() - timedelta(hours=24)
            recent_deals = self.collection.count_documents({
                "is_active": True,
                "timestamp": {"$gte": recent_cutoff}
            })
            
            return {
                "total_deals": total_deals,
                "amazon_deals": amazon_deals,
                "flipkart_deals": flipkart_deals,
                "recent_deals_24h": recent_deals,
                "last_updated": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            }
            
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {}
    
    def close(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            logger.info("🔐 MongoDB connection closed")

# Global database instance
db = None

def init_database():
    """Initialize database connection"""
    global db
    
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        connection_string = os.getenv('MONGODB_URI')
        database_name = os.getenv('DATABASE_NAME', 'dealscout')
        collection_name = os.getenv('COLLECTION_NAME', 'deals')
        
        if not connection_string or connection_string == 'mongodb+srv://your_username:your_password@your_cluster.mongodb.net/':
            logger.error("❌ MongoDB connection string not configured in .env file")
            return None
        
        db = MongoDB(connection_string, database_name, collection_name)
        
        if db.connect():
            logger.info("🚀 Database initialized successfully")
            return db
        else:
            logger.error("❌ Failed to initialize database")
            return None
            
    except Exception as e:
        logger.error(f"❌ Error initializing database: {e}")
        return None

def get_database():
    """Get database instance"""
    global db
    if db is None:
        db = init_database()
    return db
