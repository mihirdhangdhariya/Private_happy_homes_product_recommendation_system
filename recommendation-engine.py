# Recommendation Engine for Happy Homes Product System
import logging
from typing import List, Dict, Any, Tuple
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc

from app.models.product import Product
from app.services.social_media_scraper import SocialMediaScraper
from app.services.ecommerce_scraper import EcommerceScraper
from app.services.trend_analyzer import TrendAnalyzer
from app.utils.database import get_db_session

logger = logging.getLogger(__name__)

class RecommendationEngine:
    """Core recommendation engine for Happy Homes product recommendations"""
    
    def __init__(self):
        self.social_scraper = SocialMediaScraper()
        self.ecommerce_scraper = EcommerceScraper()
        self.trend_analyzer = TrendAnalyzer()
        
        # Scoring weights from config
        self.weights = {
            'social_media': 0.4,
            'google_trends': 0.3,
            'ecommerce': 0.2,
            'festive': 0.1
        }
        
        # Categories to focus on
        self.target_categories = [
            'soft toys', 'home and kitchen', 'toys', 
            'gift and novelty', 'stationery', 'passionate products'
        ]
        
        # Price range for recommendations
        self.price_range = (300, 500)
        
        # Festive calendar
        self.festive_calendar = {
            'navratri': {'months': [9, 10], 'products': ['glowing dadiya', 'portable fan', 'silver jewelry']},
            'diwali': {'months': [10, 11], 'products': ['lights', 'decorations', 'gift items']},
            'christmas': {'months': [12], 'products': ['secret santa gifts', 'decorations', 'toys']},
            'holi': {'months': [3], 'products': ['colors', 'water guns', 'festive items']},
            'durga_puja': {'months': [9, 10], 'products': ['decorations', 'traditional items']},
            'eid': {'months': [4, 5], 'products': ['gift items', 'traditional wear', 'sweets']}
        }
    
    def generate_trending_recommendations(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Generate trending product recommendations"""
        try:
            logger.info("Generating trending product recommendations")
            
            # Get trending products from social media
            social_trends = self.social_scraper.get_trending_products()
            
            # Get e-commerce trending products
            ecommerce_trends = self.ecommerce_scraper.get_trending_products()
            
            # Get Google Trends data
            google_trends = self.trend_analyzer.get_google_trends()
            
            # Combine and score all recommendations
            all_recommendations = []
            
            # Process social media trends
            for trend in social_trends:
                score = self._calculate_recommendation_score(trend)
                if score >= 70:  # Threshold from config
                    recommendation = self._create_recommendation(trend, 'social_media', score)
                    all_recommendations.append(recommendation)
            
            # Process e-commerce trends
            for trend in ecommerce_trends:
                score = self._calculate_recommendation_score(trend)
                if score >= 70:
                    recommendation = self._create_recommendation(trend, 'ecommerce', score)
                    all_recommendations.append(recommendation)
            
            # Sort by score and return top recommendations
            all_recommendations.sort(key=lambda x: x['score'], reverse=True)
            
            return all_recommendations[:limit]
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {str(e)}")
            return []
    
    def generate_festive_recommendations(self, upcoming_days: int = 30) -> List[Dict[str, Any]]:
        """Generate festive product recommendations for upcoming festivals"""
        try:
            current_month = datetime.now().month
            festive_recommendations = []
            
            # Check for upcoming festivals
            for festival, details in self.festive_calendar.items():
                if current_month in details['months']:
                    logger.info(f"Generating recommendations for {festival}")
                    
                    for product_keyword in details['products']:
                        # Search for products related to this festival
                        social_data = self.social_scraper.search_festive_content(product_keyword, festival)
                        
                        if social_data:
                            score = self._calculate_festive_score(social_data, festival)
                            if score >= 60:  # Lower threshold for festive items
                                recommendation = self._create_festive_recommendation(
                                    social_data, festival, score
                                )
                                festive_recommendations.append(recommendation)
            
            return sorted(festive_recommendations, key=lambda x: x['score'], reverse=True)
            
        except Exception as e:
            logger.error(f"Error generating festive recommendations: {str(e)}")
            return []
    
    def identify_underperformers(self, threshold: float = 2500.0) -> List[Dict[str, Any]]:
        """Identify products that are underperforming and should be phased out"""
        try:
            with get_db_session() as db:
                # Query products with low weekly sales
                underperformers = db.query(Product).filter(
                    and_(
                        Product.is_active == True,
                        Product.weekly_sales < threshold,
                        Product.stock_quantity > 0  # Only products we still have in stock
                    )
                ).all()
                
                underperformer_data = []
                for product in underperformers:
                    # Mark as underperformer
                    product.mark_as_underperformer(threshold)
                    
                    # Get replacement suggestions
                    replacements = self._find_replacement_products(product)
                    
                    underperformer_data.append({
                        'product': product.to_dict(),
                        'weekly_sales': float(product.weekly_sales),
                        'stock_quantity': product.stock_quantity,
                        'days_in_stock': self._calculate_days_in_stock(product),
                        'replacement_suggestions': replacements,
                        'phase_out_urgency': self._calculate_phase_out_urgency(product)
                    })
                
                db.commit()
                return underperformer_data
                
        except Exception as e:
            logger.error(f"Error identifying underperformers: {str(e)}")
            return []
    
    def get_success_analysis(self, product_id: int) -> Dict[str, Any]:
        """Analyze why a product is successful"""
        try:
            with get_db_session() as db:
                product = db.query(Product).filter(Product.id == product_id).first()
                
                if not product:
                    return {'error': 'Product not found'}
                
                # Generate success reasoning
                product.generate_success_reasoning()
                
                analysis = {
                    'product': product.to_dict(),
                    'success_factors': {
                        'sales_performance': {
                            'weekly_sales': float(product.weekly_sales or 0),
                            'monthly_sales': float(product.monthly_sales or 0),
                            'growth_trend': self._calculate_sales_trend(product)
                        },
                        'social_media_impact': {
                            'total_views': product.social_metrics.get('total_engagement', 0) if product.social_metrics else 0,
                            'viral_score': product.social_metrics.get('viral_score', 0) if product.social_metrics else 0,
                            'platform_breakdown': self._get_platform_breakdown(product)
                        },
                        'price_positioning': {
                            'current_price': float(product.price),
                            'price_range_fit': self._check_price_range_fit(product),
                            'competitor_comparison': self._get_competitor_price_comparison(product)
                        },
                        'seasonal_factors': {
                            'is_festive': product.is_festive,
                            'relevant_festivals': product.festival_relevance.get('festivals', []) if product.festival_relevance else [],
                            'seasonal_demand': self._calculate_seasonal_demand(product)
                        }
                    },
                    'recommendation_score': product.recommendation_score,
                    'success_reasoning': product.success_reasoning
                }
                
                return analysis
                
        except Exception as e:
            logger.error(f"Error analyzing product success: {str(e)}")
            return {'error': str(e)}
    
    def get_daily_insights(self) -> Dict[str, Any]:
        """Generate daily insights for the dashboard"""
        try:
            with get_db_session() as db:
                # Top 5 products to reorder
                reorder_products = db.query(Product).filter(
                    and_(
                        Product.is_active == True,
                        Product.stock_quantity <= Product.min_stock_threshold,
                        Product.weekly_sales > 1000  # Only reorder if selling well
                    )
                ).order_by(desc(Product.weekly_sales)).limit(5).all()
                
                # Trending categories this month
                trending_categories = self._get_trending_categories()
                
                # Urgent stock alerts
                stock_alerts = db.query(Product).filter(
                    and_(
                        Product.is_active == True,
                        Product.stock_quantity <= 5  # Critical stock level
                    )
                ).all()
                
                # Festive opportunities
                festive_opportunities = self._get_festive_opportunities()
                
                insights = {
                    'date': datetime.now().isoformat(),
                    'reorder_suggestions': [
                        {
                            'product': product.to_dict(),
                            'urgency': 'high' if product.stock_quantity <= 2 else 'medium',
                            'suggested_quantity': self._calculate_reorder_quantity(product)
                        }
                        for product in reorder_products
                    ],
                    'trending_categories': trending_categories,
                    'stock_alerts': [
                        {
                            'product': product.to_dict(),
                            'days_until_stockout': self._calculate_days_until_stockout(product)
                        }
                        for product in stock_alerts
                    ],
                    'festive_opportunities': festive_opportunities,
                    'summary': {
                        'total_active_products': db.query(Product).filter(Product.is_active == True).count(),
                        'low_stock_count': len(stock_alerts),
                        'trending_products_count': db.query(Product).filter(Product.is_trending == True).count(),
                        'underperformers_count': db.query(Product).filter(Product.is_underperformer == True).count()
                    }
                }
                
                return insights
                
        except Exception as e:
            logger.error(f"Error generating daily insights: {str(e)}")
            return {'error': str(e)}
    
    def _calculate_recommendation_score(self, trend_data: Dict[str, Any]) -> float:
        """Calculate recommendation score based on multiple factors"""
        try:
            score = 0.0
            
            # Social media score (40%)
            social_score = 0
            if 'views' in trend_data:
                # Normalize views to 0-10 scale
                views = trend_data.get('views', 0)
                social_score = min(views / 100000, 10)  # 100k views = max score
            
            # Google Trends score (30%)
            trends_score = trend_data.get('google_trends_score', 0)
            
            # E-commerce score (20%)
            ecommerce_score = 0
            if 'ecommerce_rank' in trend_data:
                # Lower rank = higher score
                rank = trend_data.get('ecommerce_rank', 1000)
                ecommerce_score = max(0, 10 - (rank / 100))
            
            # Festive relevance score (10%)
            festive_score = 10 if trend_data.get('is_festive', False) else 0
            
            # Price range bonus
            price = trend_data.get('price', 0)
            price_bonus = 1.2 if self.price_range[0] <= price <= self.price_range[1] else 1.0
            
            # Calculate weighted score
            score = (
                social_score * self.weights['social_media'] +
                trends_score * self.weights['google_trends'] +
                ecommerce_score * self.weights['ecommerce'] +
                festive_score * self.weights['festive']
            ) * 10 * price_bonus  # Scale to 100
            
            return min(score, 100)  # Cap at 100
            
        except Exception as e:
            logger.error(f"Error calculating score: {str(e)}")
            return 0.0
    
    def _create_recommendation(self, trend_data: Dict[str, Any], source: str, score: float) -> Dict[str, Any]:
        """Create a formatted recommendation"""
        return {
            'name': trend_data.get('name', 'Unknown Product'),
            'category': trend_data.get('category', 'general'),
            'price': trend_data.get('price', 0),
            'sourcing_link': trend_data.get('sourcing_link', ''),
            'score': round(score, 2),
            'source': source,
            'reasoning': self._generate_reasoning(trend_data, source),
            'social_metrics': trend_data.get('social_metrics', {}),
            'estimated_weekly_sales': self._estimate_weekly_sales(trend_data),
            'confidence_level': self._calculate_confidence_level(score),
            'urgency': self._calculate_urgency(trend_data),
            'first_mover_advantage': trend_data.get('first_mover', False)
        }
    
    def _generate_reasoning(self, trend_data: Dict[str, Any], source: str) -> str:
        """Generate reasoning for recommendation"""
        reasons = []
        
        if source == 'social_media':
            views = trend_data.get('views', 0)
            if views > 1000000:
                reasons.append(f"Viral content with {views:,} views")
            elif views > 100000:
                reasons.append(f"High engagement with {views:,} views")
        
        if source == 'ecommerce':
            rank = trend_data.get('ecommerce_rank')
            if rank and rank <= 50:
                reasons.append(f"Top {rank} trending on e-commerce platforms")
        
        price = trend_data.get('price', 0)
        if self.price_range[0] <= price <= self.price_range[1]:
            reasons.append(f"Optimal price point ₹{price}")
        
        if trend_data.get('is_festive'):
            reasons.append("Seasonal/festive demand")
        
        if trend_data.get('first_mover'):
            reasons.append("First-mover opportunity in India")
        
        return "; ".join(reasons) if reasons else "General trending pattern"
    
    # Additional helper methods would continue here...
    
    def _calculate_days_until_stockout(self, product: Product) -> int:
        """Calculate estimated days until product goes out of stock"""
        if not product.weekly_sales or product.weekly_sales <= 0:
            return 999  # No sales data
        
        daily_sales = float(product.weekly_sales) / 7
        if daily_sales <= 0:
            return 999
        
        return int(product.stock_quantity / daily_sales)
    
    def _calculate_reorder_quantity(self, product: Product) -> int:
        """Calculate suggested reorder quantity"""
        # Base reorder on 2 weeks of sales + safety stock
        if product.weekly_sales and product.weekly_sales > 0:
            weekly_units = product.units_sold / 4 if product.units_sold else 10  # Estimate
            return int(weekly_units * 2 + 10)  # 2 weeks + safety stock
        return 20  # Default reorder quantity
    
    def _get_festive_opportunities(self) -> List[Dict[str, Any]]:
        """Get upcoming festive opportunities"""
        current_month = datetime.now().month
        opportunities = []
        
        for festival, details in self.festive_calendar.items():
            if current_month in details['months']:
                opportunities.append({
                    'festival': festival,
                    'products': details['products'],
                    'urgency': 'high' if current_month == details['months'][0] else 'medium'
                })
        
        return opportunities