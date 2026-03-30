"""
Brand Tira Analytics Dashboard
Streamlit application for data visualization and business intelligence
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
from data_generator import BrandTiraDataGenerator
from data_cleaner import BrandTiraDataCleaner

# Page configuration
st.set_page_config(
    page_title="Brand Tira Analytics",
    page_icon="💄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        color: #ff4b6e;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    </style>
""", unsafe_allow_html=True)

class BrandTiraDashboard:
    def __init__(self):
        self.data = None
        self.load_data()
    
    def load_data(self):
        """Load or generate data"""
        try:
            # Try to load existing data
            data_path = 'data/processed/'
            if os.path.exists(data_path) and os.listdir(data_path):
                self.data = {
                    'products': pd.read_csv(f'{data_path}products_clean.csv'),
                    'customers': pd.read_csv(f'{data_path}customers_clean.csv'),
                    'transactions': pd.read_csv(f'{data_path}transactions_clean.csv'),
                    'transaction_items': pd.read_csv(f'{data_path}transaction_items_clean.csv'),
                    'reviews': pd.read_csv(f'{data_path}reviews_clean.csv')
                }
                # Convert date columns to datetime
                self.data['transactions']['transaction_date'] = pd.to_datetime(self.data['transactions']['transaction_date'])
                self.data['customers']['registration_date'] = pd.to_datetime(self.data['customers']['registration_date'])
                self.data['reviews']['review_date'] = pd.to_datetime(self.data['reviews']['review_date'])
                st.success("Data loaded successfully!")
            else:
                # Generate new data
                with st.spinner("Generating data for Brand Tira..."):
                    generator = BrandTiraDataGenerator()
                    raw_data = generator.generate_all_data('data/raw/')
                    
                    cleaner = BrandTiraDataCleaner()
                    self.data = cleaner.clean_all_data(raw_data)
                    
                    # Save cleaned data
                    os.makedirs(data_path, exist_ok=True)
                    for name, df in self.data.items():
                        df.to_csv(f'{data_path}{name}_clean.csv', index=False)
                    
                    st.success("Data generated and cleaned successfully!")
        except Exception as e:
            st.error(f"Error loading data: {str(e)}")
            st.info("Attempting to regenerate data...")
            
            # Force regeneration
            try:
                generator = BrandTiraDataGenerator()
                raw_data = generator.generate_all_data('data/raw/')
                
                cleaner = BrandTiraDataCleaner()
                self.data = cleaner.clean_all_data(raw_data)
                
                # Save cleaned data
                data_path = 'data/processed/'
                os.makedirs(data_path, exist_ok=True)
                for name, df in self.data.items():
                    df.to_csv(f'{data_path}{name}_clean.csv', index=False)
                
                st.success("Data regenerated successfully!")
            except Exception as e2:
                st.error(f"Failed to regenerate data: {str(e2)}")
                st.stop()
    
    def sidebar_filters(self):
        """Create sidebar filters"""
        st.sidebar.title("📊 Filters")
        
        # Date range filter
        if 'transactions' in self.data and len(self.data['transactions']) > 0:
            # Convert to datetime if not already
            if not pd.api.types.is_datetime64_any_dtype(self.data['transactions']['transaction_date']):
                self.data['transactions']['transaction_date'] = pd.to_datetime(self.data['transactions']['transaction_date'])
            
            min_date = self.data['transactions']['transaction_date'].min().date()
            max_date = self.data['transactions']['transaction_date'].max().date()
            
            date_range = st.sidebar.date_input(
                "Date Range",
                [min_date, max_date],
                min_value=min_date,
                max_value=max_date
            )
            
            # Category filter
            categories = ['All'] + list(self.data['products']['category'].unique())
            selected_category = st.sidebar.selectbox("Category", categories)
            
            # City filter
            cities = ['All'] + list(self.data['customers']['city'].unique())
            selected_city = st.sidebar.selectbox("City", cities)
            
            start_date = date_range[0] if len(date_range) > 0 else min_date
            end_date = date_range[1] if len(date_range) > 1 else max_date
            
            # Convert to pandas Timestamp for comparison
            start_date = pd.Timestamp(start_date)
            end_date = pd.Timestamp(end_date)
            
            return {
                'start_date': start_date,
                'end_date': end_date,
                'category': selected_category,
                'city': selected_city
            }
        
        return None
    
    def show_kpi_metrics(self, filtered_data):
        """Display KPI metrics"""
        st.markdown("## 📈 Key Performance Indicators")
        
        col1, col2, col3, col4 = st.columns(4)
        
        # Filter transactions
        transactions = filtered_data['transactions']
        
        with col1:
            total_revenue = transactions['total_amount'].sum()
            st.metric(
                "Total Revenue",
                f"₹{total_revenue:,.0f}",
                delta=f"{((total_revenue - 5000000)/5000000)*100:.1f}%"
            )
        
        with col2:
            total_orders = len(transactions)
            st.metric("Total Orders", f"{total_orders:,}")
        
        with col3:
            avg_order_value = transactions['total_amount'].mean() if len(transactions) > 0 else 0
            st.metric("Avg Order Value", f"₹{avg_order_value:,.0f}")
        
        with col4:
            unique_customers = transactions['customer_id'].nunique()
            st.metric("Unique Customers", f"{unique_customers:,}")
    
    def show_sales_trend(self, filtered_data):
        """Show sales trend chart"""
        st.markdown("## 📊 Sales Trend Analysis")
        
        transactions = filtered_data['transactions'].copy()
        
        if len(transactions) == 0:
            st.warning("No transactions data available for the selected filters.")
            return
        
        # Ensure transaction_date is datetime
        if not pd.api.types.is_datetime64_any_dtype(transactions['transaction_date']):
            transactions['transaction_date'] = pd.to_datetime(transactions['transaction_date'])
        
        # Daily sales
        daily_sales = transactions.groupby('transaction_date')['total_amount'].sum().reset_index()
        
        fig = px.line(
            daily_sales,
            x='transaction_date',
            y='total_amount',
            title='Daily Sales Trend',
            labels={'total_amount': 'Revenue (₹)', 'transaction_date': 'Date'}
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
        
        # Monthly sales
        transactions['month'] = transactions['transaction_date'].dt.to_period('M')
        monthly_sales = transactions.groupby('month')['total_amount'].sum().reset_index()
        monthly_sales['month'] = monthly_sales['month'].astype(str)
        
        fig2 = px.bar(
            monthly_sales,
            x='month',
            y='total_amount',
            title='Monthly Sales Trend',
            labels={'total_amount': 'Revenue (₹)', 'month': 'Month'}
        )
        fig2.update_layout(height=400)
        st.plotly_chart(fig2, use_container_width=True)
    
    def show_category_performance(self, filtered_data):
        """Show category performance"""
        st.markdown("## 🏷️ Category Performance")
        
        # Merge transaction items with products
        items = filtered_data['transaction_items'].merge(
            filtered_data['products'][['product_id', 'category', 'brand']],
            on='product_id'
        )
        
        if len(items) == 0:
            st.warning("No transaction items available for the selected filters.")
            return
        
        # Category revenue
        category_revenue = items.groupby('category')['line_total'].sum().sort_values(ascending=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig = px.bar(
                x=category_revenue.values,
                y=category_revenue.index,
                orientation='h',
                title='Revenue by Category',
                labels={'x': 'Revenue (₹)', 'y': 'Category'}
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Category distribution
            category_orders = items.groupby('category')['transaction_id'].nunique().sort_values(ascending=True)
            
            fig2 = px.pie(
                values=category_orders.values,
                names=category_orders.index,
                title='Order Distribution by Category'
            )
            fig2.update_layout(height=400)
            st.plotly_chart(fig2, use_container_width=True)
    
    def show_customer_insights(self, filtered_data):
        """Show customer insights"""
        st.markdown("## 👥 Customer Insights")
        
        customers = filtered_data['customers']
        
        if len(customers) == 0:
            st.warning("No customer data available for the selected filters.")
            return
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Customer segment distribution
            segment_counts = customers['segment'].value_counts()
            fig = px.pie(
                values=segment_counts.values,
                names=segment_counts.index,
                title='Customer Segment Distribution'
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Value tier distribution
            if 'value_tier' in customers.columns:
                tier_counts = customers['value_tier'].value_counts()
                fig2 = px.bar(
                    x=tier_counts.index,
                    y=tier_counts.values,
                    title='Customer Value Tier Distribution',
                    labels={'x': 'Value Tier', 'y': 'Number of Customers'}
                )
                fig2.update_layout(height=400)
                st.plotly_chart(fig2, use_container_width=True)
        
        # Top customers
        st.markdown("### 🏆 Top Customers by Lifetime Value")
        top_customers = customers.nlargest(10, 'total_spent')[['name', 'city', 'total_spent', 'segment']]
        st.dataframe(top_customers, use_container_width=True)
    
    def show_product_analytics(self, filtered_data):
        """Show product analytics"""
        st.markdown("## 🎯 Product Analytics")
        
        # Merge data
        items = filtered_data['transaction_items'].merge(
            filtered_data['products'],
            on='product_id'
        )
        
        if len(items) == 0:
            st.warning("No product data available for the selected filters.")
            return
        
        # Product performance
        product_performance = items.groupby(['product_id', 'product_name', 'category']).agg({
            'quantity': 'sum',
            'line_total': 'sum'
        }).reset_index()
        
        product_performance = product_performance.merge(
            filtered_data['reviews'].groupby('product_id')['rating'].mean().reset_index(),
            on='product_id',
            how='left'
        )
        product_performance['rating'] = product_performance['rating'].fillna(0)
        
        # Top products by revenue
        st.markdown("### Top 10 Products by Revenue")
        top_products = product_performance.nlargest(10, 'line_total')
        st.dataframe(top_products[['product_name', 'category', 'quantity', 'line_total', 'rating']], 
                    use_container_width=True)
        
        # Product rating vs revenue scatter
        fig = px.scatter(
            product_performance,
            x='rating',
            y='line_total',
            size='quantity',
            hover_name='product_name',
            title='Product Performance: Rating vs Revenue',
            labels={'rating': 'Average Rating', 'line_total': 'Total Revenue (₹)'}
        )
        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)
    
    def show_payment_analysis(self, filtered_data):
        """Show payment method analysis"""
        st.markdown("## 💳 Payment Method Analysis")
        
        transactions = filtered_data['transactions']
        
        if len(transactions) == 0:
            st.warning("No transaction data available for the selected filters.")
            return
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Payment method distribution
            payment_counts = transactions['payment_method'].value_counts()
            fig = px.pie(
                values=payment_counts.values,
                names=payment_counts.index,
                title='Payment Method Distribution'
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Average order value by payment method
            avg_order_by_payment = transactions.groupby('payment_method')['total_amount'].mean().sort_values()
            fig2 = px.bar(
                x=avg_order_by_payment.values,
                y=avg_order_by_payment.index,
                orientation='h',
                title='Average Order Value by Payment Method',
                labels={'x': 'Average Order Value (₹)', 'y': 'Payment Method'}
            )
            fig2.update_layout(height=400)
            st.plotly_chart(fig2, use_container_width=True)
    
    def show_discount_analysis(self, filtered_data):
        """Show discount analysis"""
        st.markdown("## 🏷️ Discount Analysis")
        
        transactions = filtered_data['transactions'].copy()
        
        if len(transactions) == 0:
            st.warning("No transaction data available for the selected filters.")
            return
        
        # Check if discount_percent column exists
        if 'discount_percent' not in transactions.columns:
            transactions['discount_percent'] = 0
        
        # Discount impact
        transactions['discount_range'] = pd.cut(
            transactions['discount_percent'],
            bins=[-1, 0, 10, 20, 30, 100],
            labels=['No Discount', '0-10%', '10-20%', '20-30%', '30%+']
        )
        
        discount_impact = transactions.groupby('discount_range').agg({
            'transaction_id': 'count',
            'total_amount': 'mean',
            'discount_amount': 'sum'
        }).reset_index()
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig = px.bar(
                discount_impact,
                x='discount_range',
                y='transaction_id',
                title='Number of Orders by Discount Range',
                labels={'discount_range': 'Discount Range', 'transaction_id': 'Number of Orders'}
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            fig2 = px.bar(
                discount_impact,
                x='discount_range',
                y='total_amount',
                title='Average Order Value by Discount Range',
                labels={'discount_range': 'Discount Range', 'total_amount': 'Avg Order Value (₹)'}
            )
            fig2.update_layout(height=400)
            st.plotly_chart(fig2, use_container_width=True)
    
    def run(self):
        """Main dashboard execution"""
        st.markdown('<div class="main-header">💄 Brand Tira Analytics Dashboard</div>', 
                   unsafe_allow_html=True)
        
        # Sidebar filters
        filters = self.sidebar_filters()
        
        if filters and self.data:
            # Apply filters to data
            filtered_data = self.data.copy()
            
            # Filter transactions by date - convert to datetime for comparison
            if not pd.api.types.is_datetime64_any_dtype(filtered_data['transactions']['transaction_date']):
                filtered_data['transactions']['transaction_date'] = pd.to_datetime(filtered_data['transactions']['transaction_date'])
            
            # Apply date filter
            mask = (filtered_data['transactions']['transaction_date'] >= filters['start_date']) & \
                   (filtered_data['transactions']['transaction_date'] <= filters['end_date'])
            filtered_data['transactions'] = filtered_data['transactions'][mask]
            
            # Filter by category
            if filters['category'] != 'All':
                # Get product IDs in selected category
                category_products = filtered_data['products'][
                    filtered_data['products']['category'] == filters['category']
                ]['product_id'].tolist()
                
                if len(category_products) > 0:
                    # Filter transaction items
                    filtered_data['transaction_items'] = filtered_data['transaction_items'][
                        filtered_data['transaction_items']['product_id'].isin(category_products)
                    ]
                    
                    # Update transactions to only include those with filtered items
                    valid_transactions = filtered_data['transaction_items']['transaction_id'].unique()
                    filtered_data['transactions'] = filtered_data['transactions'][
                        filtered_data['transactions']['transaction_id'].isin(valid_transactions)
                    ]
            
            # Filter by city
            if filters['city'] != 'All':
                filtered_data['customers'] = filtered_data['customers'][
                    filtered_data['customers']['city'] == filters['city']
                ]
                
                # Update transactions to only include filtered customers
                valid_customers = filtered_data['customers']['customer_id'].unique()
                filtered_data['transactions'] = filtered_data['transactions'][
                    filtered_data['transactions']['customer_id'].isin(valid_customers)
                ]
            
            # Show KPIs
            self.show_kpi_metrics(filtered_data)
            
            # Tabs for different sections
            tab1, tab2, tab3, tab4, tab5 = st.tabs([
                "📈 Sales", "🏷️ Products", "👥 Customers", "💳 Payments", "🎯 Discounts"
            ])
            
            with tab1:
                self.show_sales_trend(filtered_data)
                self.show_category_performance(filtered_data)
            
            with tab2:
                self.show_product_analytics(filtered_data)
            
            with tab3:
                self.show_customer_insights(filtered_data)
            
            with tab4:
                self.show_payment_analysis(filtered_data)
            
            with tab5:
                self.show_discount_analysis(filtered_data)
            
            # Raw data explorer
            with st.expander("🔍 Raw Data Explorer"):
                data_option = st.selectbox(
                    "Select dataset to view",
                    ['transactions', 'customers', 'products', 'reviews']
                )
                st.dataframe(filtered_data[data_option], use_container_width=True)

if __name__ == "__main__":
    dashboard = BrandTiraDashboard()
    dashboard.run()
    