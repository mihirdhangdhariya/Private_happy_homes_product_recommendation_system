# Daily Trend Update DAG for Happy Homes System
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.providers.postgres.operators.postgres import PostgresOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
import logging
import sys
import os

# Add the project root to Python path
sys.path.append('/opt/airflow/dags/../..')

logger = logging.getLogger(__name__)

# Default arguments for the DAG
default_args = {
    'owner': 'happy-homes-team',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'catchup': False
}

# DAG definition
dag = DAG(
    'daily_trend_update',
    default_args=default_args,
    description='Daily update of product trends and recommendations',
    schedule_interval='@daily',  # Run daily at midnight
    max_active_runs=1,
    tags=['happy-homes', 'trends', 'recommendations'],
)

def update_social_media_trends(**context):
    """Update social media trends for all products"""
    try:
        from app.services.social_media_scraper import SocialMediaScraper
        from app.services.recommendation_engine import RecommendationEngine
        from app.models.product import Product
        from app.utils.database import get_db_session
        
        logger.info("Starting social media trends update")
        
        scraper = SocialMediaScraper()
        recommendation_engine = RecommendationEngine()
        
        # Get trending products from social media
        trending_products = scraper.get_trending_products()
        
        # Update existing products with new social metrics
        with get_db_session() as db:
            for trend in trending_products:
                # Try to find existing product by name (fuzzy matching could be added)
                existing_product = db.query(Product).filter(
                    Product.name.ilike(f"%{trend.get('name', '')}%")
                ).first()
                
                if existing_product:
                    # Update social metrics
                    if trend.get('social_metrics'):
                        for platform, value in trend['social_metrics'].items():
                            if '_' in platform:
                                platform_name, metric_type = platform.split('_', 1)
                                existing_product.add_social_metric(platform_name, metric_type, value)
                    
                    # Recalculate recommendation score
                    existing_product.calculate_recommendation_score()
                    
                    # Update trending status
                    if existing_product.recommendation_score >= 70:
                        existing_product.is_trending = True
                    
                    logger.info(f"Updated social metrics for {existing_product.name}")
            
            db.commit()
        
        logger.info(f"Updated social media trends for {len(trending_products)} products")
        return len(trending_products)
        
    except Exception as e:
        logger.error(f"Error updating social media trends: {str(e)}")
        raise

def update_ecommerce_trends(**context):
    """Update e-commerce trends and competitor data"""
    try:
        from app.services.ecommerce_scraper import EcommerceScraper
        from app.models.product import Product
        from app.utils.database import get_db_session
        
        logger.info("Starting e-commerce trends update")
        
        scraper = EcommerceScraper()
        
        # Get trending products from e-commerce platforms
        ecommerce_trends = scraper.get_trending_products()
        
        # Update competitor pricing and rankings
        with get_db_session() as db:
            active_products = db.query(Product).filter(Product.is_active == True).all()
            
            for product in active_products:
                try:
                    # Update competitor data for existing products
                    competitor_data = scraper.get_competitor_data(product.name, product.category)
                    
                    if competitor_data:
                        if not product.ecommerce_metrics:
                            product.ecommerce_metrics = {}
                        
                        product.ecommerce_metrics.update(competitor_data)
                        
                        # Recalculate recommendation score
                        product.calculate_recommendation_score()
                        
                        logger.info(f"Updated e-commerce data for {product.name}")
                
                except Exception as e:
                    logger.warning(f"Error updating e-commerce data for {product.name}: {str(e)}")
                    continue
            
            db.commit()
        
        logger.info(f"Updated e-commerce trends for {len(ecommerce_trends)} products")
        return len(ecommerce_trends)
        
    except Exception as e:
        logger.error(f"Error updating e-commerce trends: {str(e)}")
        raise

def identify_underperformers(**context):
    """Identify and flag underperforming products"""
    try:
        from app.services.recommendation_engine import RecommendationEngine
        from app.models.product import Product
        from app.utils.database import get_db_session
        
        logger.info("Starting underperformer identification")
        
        recommendation_engine = RecommendationEngine()
        threshold = 2500.0  # Weekly sales threshold
        
        with get_db_session() as db:
            # Get all active products
            active_products = db.query(Product).filter(Product.is_active == True).all()
            
            underperformers_count = 0
            for product in active_products:
                old_status = product.is_underperformer
                product.mark_as_underperformer(threshold)
                
                if product.is_underperformer and not old_status:
                    underperformers_count += 1
                    logger.info(f"Flagged {product.name} as underperformer (₹{product.weekly_sales}/week)")
            
            db.commit()
        
        logger.info(f"Identified {underperformers_count} new underperformers")
        return underperformers_count
        
    except Exception as e:
        logger.error(f"Error identifying underperformers: {str(e)}")
        raise

def update_festive_recommendations(**context):
    """Update festive product recommendations based on calendar"""
    try:
        from app.services.recommendation_engine import RecommendationEngine
        from app.models.product import Product
        from app.utils.database import get_db_session
        
        logger.info("Starting festive recommendations update")
        
        recommendation_engine = RecommendationEngine()
        
        # Get festive recommendations for upcoming festivals
        festive_recommendations = recommendation_engine.generate_festive_recommendations()
        
        # Update festive status for existing products
        with get_db_session() as db:
            current_month = datetime.now().month
            
            # Reset festive status for all products
            db.query(Product).update({'is_festive': False})
            
            # Set festive status based on current month and festival calendar
            for festival, details in recommendation_engine.festive_calendar.items():
                if current_month in details['months']:
                    for product_keyword in details['products']:
                        products = db.query(Product).filter(
                            Product.name.ilike(f"%{product_keyword}%")
                        ).all()
                        
                        for product in products:
                            product.is_festive = True
                            if not product.festival_relevance:
                                product.festival_relevance = {}
                            if 'festivals' not in product.festival_relevance:
                                product.festival_relevance['festivals'] = []
                            if festival not in product.festival_relevance['festivals']:
                                product.festival_relevance['festivals'].append(festival)
                            
                            # Recalculate score with festive boost
                            product.calculate_recommendation_score()
            
            db.commit()
        
        logger.info(f"Updated festive recommendations: {len(festive_recommendations)} items")
        return len(festive_recommendations)
        
    except Exception as e:
        logger.error(f"Error updating festive recommendations: {str(e)}")
        raise

def generate_daily_insights(**context):
    """Generate daily insights for the dashboard"""
    try:
        from app.services.recommendation_engine import RecommendationEngine
        from app.utils.database import get_db_session
        import json
        
        logger.info("Generating daily insights")
        
        recommendation_engine = RecommendationEngine()
        
        # Generate insights
        insights = recommendation_engine.get_daily_insights()
        
        # Store insights in database or cache for dashboard
        # This could be stored in a separate insights table or Redis cache
        
        # Log key metrics
        summary = insights.get('summary', {})
        logger.info(f"Daily insights: {summary.get('total_active_products', 0)} active products, "
                   f"{summary.get('low_stock_count', 0)} low stock alerts, "
                   f"{summary.get('trending_products_count', 0)} trending products")
        
        # You could also send this data to external systems like Slack, email, etc.
        
        return insights
        
    except Exception as e:
        logger.error(f"Error generating daily insights: {str(e)}")
        raise

def cleanup_old_data(**context):
    """Clean up old data and optimize database"""
    try:
        from app.utils.database import get_db_session
        
        logger.info("Starting data cleanup")
        
        with get_db_session() as db:
            # Clean up old inactive products (older than 6 months)
            cutoff_date = datetime.now() - timedelta(days=180)
            
            old_products = db.query(Product).filter(
                Product.is_active == False,
                Product.updated_at < cutoff_date
            ).count()
            
            if old_products > 0:
                db.query(Product).filter(
                    Product.is_active == False,
                    Product.updated_at < cutoff_date
                ).delete()
                
                db.commit()
                logger.info(f"Cleaned up {old_products} old inactive products")
            
            # You could add more cleanup tasks here
            
        return old_products
        
    except Exception as e:
        logger.error(f"Error during cleanup: {str(e)}")
        raise

# Define tasks
update_social_trends_task = PythonOperator(
    task_id='update_social_media_trends',
    python_callable=update_social_media_trends,
    dag=dag
)

update_ecommerce_trends_task = PythonOperator(
    task_id='update_ecommerce_trends',
    python_callable=update_ecommerce_trends,
    dag=dag
)

identify_underperformers_task = PythonOperator(
    task_id='identify_underperformers',
    python_callable=identify_underperformers,
    dag=dag
)

update_festive_task = PythonOperator(
    task_id='update_festive_recommendations',
    python_callable=update_festive_recommendations,
    dag=dag
)

generate_insights_task = PythonOperator(
    task_id='generate_daily_insights',
    python_callable=generate_daily_insights,
    dag=dag
)

cleanup_task = PythonOperator(
    task_id='cleanup_old_data',
    python_callable=cleanup_old_data,
    dag=dag
)

# Health check task
health_check_task = BashOperator(
    task_id='health_check',
    bash_command='echo "Daily trend update DAG completed successfully"',
    dag=dag
)

# Define task dependencies
# Parallel execution of trend updates
[update_social_trends_task, update_ecommerce_trends_task] >> identify_underperformers_task

# Festive updates run after underperformer identification
identify_underperformers_task >> update_festive_task

# Generate insights after all updates
update_festive_task >> generate_insights_task

# Cleanup runs after insights generation
generate_insights_task >> cleanup_task

# Health check runs last
cleanup_task >> health_check_task