# Product Model for Happy Homes Recommendation System
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, DECIMAL, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime
import json

Base = declarative_base()

class Product(Base):
    """Product model for storing product information and attributes"""
    
    __tablename__ = 'products'
    
    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Basic Product Information
    name = Column(String(255), nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True)
    price = Column(DECIMAL(10, 2), nullable=False)
    cost_price = Column(DECIMAL(10, 2))  # Sourcing cost
    description = Column(Text)
    
    # Sourcing Information
    sourcing_link = Column(String(500))  # Alibaba or other sourcing platform link
    supplier_name = Column(String(200))
    supplier_contact = Column(String(100))
    
    # Store Information
    store_id = Column(Integer, nullable=False, default=1)  # 1=Goregaon, 2=Kandivali
    stock_quantity = Column(Integer, default=0)
    min_stock_threshold = Column(Integer, default=10)
    
    # Sales Performance
    weekly_sales = Column(DECIMAL(10, 2), default=0.0)
    monthly_sales = Column(DECIMAL(10, 2), default=0.0)
    total_sales = Column(DECIMAL(10, 2), default=0.0)
    units_sold = Column(Integer, default=0)
    
    # Product Status
    is_active = Column(Boolean, default=True)
    is_trending = Column(Boolean, default=False)
    is_festive = Column(Boolean, default=False)
    is_underperformer = Column(Boolean, default=False)
    
    # Social Media Metrics (JSONB for flexibility)
    social_metrics = Column(JSON, default=lambda: {
        'instagram_views': 0,
        'youtube_views': 0,
        'tiktok_views': 0,
        'facebook_engagement': 0,
        'total_engagement': 0,
        'viral_score': 0.0
    })
    
    # E-commerce Metrics
    ecommerce_metrics = Column(JSON, default=lambda: {
        'amazon_rank': None,
        'flipkart_rank': None,
        'amazon_reviews': 0,
        'flipkart_reviews': 0,
        'average_rating': 0.0,
        'competitor_price': 0.0
    })
    
    # Recommendation Score and Reasoning
    recommendation_score = Column(Float, default=0.0)
    success_reasoning = Column(Text)  # Why this product is performing well
    
    # Festival and Seasonal Information
    festival_relevance = Column(JSON, default=lambda: {
        'festivals': [],  # ['Navratri', 'Diwali', 'Christmas']
        'season': None,   # 'summer', 'winter', 'monsoon'
        'peak_months': []  # [10, 11, 12] for Oct-Dec
    })
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_restocked_at = Column(DateTime)
    
    # Product Images and Media
    image_urls = Column(JSON, default=lambda: [])
    video_urls = Column(JSON, default=lambda: [])
    
    def __repr__(self):
        return f'<Product {self.name} - ₹{self.price}>'
    
    def to_dict(self):
        """Convert product to dictionary for API responses"""
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'price': float(self.price) if self.price else 0.0,
            'cost_price': float(self.cost_price) if self.cost_price else 0.0,
            'description': self.description,
            'sourcing_link': self.sourcing_link,
            'supplier_name': self.supplier_name,
            'store_id': self.store_id,
            'stock_quantity': self.stock_quantity,
            'min_stock_threshold': self.min_stock_threshold,
            'weekly_sales': float(self.weekly_sales) if self.weekly_sales else 0.0,
            'monthly_sales': float(self.monthly_sales) if self.monthly_sales else 0.0,
            'total_sales': float(self.total_sales) if self.total_sales else 0.0,
            'units_sold': self.units_sold,
            'is_active': self.is_active,
            'is_trending': self.is_trending,
            'is_festive': self.is_festive,
            'is_underperformer': self.is_underperformer,
            'social_metrics': self.social_metrics or {},
            'ecommerce_metrics': self.ecommerce_metrics or {},
            'recommendation_score': self.recommendation_score,
            'success_reasoning': self.success_reasoning,
            'festival_relevance': self.festival_relevance or {},
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'last_restocked_at': self.last_restocked_at.isoformat() if self.last_restocked_at else None,
            'image_urls': self.image_urls or [],
            'video_urls': self.video_urls or []
        }
    
    def calculate_recommendation_score(self):
        """Calculate recommendation score based on multiple factors"""
        score = 0.0
        
        # Social Media Weight (40%)
        social_score = 0
        if self.social_metrics:
            instagram_score = min(self.social_metrics.get('instagram_views', 0) / 100000, 10)  # Max 10 points
            youtube_score = min(self.social_metrics.get('youtube_views', 0) / 100000, 10)
            tiktok_score = min(self.social_metrics.get('tiktok_views', 0) / 100000, 10)
            social_score = (instagram_score + youtube_score + tiktok_score) / 3
        
        # Sales Performance Weight (30%)
        sales_score = min(float(self.weekly_sales or 0) / 1000, 10)  # Max 10 points
        
        # E-commerce Metrics Weight (20%)
        ecommerce_score = 0
        if self.ecommerce_metrics:
            rating_score = (self.ecommerce_metrics.get('average_rating', 0) / 5) * 10
            ecommerce_score = rating_score
        
        # Festival/Seasonal Relevance Weight (10%)
        festive_score = 10 if self.is_festive else 0
        
        # Calculate weighted score
        score = (
            social_score * 0.4 +
            sales_score * 0.3 +
            ecommerce_score * 0.2 +
            festive_score * 0.1
        ) * 10  # Scale to 100
        
        self.recommendation_score = round(score, 2)
        return self.recommendation_score
    
    def update_stock(self, quantity_change, operation='subtract'):
        """Update stock quantity"""
        if operation == 'add':
            self.stock_quantity += quantity_change
            if quantity_change > 0:
                self.last_restocked_at = datetime.utcnow()
        elif operation == 'subtract':
            self.stock_quantity = max(0, self.stock_quantity - quantity_change)
    
    def is_low_stock(self):
        """Check if product is below minimum stock threshold"""
        return self.stock_quantity <= self.min_stock_threshold
    
    def is_out_of_stock(self):
        """Check if product is out of stock"""
        return self.stock_quantity <= 0
    
    def add_social_metric(self, platform, metric_type, value):
        """Add or update social media metrics"""
        if not self.social_metrics:
            self.social_metrics = {}
        
        key = f"{platform}_{metric_type}"
        self.social_metrics[key] = value
        
        # Calculate total engagement
        total_views = (
            self.social_metrics.get('instagram_views', 0) +
            self.social_metrics.get('youtube_views', 0) +
            self.social_metrics.get('tiktok_views', 0)
        )
        self.social_metrics['total_engagement'] = total_views
        
        # Update viral score
        if total_views > 1000000:  # 1M+ views
            self.social_metrics['viral_score'] = 10.0
        elif total_views > 500000:  # 500K+ views
            self.social_metrics['viral_score'] = 8.0
        elif total_views > 100000:  # 100K+ views
            self.social_metrics['viral_score'] = 6.0
        else:
            self.social_metrics['viral_score'] = total_views / 100000 * 6
    
    def mark_as_underperformer(self, threshold=2500):
        """Mark product as underperformer if weekly sales below threshold"""
        if float(self.weekly_sales or 0) < threshold:
            self.is_underperformer = True
        else:
            self.is_underperformer = False
    
    def generate_success_reasoning(self):
        """Generate reasoning for why product is successful"""
        reasons = []
        
        if self.weekly_sales and float(self.weekly_sales) > 5000:
            reasons.append(f"High weekly sales of ₹{self.weekly_sales}")
        
        if self.social_metrics:
            total_views = self.social_metrics.get('total_engagement', 0)
            if total_views > 500000:
                reasons.append(f"Viral content with {total_views:,} total views")
        
        if self.price and 300 <= float(self.price) <= 500:
            reasons.append(f"Optimal price point of ₹{self.price}")
        
        if self.is_festive:
            festivals = self.festival_relevance.get('festivals', [])
            if festivals:
                reasons.append(f"Festive demand for {', '.join(festivals)}")
        
        if self.ecommerce_metrics:
            rating = self.ecommerce_metrics.get('average_rating', 0)
            if rating >= 4.0:
                reasons.append(f"High customer rating of {rating}/5")
        
        self.success_reasoning = "; ".join(reasons) if reasons else "Standard performance"
        return self.success_reasoning