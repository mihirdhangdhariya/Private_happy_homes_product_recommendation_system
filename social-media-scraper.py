# Social Media Scraper for Happy Homes System
import logging
import requests
import time
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json
import os
from googleapiclient.discovery import build
import facebook
import instaloader
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class SocialMediaPost:
    """Data class for social media post information"""
    platform: str
    post_id: str
    content: str
    views: int
    likes: int
    shares: int
    comments: int
    engagement_rate: float
    hashtags: List[str]
    created_at: datetime
    post_url: str

class SocialMediaScraper:
    """Scraper for collecting data from various social media platforms"""
    
    def __init__(self):
        # API credentials from environment variables
        self.youtube_api_key = os.getenv('YOUTUBE_API_KEY')
        self.instagram_access_token = os.getenv('INSTAGRAM_ACCESS_TOKEN')
        self.facebook_app_id = os.getenv('FACEBOOK_APP_ID')
        self.facebook_app_secret = os.getenv('FACEBOOK_APP_SECRET')
        
        # Initialize API clients
        self.youtube_client = None
        self.facebook_client = None
        self.instagram_loader = None
        
        self._initialize_clients()
        
        # Rate limiting
        self.request_delay = 2  # seconds between requests
        self.last_request_time = 0
    
    def _initialize_clients(self):
        """Initialize social media API clients"""
        try:
            # YouTube API client
            if self.youtube_api_key:
                self.youtube_client = build('youtube', 'v3', developerKey=self.youtube_api_key)
                logger.info("YouTube API client initialized")
            
            # Facebook API client
            if self.facebook_app_id and self.facebook_app_secret:
                access_token = f"{self.facebook_app_id}|{self.facebook_app_secret}"
                self.facebook_client = facebook.GraphAPI(access_token=access_token)
                logger.info("Facebook API client initialized")
            
            # Instagram loader (using instaloader for public data)
            self.instagram_loader = instaloader.Instaloader()
            logger.info("Instagram loader initialized")
            
        except Exception as e:
            logger.error(f"Error initializing social media clients: {str(e)}")
    
    def _rate_limit(self):
        """Implement rate limiting between requests"""
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time
        
        if time_since_last_request < self.request_delay:
            time.sleep(self.request_delay - time_since_last_request)
        
        self.last_request_time = time.time()
    
    def get_trending_products(self) -> List[Dict[str, Any]]:
        """Get trending products from all social media platforms"""
        try:
            all_trends = []
            
            # Get YouTube trends
            youtube_trends = self.get_youtube_trends()
            all_trends.extend(youtube_trends)
            
            # Get Instagram trends
            instagram_trends = self.get_instagram_trends()
            all_trends.extend(instagram_trends)
            
            # Get Facebook trends (if available)
            if self.facebook_client:
                facebook_trends = self.get_facebook_trends()
                all_trends.extend(facebook_trends)
            
            # Process and filter trends
            processed_trends = self._process_trends(all_trends)
            
            return processed_trends
            
        except Exception as e:
            logger.error(f"Error getting trending products: {str(e)}")
            return []
    
    def get_youtube_trends(self) -> List[Dict[str, Any]]:
        """Get trending products from YouTube"""
        try:
            if not self.youtube_client:
                logger.warning("YouTube client not available")
                return []
            
            trends = []
            
            # Search for trending product videos
            search_terms = [
                'trending products 2025',
                'viral products',
                'amazon must have',
                'gift ideas',
                'home decor trending',
                'kitchen gadgets viral'
            ]
            
            for search_term in search_terms:
                self._rate_limit()
                
                # Search for videos
                search_response = self.youtube_client.search().list(
                    q=search_term,
                    part='snippet',
                    type='video',
                    order='viewCount',
                    publishedAfter=(datetime.now() - timedelta(days=30)).isoformat() + 'Z',
                    maxResults=10,
                    regionCode='IN'  # Focus on India
                ).execute()
                
                for item in search_response.get('items', []):
                    # Get detailed video statistics
                    video_id = item['id']['videoId']
                    video_details = self._get_youtube_video_details(video_id)
                    
                    if video_details:
                        trend_data = self._extract_product_from_youtube(item, video_details)
                        if trend_data:
                            trends.append(trend_data)
            
            return trends
            
        except Exception as e:
            logger.error(f"Error getting YouTube trends: {str(e)}")
            return []
    
    def get_instagram_trends(self) -> List[Dict[str, Any]]:
        """Get trending products from Instagram"""
        try:
            trends = []
            
            # Hashtags to monitor for trending products
            trending_hashtags = [
                'trendingproducts',
                'viralproducts',
                'amazonfinds',
                'homedecor',
                'giftideas',
                'musthave2025',
                'trending',
                'viral'
            ]
            
            for hashtag in trending_hashtags:
                try:
                    self._rate_limit()
                    
                    # Get posts from hashtag
                    hashtag_posts = instaloader.Hashtag.from_name(
                        self.instagram_loader.context, hashtag
                    )
                    
                    # Get recent posts (last 7 days)
                    recent_posts = hashtag_posts.get_posts()
                    
                    count = 0
                    for post in recent_posts:
                        if count >= 20:  # Limit to avoid rate limiting
                            break
                        
                        # Check if post is recent (within last 7 days)
                        if post.date < datetime.now() - timedelta(days=7):
                            continue
                        
                        trend_data = self._extract_product_from_instagram(post)
                        if trend_data:
                            trends.append(trend_data)
                        
                        count += 1
                        
                except Exception as e:
                    logger.warning(f"Error processing hashtag {hashtag}: {str(e)}")
                    continue
            
            return trends
            
        except Exception as e:
            logger.error(f"Error getting Instagram trends: {str(e)}")
            return []
    
    def get_facebook_trends(self) -> List[Dict[str, Any]]:
        """Get trending products from Facebook (limited due to API restrictions)"""
        try:
            if not self.facebook_client:
                return []
            
            trends = []
            
            # Note: Facebook API has strict limitations for content access
            # This is a basic implementation that may need adjustments
            
            # Search for public pages related to products
            try:
                search_results = self.facebook_client.request(
                    'search',
                    {
                        'q': 'trending products india',
                        'type': 'page',
                        'limit': 10
                    }
                )
                
                # Process search results
                for page in search_results.get('data', []):
                    page_id = page.get('id')
                    if page_id:
                        page_posts = self._get_facebook_page_posts(page_id)
                        trends.extend(page_posts)
                
            except Exception as e:
                logger.warning(f"Facebook API limitation: {str(e)}")
            
            return trends
            
        except Exception as e:
            logger.error(f"Error getting Facebook trends: {str(e)}")
            return []
    
    def search_festive_content(self, product_keyword: str, festival: str) -> Optional[Dict[str, Any]]:
        """Search for festive product content across platforms"""
        try:
            festive_data = {
                'product_keyword': product_keyword,
                'festival': festival,
                'total_views': 0,
                'total_engagement': 0,
                'platforms': {},
                'top_posts': []
            }
            
            # Search on YouTube
            youtube_data = self._search_youtube_festive(product_keyword, festival)
            if youtube_data:
                festive_data['platforms']['youtube'] = youtube_data
                festive_data['total_views'] += youtube_data.get('views', 0)
                festive_data['total_engagement'] += youtube_data.get('engagement', 0)
            
            # Search on Instagram
            instagram_data = self._search_instagram_festive(product_keyword, festival)
            if instagram_data:
                festive_data['platforms']['instagram'] = instagram_data
                festive_data['total_views'] += instagram_data.get('views', 0)
                festive_data['total_engagement'] += instagram_data.get('engagement', 0)
            
            return festive_data if festive_data['total_views'] > 0 else None
            
        except Exception as e:
            logger.error(f"Error searching festive content: {str(e)}")
            return None
    
    def _get_youtube_video_details(self, video_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed statistics for a YouTube video"""
        try:
            self._rate_limit()
            
            response = self.youtube_client.videos().list(
                part='statistics,snippet',
                id=video_id
            ).execute()
            
            if response['items']:
                return response['items'][0]
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting YouTube video details: {str(e)}")
            return None
    
    def _extract_product_from_youtube(self, item: Dict, video_details: Dict) -> Optional[Dict[str, Any]]:
        """Extract product information from YouTube video"""
        try:
            snippet = item.get('snippet', {})
            statistics = video_details.get('statistics', {})
            
            title = snippet.get('title', '').lower()
            description = snippet.get('description', '').lower()
            
            # Check if video is about products (basic keyword matching)
            product_keywords = [
                'product', 'review', 'unboxing', 'haul', 'trending',
                'viral', 'must have', 'amazon', 'flipkart', 'buy'
            ]
            
            if not any(keyword in title or keyword in description for keyword in product_keywords):
                return None
            
            views = int(statistics.get('viewCount', 0))
            likes = int(statistics.get('likeCount', 0))
            comments = int(statistics.get('commentCount', 0))
            
            # Calculate engagement rate
            engagement_rate = (likes + comments) / max(views, 1) * 100
            
            # Extract product name (simplified)
            product_name = self._extract_product_name_from_text(title)
            
            if not product_name:
                return None
            
            return {
                'name': product_name,
                'platform': 'youtube',
                'views': views,
                'engagement_rate': engagement_rate,
                'url': f"https://youtube.com/watch?v={item['id']['videoId']}",
                'created_at': snippet.get('publishedAt'),
                'social_metrics': {
                    'youtube_views': views,
                    'youtube_likes': likes,
                    'youtube_comments': comments,
                    'engagement_rate': engagement_rate
                },
                'category': self._categorize_product(title, description),
                'estimated_price': self._estimate_price_from_content(title, description),
                'is_viral': views > 500000,  # 500K+ views considered viral
                'first_mover': self._check_first_mover_opportunity(product_name)
            }
            
        except Exception as e:
            logger.error(f"Error extracting product from YouTube: {str(e)}")
            return None
    
    def _extract_product_from_instagram(self, post) -> Optional[Dict[str, Any]]:
        """Extract product information from Instagram post"""
        try:
            caption = post.caption.lower() if post.caption else ''
            
            # Check if post is about products
            if not any(keyword in caption for keyword in ['product', 'review', 'trending', 'viral', 'buy']):
                return None
            
            # Extract product name
            product_name = self._extract_product_name_from_text(caption)
            
            if not product_name:
                return None
            
            # Calculate engagement
            total_engagement = post.likes + post.comments
            
            return {
                'name': product_name,
                'platform': 'instagram',
                'views': post.video_view_count if post.is_video else post.likes * 3,  # Estimate views
                'engagement_rate': (total_engagement / max(post.likes * 3, 1)) * 100,
                'url': f"https://instagram.com/p/{post.shortcode}",
                'created_at': post.date.isoformat(),
                'social_metrics': {
                    'instagram_likes': post.likes,
                    'instagram_comments': post.comments,
                    'instagram_views': post.video_view_count if post.is_video else post.likes * 3
                },
                'category': self._categorize_product(caption, ''),
                'hashtags': [tag for tag in post.caption_hashtags] if post.caption_hashtags else [],
                'is_viral': total_engagement > 10000,
                'first_mover': self._check_first_mover_opportunity(product_name)
            }
            
        except Exception as e:
            logger.error(f"Error extracting product from Instagram: {str(e)}")
            return None
    
    def _extract_product_name_from_text(self, text: str) -> Optional[str]:
        """Extract product name from text using basic NLP"""
        # This is a simplified implementation
        # In production, you'd use more sophisticated NLP techniques
        
        text = text.lower()
        
        # Common product patterns
        product_patterns = [
            r'(\w+\s+\w+)\s+(?:review|unboxing|haul)',
            r'(?:trending|viral)\s+(\w+(?:\s+\w+)?)',
            r'(\w+(?:\s+\w+)?)\s+(?:from|on)\s+(?:amazon|flipkart)',
        ]
        
        import re
        for pattern in product_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip().title()
        
        # Fallback: extract first few words if they look like product names
        words = text.split()
        if len(words) >= 2:
            potential_name = ' '.join(words[:3])
            if len(potential_name) > 5 and len(potential_name) < 50:
                return potential_name.title()
        
        return None
    
    def _categorize_product(self, title: str, description: str) -> str:
        """Categorize product based on content"""
        content = (title + ' ' + description).lower()
        
        category_keywords = {
            'soft toys': ['soft toy', 'plush', 'teddy', 'stuffed animal'],
            'home and kitchen': ['kitchen', 'home decor', 'utensil', 'cookware', 'gadget'],
            'toys': ['toy', 'game', 'puzzle', 'educational toy'],
            'gift and novelty': ['gift', 'present', 'novelty', 'unique'],
            'stationery': ['pen', 'notebook', 'stationery', 'office'],
            'passionate products': ['beauty', 'skincare', 'cosmetic', 'health']
        }
        
        for category, keywords in category_keywords.items():
            if any(keyword in content for keyword in keywords):
                return category
        
        return 'general'
    
    def _estimate_price_from_content(self, title: str, description: str) -> float:
        """Estimate price from content mentions"""
        content = title + ' ' + description
        
        # Look for price mentions
        import re
        price_patterns = [
            r'₹\s*(\d+)',
            r'rs\.?\s*(\d+)',
            r'price\s*₹?\s*(\d+)',
            r'(\d+)\s*rupees'
        ]
        
        for pattern in price_patterns:
            match = re.search(pattern, content.lower())
            if match:
                return float(match.group(1))
        
        # Default estimate based on category
        return 400.0  # Default to mid-range of target price
    
    def _check_first_mover_opportunity(self, product_name: str) -> bool:
        """Check if this might be a first-mover opportunity in India"""
        # This is a simplified check
        # In practice, you'd check against existing inventory and competitor data
        
        # Look for indicators that this is a new/international product
        international_indicators = [
            'tiktok', 'viral usa', 'trending us', 'amazon us',
            'new launch', 'just launched', 'international'
        ]
        
        product_lower = product_name.lower()
        return any(indicator in product_lower for indicator in international_indicators)
    
    def _process_trends(self, raw_trends: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process and filter raw trend data"""
        processed = []
        seen_products = set()
        
        for trend in raw_trends:
            product_name = trend.get('name', '').lower().strip()
            
            # Skip duplicates
            if product_name in seen_products:
                continue
            
            # Skip if no valid product name
            if not product_name or len(product_name) < 3:
                continue
            
            # Add to processed list
            processed.append(trend)
            seen_products.add(product_name)
        
        # Sort by engagement/views
        processed.sort(key=lambda x: x.get('views', 0), reverse=True)
        
        return processed[:50]  # Return top 50 trends