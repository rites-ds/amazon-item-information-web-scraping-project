import requests
from bs4 import BeautifulSoup
import time
import random
import re
import streamlit as st
import pandas as pd
from datetime import datetime

class AmazonIndiaScraper:
    def __init__(self):
        self.session = requests.Session()
        self.setup_session()
    
    def setup_session(self):
        """Setup requests session"""
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'en-IN,en;q=0.9',
            'Referer': 'https://www.amazon.in/',
        })
    
    def scrape_amazon(self, product):
        """Main scraping function"""
        products = self.fetch_real_amazon_data(product)
        return products
    
    def fetch_real_amazon_data(self, product):
        """Fetch real data from Amazon India"""
        try:
            url = f"https://www.amazon.in/s?k={product.replace(' ', '+')}"
            
            time.sleep(random.uniform(2, 4))
            response = self.session.get(url, timeout=15)
            
            if response.status_code != 200:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            if self.is_blocked(soup):
                return []
            
            return self.extract_real_products(soup)
            
        except Exception as e:
            return []
    
    def is_blocked(self, soup):
        """Check if blocked by Amazon"""
        page_text = soup.get_text().lower()
        return any(word in page_text for word in ['captcha', 'robot', 'enter the characters'])
    
    def extract_real_products(self, soup):
        """Extract real products from Amazon page"""
        products = []
        
        # Find product containers
        containers = (
            soup.find_all('div', {'data-component-type': 's-search-result'}) or
            soup.select('[data-asin][data-component-type]') or
            soup.select('.s-result-item')
        )
        
        if not containers:
            return []
        
        for container in containers[:15]:
            product_data = self.extract_product_info(container)
            if product_data and product_data['name']:
                products.append(product_data)
        
        return products
    
    def extract_product_info(self, container):
        """Extract product information from container"""
        try:
            name = self.extract_product_name(container)
            if not name:
                return None
            
            price = self.extract_product_price(container)
            rating = self.extract_product_rating(container)
            reviews = self.extract_product_reviews(container)
            available = "Yes" if price != "Price not found" else "No"
            
            return {
                'name': name,
                'price': price,
                'rating': rating,
                'reviews': reviews,
                'available': available
            }
            
        except:
            return None
    
    def extract_product_name(self, container):
        """Extract product name"""
        name_selectors = [
            'h2 a span',
            '.a-size-medium.a-color-base.a-text-normal',
            '.a-size-base-plus.a-color-base.a-text-normal',
            'span.a-text-normal'
        ]
        
        for selector in name_selectors:
            element = container.select_one(selector)
            if element:
                name = element.get_text().strip()
                if name and len(name) > 10:
                    name = re.sub(r'\s+', ' ', name)
                    name = re.sub(r'^Sponsored\s*', '', name, flags=re.IGNORECASE)
                    return name[:85] + "..." if len(name) > 85 else name
        return None
    
    def extract_product_price(self, container):
        """Extract product price"""
        # Whole and fraction price
        whole = container.select_one('.a-price-whole')
        fraction = container.select_one('.a-price-fraction')
        if whole and fraction:
            whole_text = whole.get_text().strip().replace(',', '')
            if whole_text:
                return f"₹{whole_text}.{fraction.get_text().strip()}"
        
        # Complete price
        price_elem = container.select_one('.a-price .a-offscreen')
        if price_elem and '₹' in price_elem.get_text():
            return price_elem.get_text().strip()
        
        return "Price not found"
    
    def extract_product_rating(self, container):
        """Extract product rating"""
        rating_elem = container.select_one('.a-icon-alt')
        if rating_elem:
            match = re.search(r'(\d+\.?\d*)\s*out of 5', rating_elem.get_text())
            if match:
                return f"{match.group(1)}★"
        return "No rating"
    
    def extract_product_reviews(self, container):
        """Extract number of reviews"""
        # Try multiple selectors for reviews
        review_selectors = [
            '.a-size-base.s-underline-text',
            '.a-size-base.s-link-centralized-style',
            'span.a-size-base:not(.a-color-base)',
            '.a-link-normal span.a-size-base'
        ]
        
        for selector in review_selectors:
            review_elem = container.select_one(selector)
            if review_elem:
                review_text = review_elem.get_text().strip()
                # Look for numbers in the text (handles formats like "1,234", "1.2k", etc.)
                numbers = re.findall(r'\d+[,.]?\d*', review_text)
                if numbers:
                    return numbers[0].replace(',', '')  # Remove commas from numbers
        
        return "No reviews"

# Streamlit GUI
def main():
    # Page configuration
    st.set_page_config(
        page_title="Amazon India Scraper",
        page_icon="🛒",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Custom CSS for better styling
    st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        color: #FF9900;
        text-align: center;
        margin-bottom: 2rem;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
    }
    .error-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
    }
    .product-card {
        padding: 1rem;
        border: 1px solid #ddd;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
        background-color: #f8f9fa;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.markdown('<h1 class="main-header">🛒 Amazon India Product Scraper</h1>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("🔧 Settings")
        st.markdown("---")
        
        st.subheader("About")
        st.info("""
        This tool scrapes product information from Amazon India in real-time.
        
        **Features:**
        - Product names & prices
        - Customer ratings & reviews
        - Availability status
        - Price statistics
        """)
        
        st.markdown("---")
        st.subheader("Instructions")
        st.write("""
        1. Enter product name
        2. Click 'Search Products'
        3. View results in table
        4. Download data if needed
        """)
    
    # Main content
    col1, col2 = st.columns([1, 3])
    
    with col1:
        st.subheader("🔍 Search Products")
        
        # Product search input
        product_name = st.text_input(
            "Enter product name:",
            placeholder="e.g., laptop, iphone, headphones...",
            help="Enter the product you want to search on Amazon India"
        )
        
        # Search button
        search_clicked = st.button(
            "🚀 Search Products",
            use_container_width=True,
            type="primary"
        )
        
        # Additional options
        st.markdown("---")
        st.subheader("📊 Options")
        show_stats = st.checkbox("Show price statistics", value=True)
        auto_refresh = st.checkbox("Auto-refresh data", value=False)
    
    with col2:
        st.subheader("📋 Results")
        
        if search_clicked and product_name:
            with st.spinner(f"🔍 Searching for '{product_name}' on Amazon India..."):
                # Initialize scraper
                scraper = AmazonIndiaScraper()
                
                # Scrape data
                products = scraper.scrape_amazon(product_name)
                
                if products:
                    # Success message
                    st.success(f"✅ Found {len(products)} products for '{product_name}'")
                    
                    # Convert to DataFrame for better display
                    df = pd.DataFrame(products)
                    
                    # Display statistics
                    if show_stats:
                        col1, col2, col3, col4 = st.columns(4)
                        
                        available_count = sum(1 for p in products if p['available'] == 'Yes')
                        prices = []
                        
                        for p in products:
                            if p['price'] != "Price not found":
                                price_num = p['price'].replace('₹', '').replace(',', '')
                                try:
                                    prices.append(float(price_num))
                                except:
                                    pass
                        
                        with col1:
                            st.metric("Total Products", len(products))
                        with col2:
                            st.metric("Available", available_count)
                        with col3:
                            if prices:
                                st.metric("Avg Price", f"₹{sum(prices)/len(prices):,.0f}")
                            else:
                                st.metric("Avg Price", "N/A")
                        with col4:
                            if prices:
                                st.metric("Price Range", f"₹{min(prices):,.0f} - ₹{max(prices):,.0f}")
                            else:
                                st.metric("Price Range", "N/A")
                    
                    # Display products in an expandable table
                    with st.expander(f"📊 Product Details ({len(products)} items)", expanded=True):
                        # Add numbering
                        df_display = df.copy()
                        df_display.insert(0, '#', range(1, len(df_display) + 1))
                        
                        # Display styled dataframe
                        st.dataframe(
                            df_display,
                            use_container_width=True,
                            hide_index=True,
                            column_config={
                                "#": st.column_config.NumberColumn(width="small"),
                                "name": st.column_config.TextColumn("Product Name", width="large"),
                                "price": st.column_config.TextColumn("Price", width="medium"),
                                "rating": st.column_config.TextColumn("Rating", width="small"),
                                "reviews": st.column_config.TextColumn("Reviews", width="small"),
                                "available": st.column_config.TextColumn("Available", width="small")
                            }
                        )
                    
                    # Download options
                    st.markdown("---")
                    st.subheader("💾 Download Data")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        # CSV download
                        csv = df.to_csv(index=False)
                        st.download_button(
                            label="📥 Download CSV",
                            data=csv,
                            file_name=f"amazon_products_{product_name}_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                            mime="text/csv",
                            use_container_width=True
                        )
                    
                    with col2:
                        # JSON download
                        json_data = df.to_json(orient='records', indent=2)
                        st.download_button(
                            label="📥 Download JSON",
                            data=json_data,
                            file_name=f"amazon_products_{product_name}_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
                            mime="application/json",
                            use_container_width=True
                        )
                    
                    # Product cards view
                    st.markdown("---")
                    st.subheader("🛍️ Product Cards View")
                    
                    # Display products in cards
                    cols = st.columns(2)
                    for idx, product in enumerate(products):
                        with cols[idx % 2]:
                            with st.container():
                                st.markdown(f"""
                                <div class="product-card">
                                    <h4>{product['name']}</h4>
                                    <p><strong>Price:</strong> {product['price']}</p>
                                    <p><strong>Rating:</strong> {product['rating']}</p>
                                    <p><strong>Reviews:</strong> {product['reviews']}</p>
                                    <p><strong>Available:</strong> {product['available']}</p>
                                </div>
                                """, unsafe_allow_html=True)
                
                else:
                    # No products found
                    st.error(f"❌ No products found for '{product_name}'")
                    st.info("""
                    **Possible reasons:**
                    - Amazon is blocking automated requests (this is normal)
                    - Product name might be too specific
                    - Network connectivity issues
                    - Try searching for more common terms like 'laptop', 'phone', etc.
                    """)
        
        elif not product_name and search_clicked:
            st.warning("⚠️ Please enter a product name to search")
        
        else:
            # Welcome message
            st.info("👆 Enter a product name in the sidebar and click 'Search Products' to get started!")
            
            
            

# Run the app
if __name__ == "__main__":
    main()