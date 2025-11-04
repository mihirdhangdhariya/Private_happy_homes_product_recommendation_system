# Happy Homes Product Recommendation System

A comprehensive, automated product recommendation system for Happy Homes gift shop that leverages social media trends, e-commerce data, and inventory management to drive revenue growth and maintain competitive advantage.

## 🎯 Project Overview

Happy Homes is a gift shop with stores in Goregaon West and Kandivali, with plans to scale to 50 stores. This system automates product discovery, trend analysis, and inventory management by integrating social media APIs, e-commerce platforms, and sales data to provide actionable recommendations.

### Key Features

- **Trending Product Discovery**: Automated scraping from Instagram, YouTube, TikTok, and e-commerce platforms
- **Real-time Inventory Management**: Live stock tracking with automated alerts and reorder suggestions
- **Festive Product Recommendations**: Calendar-based recommendations for Indian festivals
- **Underperformer Identification**: Automatic flagging of products below sales thresholds
- **Success Reasoning**: Detailed explanations for why products are performing well
- **First-Mover Advantage**: Identification of globally trending products not yet in Indian market

## 🏗️ System Architecture

### Backend Stack
- **Framework**: Flask (Python)
- **Database**: PostgreSQL with JSONB columns
- **Real-time**: Flask-SocketIO + Redis
- **Task Scheduling**: Apache Airflow
- **Caching**: Redis
- **Authentication**: JWT

### Frontend Stack
- **Framework**: React.js
- **UI Library**: Material-UI (MUI)
- **State Management**: React Query
- **Real-time**: Socket.IO client
- **Styling**: Tailwind CSS + MUI theming

### External Integrations
- **Social Media**: YouTube Data API, Instagram Graph API, TikTok API
- **E-commerce**: Amazon.in, Flipkart scraping
- **Trends**: Google Trends API
- **Sourcing**: Alibaba integration

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Node.js 18+ (for local frontend development)
- Python 3.9+ (for local backend development)
- PostgreSQL 13+ (if not using Docker)

### Environment Setup

1. **Clone the repository**
```bash
git clone https://github.com/your-repo/happy-homes-system.git
cd happy-homes-system
```

2. **Set up environment variables**
```bash
# Copy environment template
cp .env.example .env

# Edit .env with your API keys and configuration
nano .env
```

Required environment variables:
```env
# Database
DATABASE_URL=postgresql://happy_homes:password@localhost/happy_homes_db

# Security
SECRET_KEY=your-super-secure-secret-key
JWT_SECRET_KEY=your-jwt-secret-key

# Social Media APIs
YOUTUBE_API_KEY=your-youtube-api-key
INSTAGRAM_ACCESS_TOKEN=your-instagram-token
FACEBOOK_APP_ID=your-facebook-app-id
FACEBOOK_APP_SECRET=your-facebook-app-secret

# Other APIs
GOOGLE_TRENDS_API_KEY=your-google-trends-key

# Redis
REDIS_URL=redis://localhost:6379/0
```

### Docker Deployment (Recommended)

1. **Start all services**
```bash
docker-compose up -d
```

2. **Initialize the database**
```bash
docker-compose exec backend python -c "
from app import create_app, db
app = create_app()
with app.app_context():
    db.create_all()
    print('Database initialized!')
"
```

3. **Create admin user**
```bash
docker-compose exec backend python -c "
from app import create_app, db
from app.models.user import User
app = create_app()
with app.app_context():
    admin = User(username='admin', email='admin@happyhomes.com', role='admin')
    admin.set_password('admin123')
    db.session.add(admin)
    db.session.commit()
    print('Admin user created!')
"
```

4. **Access the applications**
- Frontend: http://localhost:3000
- Backend API: http://localhost:5000
- Airflow: http://localhost:8080 (admin/admin)

### Local Development

1. **Backend setup**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Set up database
createdb happy_homes_db
psql happy_homes_db < database/init.sql

# Run Flask app
python run.py
```

2. **Frontend setup**
```bash
cd frontend
npm install
npm start
```

3. **Airflow setup**
```bash
# Initialize Airflow
export AIRFLOW_HOME=~/airflow
airflow db init
airflow users create --username admin --password admin --firstname Admin --lastname User --role Admin --email admin@example.com

# Start scheduler and webserver
airflow scheduler &
airflow webserver --port 8080
```

## 📊 Key Components

### 1. Product Recommendation Engine
- **Scoring Algorithm**: Weighted combination of social media engagement (40%), Google Trends (30%), e-commerce rank (20%), and festive relevance (10%)
- **Threshold**: Products scoring >70/100 are recommended
- **Sources**: YouTube, Instagram, TikTok, Amazon.in, Flipkart

### 2. Inventory Management
- **Real-time Tracking**: Live stock levels across stores
- **Automated Alerts**: Low stock and stock-out warnings
- **Reorder Suggestions**: Based on sales velocity and lead times
- **Multi-store Support**: Scalable to 50+ stores

### 3. Social Media Integration
- **YouTube**: Trending product videos, view counts, engagement
- **Instagram**: Hashtag monitoring, post engagement, viral content
- **TikTok**: Global trends not yet in India (first-mover advantage)

### 4. Festive Calendar
- **Automated Detection**: Calendar-based festive product identification
- **Priority Festivals**: Navratri, Diwali, Christmas, Holi, Eid
- **Product Mapping**: Category-specific festive recommendations

## 🔄 Daily Automation

The system runs automated tasks via Airflow DAGs:

1. **Social Media Scraping** (Every 6 hours)
   - YouTube trending videos
   - Instagram hashtag monitoring
   - TikTok viral content tracking

2. **E-commerce Data Collection** (Every 12 hours)
   - Amazon.in best sellers
   - Flipkart trending products
   - Competitor price monitoring

3. **Recommendation Generation** (Daily at midnight)
   - Score calculation
   - Trend analysis
   - Festive recommendations

4. **Performance Analysis** (Daily at 6 AM)
   - Underperformer identification
   - Success reasoning generation
   - Daily insights compilation

## 📱 Dashboard Features

### Main Dashboard
- **Daily Insights**: Top 5 reorder suggestions, trending categories
- **Real-time Alerts**: Stock levels, urgent actions needed
- **Performance Metrics**: Sales trends, recommendation success rates
- **Festive Opportunities**: Upcoming festival recommendations

### Inventory Management
- **Live Stock Tracking**: Real-time quantities across stores
- **Smart Alerts**: Predictive stock-out warnings
- **Bulk Operations**: Multi-product stock updates
- **Supplier Integration**: Direct sourcing links

### Analytics & Reports
- **Sales Performance**: Product and category trends
- **Social Media Impact**: Correlation between viral content and sales
- **Recommendation Success**: Tracking adopted recommendations
- **Store Comparison**: Multi-location performance analysis

## 🎯 Business Impact

### Expected Benefits
- **Revenue Growth**: 20-50% increase through trending product identification
- **Time Savings**: Automated research eliminates manual product discovery
- **First-Mover Advantage**: Early adoption of global trends in Indian market
- **Inventory Optimization**: Reduced dead stock, improved turnover

### Success Metrics
- **Recommendation Accuracy**: >70% of recommended products achieve target sales
- **Inventory Turnover**: 25% improvement in stock rotation
- **Festive Sales**: ₹1-2L additional revenue during peak seasons (Christmas, Diwali)
- **Operational Efficiency**: 80% reduction in manual research time

## 🔧 Configuration

### Recommendation Engine Settings
```python
# Scoring weights (configurable in config.py)
SOCIAL_MEDIA_WEIGHT = 0.4
GOOGLE_TRENDS_WEIGHT = 0.3
ECOMMERCE_WEIGHT = 0.2
FESTIVE_WEIGHT = 0.1

# Thresholds
RECOMMENDATION_SCORE_THRESHOLD = 70
UNDERPERFORMER_THRESHOLD = 2500  # Weekly sales in INR
LOW_STOCK_THRESHOLD = 10
```

### API Rate Limits
- **YouTube**: 10,000 requests/day
- **Instagram**: 200 requests/hour
- **E-commerce Scraping**: 2-second delays between requests

## 🚀 Scaling & Deployment

### Multi-Store Scaling
- Database partitioning by store_id
- Store-specific dashboards
- Regional inventory management
- Centralized recommendation engine

### Production Deployment
```bash
# Production deployment with SSL
docker-compose --profile production up -d

# Enable HTTPS with Let's Encrypt
certbot --nginx -d yourdomain.com
```

### Performance Optimization
- Redis caching for API responses
- Database query optimization
- CDN for static assets
- Horizontal scaling with load balancers

## 🔒 Security & Compliance

- **Authentication**: JWT-based auth with role management
- **Data Privacy**: GDPR-compliant data handling
- **API Security**: Rate limiting, input validation
- **Database Security**: Encrypted connections, parameterized queries

## 📈 Monitoring & Maintenance

### Health Checks
- API endpoint monitoring
- Database performance metrics
- External API status tracking
- Real-time error reporting

### Backup Strategy
- Daily database backups
- Configuration backup
- Log rotation and archival
- Disaster recovery procedures

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

This project is proprietary to Happy Homes / Forever Zenify Private Limited.

## 📞 Support

For technical support or business inquiries:
- **Email**: tech@happyhomes.com
- **Documentation**: [Internal Wiki](link-to-wiki)
- **Issue Tracker**: GitHub Issues

---

**Happy Homes Product Recommendation System** - Transforming gift retail through intelligent automation and data-driven insights.