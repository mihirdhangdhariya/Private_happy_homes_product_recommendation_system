# Products API Routes for Happy Homes System
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import and_, or_, desc, asc
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
import logging

from app import db, cache
from app.models.product import Product
from app.services.recommendation_engine import RecommendationEngine
from app.utils.helpers import validate_json, paginate_query

# Create blueprint
products_bp = Blueprint('products', __name__)

# Initialize recommendation engine
recommendation_engine = RecommendationEngine()

logger = logging.getLogger(__name__)

@products_bp.route('/', methods=['GET'])
@jwt_required()
@cache.cached(timeout=300, query_string=True)  # Cache for 5 minutes
def get_products():
    """Get all products with filtering and pagination"""
    try:
        # Get query parameters
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        category = request.args.get('category')
        store_id = request.args.get('store_id', type=int)
        is_trending = request.args.get('is_trending', type=bool)
        is_festive = request.args.get('is_festive', type=bool)
        is_underperformer = request.args.get('is_underperformer', type=bool)
        min_price = request.args.get('min_price', type=float)
        max_price = request.args.get('max_price', type=float)
        search = request.args.get('search', '').strip()
        sort_by = request.args.get('sort_by', 'created_at')
        sort_order = request.args.get('sort_order', 'desc')
        
        # Build query
        query = Product.query.filter(Product.is_active == True)
        
        # Apply filters
        if category:
            query = query.filter(Product.category == category)
        
        if store_id:
            query = query.filter(Product.store_id == store_id)
        
        if is_trending is not None:
            query = query.filter(Product.is_trending == is_trending)
        
        if is_festive is not None:
            query = query.filter(Product.is_festive == is_festive)
        
        if is_underperformer is not None:
            query = query.filter(Product.is_underperformer == is_underperformer)
        
        if min_price is not None:
            query = query.filter(Product.price >= min_price)
        
        if max_price is not None:
            query = query.filter(Product.price <= max_price)
        
        if search:
            search_filter = f"%{search}%"
            query = query.filter(
                or_(
                    Product.name.ilike(search_filter),
                    Product.description.ilike(search_filter),
                    Product.category.ilike(search_filter)
                )
            )
        
        # Apply sorting
        if hasattr(Product, sort_by):
            sort_column = getattr(Product, sort_by)
            if sort_order.lower() == 'desc':
                query = query.order_by(desc(sort_column))
            else:
                query = query.order_by(asc(sort_column))
        
        # Paginate results
        pagination = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        products = [product.to_dict() for product in pagination.items]
        
        return jsonify({
            'products': products,
            'pagination': {
                'page': page,
                'pages': pagination.pages,
                'per_page': per_page,
                'total': pagination.total,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting products: {str(e)}")
        return jsonify({'error': 'Failed to fetch products'}), 500

@products_bp.route('/<int:product_id>', methods=['GET'])
@jwt_required()
@cache.cached(timeout=300)
def get_product(product_id):
    """Get a specific product by ID"""
    try:
        product = Product.query.get_or_404(product_id)
        
        # Get success analysis
        success_analysis = recommendation_engine.get_success_analysis(product_id)
        
        return jsonify({
            'product': product.to_dict(),
            'success_analysis': success_analysis
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting product {product_id}: {str(e)}")
        return jsonify({'error': 'Failed to fetch product'}), 500

@products_bp.route('/', methods=['POST'])
@jwt_required()
def create_product():
    """Create a new product"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'category', 'price']
        if not validate_json(data, required_fields):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Create new product
        product = Product(
            name=data['name'],
            category=data['category'],
            price=data['price'],
            cost_price=data.get('cost_price'),
            description=data.get('description'),
            sourcing_link=data.get('sourcing_link'),
            supplier_name=data.get('supplier_name'),
            supplier_contact=data.get('supplier_contact'),
            store_id=data.get('store_id', 1),
            stock_quantity=data.get('stock_quantity', 0),
            min_stock_threshold=data.get('min_stock_threshold', 10),
            is_festive=data.get('is_festive', False),
            festival_relevance=data.get('festival_relevance', {}),
            image_urls=data.get('image_urls', []),
            video_urls=data.get('video_urls', [])
        )
        
        # Calculate initial recommendation score
        product.calculate_recommendation_score()
        
        db.session.add(product)
        db.session.commit()
        
        # Clear cache
        cache.clear()
        
        logger.info(f"Created new product: {product.name}")
        
        return jsonify({
            'message': 'Product created successfully',
            'product': product.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating product: {str(e)}")
        return jsonify({'error': 'Failed to create product'}), 500

@products_bp.route('/<int:product_id>', methods=['PUT'])
@jwt_required()
def update_product(product_id):
    """Update an existing product"""
    try:
        product = Product.query.get_or_404(product_id)
        data = request.get_json()
        
        # Update fields
        updateable_fields = [
            'name', 'category', 'price', 'cost_price', 'description',
            'sourcing_link', 'supplier_name', 'supplier_contact',
            'stock_quantity', 'min_stock_threshold', 'is_active',
            'is_trending', 'is_festive', 'festival_relevance',
            'image_urls', 'video_urls'
        ]
        
        for field in updateable_fields:
            if field in data:
                setattr(product, field, data[field])
        
        # Recalculate recommendation score
        product.calculate_recommendation_score()
        
        # Update timestamp
        product.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        # Clear cache
        cache.clear()
        
        logger.info(f"Updated product: {product.name}")
        
        return jsonify({
            'message': 'Product updated successfully',
            'product': product.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating product {product_id}: {str(e)}")
        return jsonify({'error': 'Failed to update product'}), 500

@products_bp.route('/<int:product_id>', methods=['DELETE'])
@jwt_required()
def delete_product(product_id):
    """Soft delete a product (mark as inactive)"""
    try:
        product = Product.query.get_or_404(product_id)
        
        # Soft delete - mark as inactive
        product.is_active = False
        product.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        # Clear cache
        cache.clear()
        
        logger.info(f"Deleted product: {product.name}")
        
        return jsonify({'message': 'Product deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting product {product_id}: {str(e)}")
        return jsonify({'error': 'Failed to delete product'}), 500

@products_bp.route('/recommendations', methods=['GET'])
@jwt_required()
@cache.cached(timeout=600)  # Cache for 10 minutes
def get_recommendations():
    """Get product recommendations"""
    try:
        limit = request.args.get('limit', 10, type=int)
        rec_type = request.args.get('type', 'trending')  # trending, festive, global
        
        if rec_type == 'trending':
            recommendations = recommendation_engine.generate_trending_recommendations(limit)
        elif rec_type == 'festive':
            recommendations = recommendation_engine.generate_festive_recommendations()
        else:
            recommendations = recommendation_engine.generate_trending_recommendations(limit)
        
        return jsonify({
            'recommendations': recommendations,
            'type': rec_type,
            'generated_at': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting recommendations: {str(e)}")
        return jsonify({'error': 'Failed to fetch recommendations'}), 500

@products_bp.route('/underperformers', methods=['GET'])
@jwt_required()
@cache.cached(timeout=1800)  # Cache for 30 minutes
def get_underperformers():
    """Get underperforming products"""
    try:
        threshold = request.args.get('threshold', 2500.0, type=float)
        
        underperformers = recommendation_engine.identify_underperformers(threshold)
        
        return jsonify({
            'underperformers': underperformers,
            'threshold': threshold,
            'generated_at': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting underperformers: {str(e)}")
        return jsonify({'error': 'Failed to fetch underperformers'}), 500

@products_bp.route('/categories', methods=['GET'])
@jwt_required()
@cache.cached(timeout=3600)  # Cache for 1 hour
def get_categories():
    """Get all product categories with counts"""
    try:
        categories = db.session.query(
            Product.category,
            db.func.count(Product.id).label('count'),
            db.func.avg(Product.weekly_sales).label('avg_weekly_sales'),
            db.func.sum(Product.stock_quantity).label('total_stock')
        ).filter(
            Product.is_active == True
        ).group_by(
            Product.category
        ).all()
        
        category_data = [
            {
                'category': cat.category,
                'product_count': cat.count,
                'avg_weekly_sales': float(cat.avg_weekly_sales or 0),
                'total_stock': cat.total_stock or 0
            }
            for cat in categories
        ]
        
        return jsonify({
            'categories': category_data,
            'total_categories': len(category_data)
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting categories: {str(e)}")
        return jsonify({'error': 'Failed to fetch categories'}), 500

@products_bp.route('/<int:product_id>/update-stock', methods=['POST'])
@jwt_required()
def update_stock(product_id):
    """Update product stock"""
    try:
        product = Product.query.get_or_404(product_id)
        data = request.get_json()
        
        quantity = data.get('quantity', 0)
        operation = data.get('operation', 'add')  # 'add' or 'subtract'
        
        if operation not in ['add', 'subtract']:
            return jsonify({'error': 'Invalid operation'}), 400
        
        old_stock = product.stock_quantity
        product.update_stock(quantity, operation)
        
        db.session.commit()
        
        # Clear cache
        cache.clear()
        
        # Emit real-time update
        from app import emit_inventory_update
        emit_inventory_update(product_id, {
            'old_stock': old_stock,
            'new_stock': product.stock_quantity,
            'operation': operation,
            'quantity': quantity
        })
        
        logger.info(f"Updated stock for {product.name}: {old_stock} -> {product.stock_quantity}")
        
        return jsonify({
            'message': 'Stock updated successfully',
            'old_stock': old_stock,
            'new_stock': product.stock_quantity,
            'product': product.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating stock for product {product_id}: {str(e)}")
        return jsonify({'error': 'Failed to update stock'}), 500

@products_bp.route('/<int:product_id>/social-metrics', methods=['POST'])
@jwt_required()
def update_social_metrics(product_id):
    """Update social media metrics for a product"""
    try:
        product = Product.query.get_or_404(product_id)
        data = request.get_json()
        
        platform = data.get('platform')  # instagram, youtube, tiktok, facebook
        metric_type = data.get('metric_type')  # views, likes, comments, shares
        value = data.get('value', 0)
        
        if not platform or not metric_type:
            return jsonify({'error': 'Platform and metric_type required'}), 400
        
        # Update social metrics
        product.add_social_metric(platform, metric_type, value)
        
        # Recalculate recommendation score
        product.calculate_recommendation_score()
        
        # Check if product is now trending
        if product.social_metrics.get('viral_score', 0) >= 8.0:
            product.is_trending = True
        
        db.session.commit()
        
        # Clear cache
        cache.clear()
        
        logger.info(f"Updated social metrics for {product.name}: {platform}_{metric_type}={value}")
        
        return jsonify({
            'message': 'Social metrics updated successfully',
            'product': product.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating social metrics for product {product_id}: {str(e)}")
        return jsonify({'error': 'Failed to update social metrics'}), 500