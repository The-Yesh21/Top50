# DealScout MongoDB Setup Guide

This guide will help you set up MongoDB Atlas (cloud database) to store and manage your deals efficiently.

## 🎯 Benefits

- **Fast Loading**: No more 1-minute countdowns! Deals load instantly from the database
- **Background Scraping**: Scraper runs automatically in the background
- **Data Persistence**: Deals are stored permanently and searchable
- **Admin Interface**: Manage your database through a web interface

## 📋 Prerequisites

1. Python environment with the required packages
2. MongoDB Atlas account (free tier available)
3. Internet connection

## 🚀 Step 1: Install Dependencies

Run this command in your project directory:

```bash
pip install -r requirements.txt
```

## ☁️ Step 2: Set Up MongoDB Atlas

### 2.1 Create MongoDB Atlas Account

1. Go to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)
2. Click "Try Free" and create an account
3. Choose the **FREE** tier (M0 Sandbox)
4. Select a cloud provider and region (AWS recommended)
5. Create your cluster (takes 1-3 minutes)

### 2.2 Create Database User

1. In Atlas dashboard, go to "Database Access"
2. Click "Add New Database User"
3. Choose "Password" authentication
4. Enter username and password (save these!)
5. Set database user privileges to "Read and write to any database"
6. Click "Add User"

### 2.3 Configure Network Access

1. Go to "Network Access"
2. Click "Add IP Address"
3. Choose "Allow Access from Anywhere" (0.0.0.0/0)
4. Click "Confirm"

### 2.4 Get Connection String

1. Go to "Clusters" and click "Connect"
2. Choose "Connect your application"
3. Select "Python" and version "3.6 or later"
4. Copy the connection string (it looks like this):
   ```
   mongodb+srv://username:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
   ```

## 🔧 Step 3: Configure Your Application

### 3.1 Update .env File

Open the `.env` file in your project and update:

```env
# MongoDB Configuration
MONGODB_URI=mongodb+srv://your_username:your_password@your_cluster.mongodb.net/
DATABASE_NAME=dealscout
COLLECTION_NAME=deals

# Flask Configuration
FLASK_ENV=development
SECRET_KEY=your_secret_key_here
```

**Important**: Replace the placeholders:
- `your_username` - Your MongoDB Atlas username
- `your_password` - Your MongoDB Atlas password  
- `your_cluster` - Your cluster name from Atlas

### 3.2 Example Configuration

```env
MONGODB_URI=mongodb+srv://dealuser:mypassword123@cluster0.abc123.mongodb.net/
DATABASE_NAME=dealscout
COLLECTION_NAME=deals
FLASK_ENV=development
SECRET_KEY=supersecretkey123
```

## 🏃‍♂️ Step 4: Run the Application

### 4.1 Start the Flask App

```bash
python app.py
```

### 4.2 Access the Application

- **Main Website**: http://localhost:5000
- **Admin Interface**: http://localhost:5000/admin

## 🎛️ Step 5: Using the Admin Interface

### 5.1 First Setup

1. Visit http://localhost:5000/admin
2. Click "Test DB Connection" to verify setup
3. Click "Scrape Now" to populate initial deals
4. Check statistics to see your data

### 5.2 Admin Features

- **Database Statistics**: View total deals, platform breakdown
- **Scraper Control**: Manually trigger scraping
- **Database Management**: Cleanup old deals, export data
- **Connection Testing**: Verify MongoDB connection

## 📊 Step 6: How It Works

### 6.1 New Flow

1. **Background Scraping**: App automatically scrapes deals every 30 minutes
2. **Database Storage**: Deals are stored in MongoDB with timestamps
3. **Instant Loading**: Website loads deals from database (no waiting!)
4. **Auto-Cleanup**: Old deals are automatically removed

### 6.2 API Endpoints

- `GET /api/deals` - Get deals from database
- `GET /api/scrape-and-store` - Manually trigger scraping
- `GET /api/stats` - Get database statistics
- `GET /api/cleanup?days=7` - Clean up old deals

## 🔍 Step 7: MongoDB Atlas Management

### 7.1 View Your Data

1. In Atlas dashboard, go to "Collections"
2. Click "Browse Collections"
3. You'll see your `dealscout` database with `deals` collection
4. Browse, search, and analyze your deals data

### 7.2 Database Structure

Each deal document contains:
```json
{
  "_id": "ObjectId",
  "title": "Product Title",
  "price": "₹1,999",
  "discount": "20% off",
  "platform": "Amazon",
  "url": "https://amazon.in/...",
  "timestamp": "2024-01-15T10:30:00Z",
  "date_added": "2024-01-15",
  "is_active": true
}
```

## 🛠️ Troubleshooting

### Common Issues

**1. Connection Error**
- Check your MongoDB URI in `.env`
- Ensure network access is configured (0.0.0.0/0)
- Verify database user credentials

**2. No Deals Loading**
- Visit `/admin` and click "Scrape Now"
- Check if scraper service is running
- Look at application logs for errors

**3. Slow Loading**
- Ensure MongoDB connection is working
- Check if background scraper is active
- Visit `/api/stats` to see database status

### Getting Help

**Check Logs**
```bash
python app.py
# Look for MongoDB connection messages
```

**Test Connection**
```bash
python -c "from database import init_database; db = init_database(); print('✅ Connected!' if db else '❌ Failed!')"
```

**Admin Interface Logs**
Visit http://localhost:5000/admin and check the Activity Log section

## 🎉 Success!

Once set up, you'll have:

✅ **Instant page loading** (no more 1-minute waits!)  
✅ **Background deal collection** (runs automatically)  
✅ **Persistent data storage** (deals saved in cloud)  
✅ **Admin management interface** (control everything)  
✅ **Searchable deal history** (find deals easily)  
✅ **Automatic cleanup** (removes old deals)

Your DealScout application is now powered by MongoDB Atlas! 🚀

---

## 📚 Additional Resources

- [MongoDB Atlas Documentation](https://docs.atlas.mongodb.com/)
- [PyMongo Tutorial](https://pymongo.readthedocs.io/en/stable/tutorial.html)
- [Flask Documentation](https://flask.palletsprojects.com/)

## 🆘 Support

If you encounter issues:
1. Check the admin interface logs
2. Verify your `.env` configuration
3. Test the MongoDB connection
4. Review the application logs

Happy deal hunting! 🎯
