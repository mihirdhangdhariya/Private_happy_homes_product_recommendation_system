-- PostgreSQL Database Initialization Script for Happy Homes System

-- Create database (run this as postgres superuser)
-- CREATE DATABASE happy_homes_db;
-- CREATE USER happy_homes WITH ENCRYPTED PASSWORD 'your_secure_password';
-- GRANT ALL PRIVILEGES ON DATABASE happy_homes_db TO happy_homes;

-- Connect to happy_homes_db and run the following:

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create stores table
CREATE TABLE stores (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    location VARCHAR(200) NOT NULL,
    address TEXT,
    phone VARCHAR(15),
    email VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create users table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    role VARCHAR(20) DEFAULT 'user',
    store_id INTEGER REFERENCES stores(id),
    is_active BOOLEAN DEFAULT TRUE,
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create products table
CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    cost_price DECIMAL(10, 2),
    description TEXT,
    sourcing_link VARCHAR(500),
    supplier_name VARCHAR(200),
    supplier_contact VARCHAR(100),
    store_id INTEGER NOT NULL REFERENCES stores(id),
    stock_quantity INTEGER DEFAULT 0,
    min_stock_threshold INTEGER DEFAULT 10,
    weekly_sales DECIMAL(10, 2) DEFAULT 0.0,
    monthly_sales DECIMAL(10, 2) DEFAULT 0.0,
    total_sales DECIMAL(10, 2) DEFAULT 0.0,
    units_sold INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    is_trending BOOLEAN DEFAULT FALSE,
    is_festive BOOLEAN DEFAULT FALSE,
    is_underperformer BOOLEAN DEFAULT FALSE,
    social_metrics JSONB DEFAULT '{}',
    ecommerce_metrics JSONB DEFAULT '{}',
    recommendation_score REAL DEFAULT 0.0,
    success_reasoning TEXT,
    festival_relevance JSONB DEFAULT '{}',
    image_urls JSONB DEFAULT '[]',
    video_urls JSONB DEFAULT '[]',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_restocked_at TIMESTAMP
);

-- Create sales table
CREATE TABLE sales (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    store_id INTEGER NOT NULL REFERENCES stores(id),
    quantity INTEGER NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    discount_amount DECIMAL(10, 2) DEFAULT 0.0,
    customer_id VARCHAR(50),
    payment_method VARCHAR(20),
    sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create inventory_transactions table
CREATE TABLE inventory_transactions (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    store_id INTEGER NOT NULL REFERENCES stores(id),
    transaction_type VARCHAR(20) NOT NULL, -- 'in', 'out', 'adjustment'
    quantity INTEGER NOT NULL,
    unit_cost DECIMAL(10, 2),
    reference_id VARCHAR(100), -- Could be sale_id, purchase_order_id, etc.
    notes TEXT,
    created_by INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create recommendations table
CREATE TABLE recommendations (
    id SERIAL PRIMARY KEY,
    product_name VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    estimated_price DECIMAL(10, 2),
    sourcing_link VARCHAR(500),
    recommendation_score REAL NOT NULL,
    source VARCHAR(50) NOT NULL, -- 'social_media', 'ecommerce', 'trend_analysis'
    reasoning TEXT,
    social_metrics JSONB DEFAULT '{}',
    ecommerce_metrics JSONB DEFAULT '{}',
    is_festive BOOLEAN DEFAULT FALSE,
    festival_relevance JSONB DEFAULT '{}',
    first_mover_advantage BOOLEAN DEFAULT FALSE,
    confidence_level VARCHAR(20),
    urgency VARCHAR(20),
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'approved', 'rejected', 'added'
    reviewed_by INTEGER REFERENCES users(id),
    reviewed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create daily_insights table
CREATE TABLE daily_insights (
    id SERIAL PRIMARY KEY,
    date DATE NOT NULL,
    store_id INTEGER REFERENCES stores(id),
    total_active_products INTEGER,
    low_stock_count INTEGER,
    trending_products_count INTEGER,
    underperformers_count INTEGER,
    total_sales DECIMAL(12, 2),
    avg_recommendation_score REAL,
    top_categories JSONB,
    insights_data JSONB, -- Store the full insights JSON
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better performance
CREATE INDEX idx_products_category ON products(category);
CREATE INDEX idx_products_store_id ON products(store_id);
CREATE INDEX idx_products_is_active ON products(is_active);
CREATE INDEX idx_products_is_trending ON products(is_trending);
CREATE INDEX idx_products_is_festive ON products(is_festive);
CREATE INDEX idx_products_recommendation_score ON products(recommendation_score);
CREATE INDEX idx_products_weekly_sales ON products(weekly_sales);
CREATE INDEX idx_products_stock_quantity ON products(stock_quantity);

CREATE INDEX idx_sales_product_id ON sales(product_id);
CREATE INDEX idx_sales_store_id ON sales(store_id);
CREATE INDEX idx_sales_sale_date ON sales(sale_date);

CREATE INDEX idx_inventory_transactions_product_id ON inventory_transactions(product_id);
CREATE INDEX idx_inventory_transactions_store_id ON inventory_transactions(store_id);
CREATE INDEX idx_inventory_transactions_created_at ON inventory_transactions(created_at);

CREATE INDEX idx_recommendations_score ON recommendations(recommendation_score);
CREATE INDEX idx_recommendations_status ON recommendations(status);
CREATE INDEX idx_recommendations_created_at ON recommendations(created_at);

CREATE INDEX idx_daily_insights_date ON daily_insights(date);
CREATE INDEX idx_daily_insights_store_id ON daily_insights(store_id);

-- Create triggers for updated_at timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_stores_updated_at BEFORE UPDATE ON stores
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_products_updated_at BEFORE UPDATE ON products
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Create function to automatically update product sales totals
CREATE OR REPLACE FUNCTION update_product_sales()
RETURNS TRIGGER AS $$
BEGIN
    -- Update the product's sales totals
    UPDATE products 
    SET 
        total_sales = total_sales + NEW.total_amount,
        units_sold = units_sold + NEW.quantity,
        weekly_sales = (
            SELECT COALESCE(SUM(total_amount), 0)
            FROM sales 
            WHERE product_id = NEW.product_id 
            AND sale_date >= CURRENT_DATE - INTERVAL '7 days'
        ),
        monthly_sales = (
            SELECT COALESCE(SUM(total_amount), 0)
            FROM sales 
            WHERE product_id = NEW.product_id 
            AND sale_date >= CURRENT_DATE - INTERVAL '30 days'
        )
    WHERE id = NEW.product_id;
    
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER trigger_update_product_sales
    AFTER INSERT ON sales
    FOR EACH ROW EXECUTE FUNCTION update_product_sales();

-- Create function to automatically update stock on sales
CREATE OR REPLACE FUNCTION update_stock_on_sale()
RETURNS TRIGGER AS $$
BEGIN
    -- Decrease stock quantity
    UPDATE products 
    SET stock_quantity = stock_quantity - NEW.quantity
    WHERE id = NEW.product_id;
    
    -- Insert inventory transaction
    INSERT INTO inventory_transactions (
        product_id, store_id, transaction_type, quantity, reference_id, created_at
    ) VALUES (
        NEW.product_id, NEW.store_id, 'out', NEW.quantity, 
        'sale_' || NEW.id, NEW.sale_date
    );
    
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER trigger_update_stock_on_sale
    AFTER INSERT ON sales
    FOR EACH ROW EXECUTE FUNCTION update_stock_on_sale();

-- Create views for common queries
CREATE VIEW product_performance_view AS
SELECT 
    p.id,
    p.name,
    p.category,
    p.price,
    p.stock_quantity,
    p.weekly_sales,
    p.monthly_sales,
    p.total_sales,
    p.units_sold,
    p.recommendation_score,
    p.is_trending,
    p.is_festive,
    p.is_underperformer,
    s.name as store_name,
    CASE 
        WHEN p.stock_quantity <= p.min_stock_threshold THEN 'low'
        WHEN p.stock_quantity = 0 THEN 'out'
        ELSE 'normal'
    END as stock_status,
    CASE 
        WHEN p.weekly_sales < 2500 THEN TRUE
        ELSE FALSE
    END as needs_review
FROM products p
JOIN stores s ON p.store_id = s.id
WHERE p.is_active = TRUE;

CREATE VIEW daily_sales_summary AS
SELECT 
    DATE(sale_date) as sale_date,
    store_id,
    COUNT(*) as transaction_count,
    SUM(quantity) as total_units_sold,
    SUM(total_amount) as total_revenue,
    AVG(total_amount) as avg_transaction_value
FROM sales
GROUP BY DATE(sale_date), store_id
ORDER BY sale_date DESC;

CREATE VIEW trending_products_view AS
SELECT 
    p.*,
    s.name as store_name,
    COALESCE(p.social_metrics->>'total_engagement', '0')::INTEGER as total_engagement,
    COALESCE(p.social_metrics->>'viral_score', '0')::REAL as viral_score
FROM products p
JOIN stores s ON p.store_id = s.id
WHERE p.is_active = TRUE 
AND (p.is_trending = TRUE OR p.recommendation_score >= 70)
ORDER BY p.recommendation_score DESC, p.weekly_sales DESC;