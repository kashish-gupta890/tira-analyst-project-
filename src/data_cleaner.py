"""
Data Cleaning Module for Brand Tira
Handles data cleaning, validation, and preprocessing
"""

import pandas as pd
import numpy as np
from datetime import datetime

class BrandTiraDataCleaner:
    def __init__(self):
        self.cleaning_log = []
    
    def log_action(self, message):
        """Log cleaning actions"""
        self.cleaning_log.append(f"{datetime.now()}: {message}")
        print(message)
    
    def clean_products(self, df):
        """Clean products data"""
        df_clean = df.copy()
        
        # Remove duplicates
        initial_len = len(df_clean)
        df_clean = df_clean.drop_duplicates(subset=['product_id'])
        self.log_action(f"Removed {initial_len - len(df_clean)} duplicate products")
        
        # Handle missing values
        missing_before = df_clean.isnull().sum().sum()
        df_clean = df_clean.fillna({
            'rating': df_clean['rating'].median(),
            'reviews_count': 0,
            'stock_quantity': 0
        })
        missing_after = df_clean.isnull().sum().sum()
        self.log_action(f"Filled {missing_before - missing_after} missing values")
        
        # Validate price
        negative_prices = len(df_clean[df_clean['price'] <= 0])
        if negative_prices > 0:
            df_clean.loc[df_clean['price'] <= 0, 'price'] = df_clean['price'].median()
            self.log_action(f"Corrected {negative_prices} invalid prices")
        
        # Ensure cost < price
        invalid_cost = len(df_clean[df_clean['cost'] >= df_clean['price']])
        if invalid_cost > 0:
            df_clean.loc[df_clean['cost'] >= df_clean['price'], 'cost'] = df_clean['price'] * 0.6
            self.log_action(f"Corrected {invalid_cost} invalid cost values")
        
        # Calculate profit margin
        df_clean['profit_margin'] = ((df_clean['price'] - df_clean['cost']) / df_clean['price']) * 100
        
        return df_clean
    
    def clean_customers(self, df):
        """Clean customers data"""
        df_clean = df.copy()
        
        # Remove duplicates
        initial_len = len(df_clean)
        df_clean = df_clean.drop_duplicates(subset=['customer_id'])
        self.log_action(f"Removed {initial_len - len(df_clean)} duplicate customers")
        
        # Validate age
        invalid_age = len(df_clean[(df_clean['age'] < 18) | (df_clean['age'] > 100)])
        if invalid_age > 0:
            df_clean.loc[df_clean['age'] < 18, 'age'] = 25
            df_clean.loc[df_clean['age'] > 100, 'age'] = 35
            self.log_action(f"Corrected {invalid_age} invalid ages")
        
        # Handle missing emails
        missing_email = df_clean['email'].isnull().sum()
        if missing_email > 0:
            df_clean['email'] = df_clean['email'].fillna(df_clean['customer_id'] + '@example.com')
            self.log_action(f"Filled {missing_email} missing emails")
        
        # Calculate customer tenure in days
        df_clean['registration_date'] = pd.to_datetime(df_clean['registration_date'])
        df_clean['tenure_days'] = (datetime.now() - df_clean['registration_date']).dt.days
        
        # Create customer value tier
        df_clean['value_tier'] = pd.cut(
            df_clean['total_spent'],
            bins=[0, 1000, 5000, 15000, float('inf')],
            labels=['Bronze', 'Silver', 'Gold', 'Platinum']
        )
        
        return df_clean
    
    def clean_transactions(self, df):
        """Clean transactions data"""
        df_clean = df.copy()
        
        # Convert date
        df_clean['transaction_date'] = pd.to_datetime(df_clean['transaction_date'])
        
        # Remove duplicates
        initial_len = len(df_clean)
        df_clean = df_clean.drop_duplicates(subset=['transaction_id'])
        self.log_action(f"Removed {initial_len - len(df_clean)} duplicate transactions")
        
        # Validate amounts
        negative_amounts = len(df_clean[df_clean['total_amount'] <= 0])
        if negative_amounts > 0:
            df_clean = df_clean[df_clean['total_amount'] > 0]
            self.log_action(f"Removed {negative_amounts} transactions with negative amounts")
        
        # Ensure discount doesn't exceed subtotal
        invalid_discount = len(df_clean[df_clean['discount_amount'] > df_clean['subtotal']])
        if invalid_discount > 0:
            df_clean.loc[invalid_discount, 'discount_amount'] = df_clean['subtotal'] * 0.4
            self.log_action(f"Corrected {invalid_discount} invalid discount amounts")
        
        # Calculate discount percentage
        df_clean['discount_percent'] = (df_clean['discount_amount'] / df_clean['subtotal']) * 100
        df_clean['discount_percent'] = df_clean['discount_percent'].fillna(0)
        
        # Add time-based features
        df_clean['year'] = df_clean['transaction_date'].dt.year
        df_clean['month'] = df_clean['transaction_date'].dt.month
        df_clean['day_of_week'] = df_clean['transaction_date'].dt.dayofweek
        df_clean['quarter'] = df_clean['transaction_date'].dt.quarter
        
        return df_clean
    
    def clean_transaction_items(self, df):
        """Clean transaction items data"""
        df_clean = df.copy()
        
        # Remove duplicates
        df_clean = df_clean.drop_duplicates(subset=['transaction_id', 'product_id'])
        
        # Validate quantity
        invalid_qty = len(df_clean[df_clean['quantity'] <= 0])
        if invalid_qty > 0:
            df_clean = df_clean[df_clean['quantity'] > 0]
            self.log_action(f"Removed {invalid_qty} items with invalid quantity")
        
        # Calculate line total
        df_clean['line_total'] = df_clean['quantity'] * df_clean['price_at_time']
        df_clean['line_total_after_discount'] = df_clean['line_total'] - df_clean['discount_applied']
        
        return df_clean
    
    def clean_reviews(self, df):
        """Clean reviews data"""
        df_clean = df.copy()
        
        # Remove duplicates
        df_clean = df_clean.drop_duplicates(subset=['review_id'])
        
        # Validate ratings
        invalid_ratings = len(df_clean[(df_clean['rating'] < 1) | (df_clean['rating'] > 5)])
        if invalid_ratings > 0:
            df_clean = df_clean[(df_clean['rating'] >= 1) & (df_clean['rating'] <= 5)]
            self.log_action(f"Removed {invalid_ratings} reviews with invalid ratings")
        
        # Convert date
        df_clean['review_date'] = pd.to_datetime(df_clean['review_date'])
        
        # Fill missing review text
        df_clean['review_text'] = df_clean['review_text'].fillna('')
        
        # Create sentiment column (simple rule-based)
        df_clean['sentiment'] = df_clean['rating'].apply(
            lambda x: 'Positive' if x >= 4 else ('Neutral' if x == 3 else 'Negative')
        )
        
        return df_clean
    
    def clean_all_data(self, data_dict):
        """Clean all datasets"""
        cleaned_data = {}
        
        print("Starting data cleaning process...")
        print("=" * 50)
        
        cleaned_data['products'] = self.clean_products(data_dict['products'])
        cleaned_data['customers'] = self.clean_customers(data_dict['customers'])
        cleaned_data['transactions'] = self.clean_transactions(data_dict['transactions'])
        cleaned_data['transaction_items'] = self.clean_transaction_items(data_dict['transaction_items'])
        cleaned_data['reviews'] = self.clean_reviews(data_dict['reviews'])
        
        print("=" * 50)
        print(f"Cleaning complete! {len(self.cleaning_log)} actions performed.")
        
        return cleaned_data

if __name__ == "__main__":
    # Example usage
    from data_generator import BrandTiraDataGenerator
    
    generator = BrandTiraDataGenerator()
    raw_data = generator.generate_all_data()
    
    cleaner = BrandTiraDataCleaner()
    cleaned_data = cleaner.clean_all_data(raw_data)