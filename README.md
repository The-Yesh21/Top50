# SmartBuy Scout 🛒

A smart web application that automatically scrapes and displays the best deals from Amazon and Flipkart, helping users discover great offers before they expire.

## Features ✨

- **Real-time Deal Scraping**: Automatically fetches deals from Amazon and Flipkart
- **Beautiful UI**: Modern, responsive design with gradient backgrounds and smooth animations
- **Platform Separation**: Clear distinction between Amazon and Flipkart deals
- **Auto-refresh**: Deals automatically refresh every 5 minutes
- **Manual Refresh**: Users can manually refresh deals anytime
- **Search Ready**: Search functionality framework ready for future implementation
- **Mobile Responsive**: Works perfectly on all device sizes

## Screenshots 📱

The application features:
- Gradient background with modern card-based design
- Platform-specific badges (Amazon orange, Flipkart blue)
- Hover effects and smooth transitions
- Responsive grid layout for deals

## Installation 🚀

### Prerequisites
- Python 3.7 or higher
- pip package manager

### Setup Steps

1. **Clone or download the project**
   ```bash
   # If you have git installed
   git clone <repository-url>
   cd SmartBuy-Scout
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

4. **Open your browser**
   Navigate to `http://localhost:5000`

## Usage 💡

### Viewing Deals
- Deals are automatically displayed when you visit the homepage
- Amazon deals are shown in the first section
- Flipkart deals are shown in the second section
- Each deal card shows:
  - Product title
  - Price
  - Discount/offer
  - Platform badge
  - Direct link to the deal

### Refreshing Deals
- **Automatic**: Deals refresh every 5 minutes
- **Manual**: Click the "Refresh Deals" button at the bottom
- **API**: Use `/api/deals` endpoint for programmatic access

### Search Functionality
- Search box is ready for future implementation
- Currently shows placeholder message

## Technical Details 🔧

### Architecture
- **Backend**: Flask web framework
- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **Scraping**: BeautifulSoup4 with requests
- **Styling**: Custom CSS with Font Awesome icons

### Key Components
- `app.py`: Main Flask application with scraping logic
- `templates/index.html`: Beautiful, responsive frontend
- `requirements.txt`: Python dependencies

### Scraping Strategy
- Uses rotating user agents to avoid blocking
- Implements fallback sample data if scraping fails
- Respects website structure and CSS selectors
- Error handling for network issues

### API Endpoints
- `/`: Main homepage with deals
- `/api/deals`: JSON API for deals data
- `/search`: Search functionality (placeholder)

## Customization 🎨

### Adding New Platforms
1. Create a new scraping function in `app.py`
2. Add the platform to the main route
3. Update the HTML template with new sections

### Modifying Scraping Logic
- Update CSS selectors in scraping functions
- Adjust user agent rotation
- Modify error handling and fallback data

### Styling Changes
- Modify CSS in `templates/index.html`
- Update color schemes and gradients
- Adjust responsive breakpoints

## Troubleshooting 🔍

### Common Issues

**Deals not loading:**
- Check internet connection
- Verify website structure hasn't changed
- Check console for error messages

**Scraping blocked:**
- The app includes fallback sample data
- Try refreshing the page
- Check if websites have updated their anti-bot measures

**Port already in use:**
- Change port in `app.py` line: `app.run(port=5001)`
- Or kill existing process using port 5000

### Performance Tips
- Deals are cached and refresh every 5 minutes
- Use manual refresh sparingly
- Consider implementing Redis for better caching

## Future Enhancements 🚀

- [ ] Product search functionality
- [ ] Price tracking and alerts
- [ ] Email notifications for deals
- [ ] More e-commerce platforms
- [ ] Deal comparison features
- [ ] User accounts and favorites
- [ ] Mobile app version

## Legal Notice ⚖️

This application is for educational and personal use only. Please respect the terms of service of Amazon and Flipkart. The scraping is done responsibly with:
- Reasonable request intervals
- User agent rotation
- Respect for robots.txt
- Fallback data when scraping fails

## Contributing 🤝

Feel free to contribute by:
- Reporting bugs
- Suggesting new features
- Improving the UI/UX
- Adding new platforms
- Optimizing scraping logic

## License 📄

This project is open source and available under the MIT License.

---

**Happy Deal Hunting! 🎯**

*Built with ❤️ using Flask and modern web technologies*
