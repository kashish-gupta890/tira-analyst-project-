"""
Data Generator for Brand Tira
Generates synthetic retail data for analysis
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from faker import Faker
import random

fake = Faker()

class BrandTiraDataGenerator:
    def __init__(self, seed=42):
        np.random.seed(seed)
        random.seed(seed)
        Faker.seed(seed)
        
        # Product categories
        self.categories = [
            'Makeup', 'Skincare', 'Haircare', 'Fragrance', 
            'Tools & Brushes', 'Nail Care', 'Men\'s Grooming'
        ]
        
        # Brands
        self.brands = [
            'MAC', 'Estee Lauder', 'L\'Oreal', 'Maybelline', 'Nyx',
            'The Body Shop', 'Forest Essentials', 'Plum', 'Mamaearth',
            'Sephora Collection', 'Huda Beauty', 'Charlotte Tilbury'
        ]
        
        # Cities
        self.cities = [
            'Mumbai', 'Delhi', 'Bangalore', 'Hyderabad', 'Chennai',
            'Kolkata', 'Pune', 'Ahmedabad', 'Jaipur', 'Lucknow'
        ]
        
        # Payment methods
        self.payment_methods = ['Credit Card', 'Debit Card', 'UPI', 'Net Banking', 'COD', 'Wallet']
        
        # Customer segments
        self.segments = ['Premium', 'Regular', 'Occasional', 'New', 'Churned']
        
        # Discount types
        self.discount_types = ['Percentage', 'Fixed', 'Buy 1 Get 1', 'Bundle', 'No Discount']

    def generate_products(self, n_products=500):
        """Generate product catalog"""
        products = []
        
        for i in range(1, n_products + 1):
            category = random.choice(self.categories)
            brand = random.choice(self.brands)
            
            # Price based on category and brand
            if category in ['Makeup', 'Skincare'] and brand in ['MAC', 'Estee Lauder', 'Charlotte Tilbury']:
                base_price = np.random.uniform(1500, 5000)
            elif category in ['Fragrance']:
                base_price = np.random.uniform(2000, 8000)
            else:
                base_price = np.random.uniform(200, 2000)
            
            product = {
                'product_id': f'PRD{i:05d}',
                'product_name': fake.catch_phrase(),
                'category': category,
                'brand': brand,
                'price': round(base_price, 2),
                'cost': round(base_price * np.random.uniform(0.4, 0.7), 2),
                'stock_quantity': np.random.randint(0, 500),
                'rating': round(np.random.uniform(3, 5), 1),
                'reviews_count': np.random.randint(0, 10000)
            }
            products.append(product)
        
        return pd.DataFrame(products)

    def generate_customers(self, n_customers=10000):
        """Generate customer data"""
        customers = []
        
        for i in range(1, n_customers + 1):
            # Registration date (last 3 years)
            reg_date = fake.date_between(start_date='-3y', end_date='today')
            
            # Customer segment based on registration date and random factors
            if reg_date > datetime.now().date() - timedelta(days=30):
                segment = 'New'
            else:
                segment = np.random.choice(self.segments[:-1], p=[0.1, 0.3, 0.4, 0.2])
            
            customer = {
                'customer_id': f'CUS{i:06d}',
                'name': fake.name(),
                'email': fake.email(),
                'city': random.choice(self.cities),
                'age': np.random.randint(18, 70),
                'gender': np.random.choice(['F', 'M', 'Other'], p=[0.65, 0.3, 0.05]),
                'registration_date': reg_date,
                'segment': segment,
                'loyalty_points': np.random.randint(0, 5000),
                'total_spent': 0  # Will be updated after transactions
            }
            customers.append(customer)
        
        return pd.DataFrame(customers)

    def generate_transactions(self, customers_df, products_df, n_transactions=50000):
        """Generate transaction data"""
        transactions = []
        transaction_items = []
        
        # Pre-calculate product prices for faster lookup
        product_prices = products_df.set_index('product_id')['price'].to_dict()
        
        for i in range(1, n_transactions + 1):
            # Random date within last 2 years
            transaction_date = fake.date_between(start_date='-2y', end_date='today')
            
            # Select random customer
            customer = customers_df.sample(1).iloc[0]
            
            # Number of items in transaction (1-10)
            n_items = np.random.randint(1, 11)
            
            # Select products for this transaction
            selected_products = products_df.sample(n_items)
            
            # Calculate transaction total
            subtotal = selected_products['price'].sum()
            
            # Apply discount (10-40% off for some transactions)
            if np.random.random() < 0.6:  # 60% of transactions have discount
                discount_percent = np.random.uniform(5, 40)
                discount_amount = subtotal * (discount_percent / 100)
                discount_type = 'Percentage'
            else:
                discount_amount = 0
                discount_type = 'No Discount'
            
            # Shipping cost
            shipping_cost = 0 if subtotal > 1000 else 49
            
            # Tax (18% GST)
            tax = (subtotal - discount_amount) * 0.18
            
            total_amount = subtotal - discount_amount + shipping_cost + tax
            
            transaction = {
                'transaction_id': f'TXN{i:08d}',
                'customer_id': customer['customer_id'],
                'transaction_date': transaction_date,
                'subtotal': round(subtotal, 2),
                'discount_amount': round(discount_amount, 2),
                'discount_type': discount_type,
                'shipping_cost': shipping_cost,
                'tax': round(tax, 2),
                'total_amount': round(total_amount, 2),
                'payment_method': random.choice(self.payment_methods),
                'status': np.random.choice(['Completed', 'Pending', 'Cancelled'], p=[0.85, 0.1, 0.05])
            }
            transactions.append(transaction)
            
            # Add transaction items
            for _, product in selected_products.iterrows():
                item = {
                    'transaction_id': f'TXN{i:08d}',
                    'product_id': product['product_id'],
                    'quantity': np.random.randint(1, 4),
                    'price_at_time': product['price'],
                    'discount_applied': discount_amount / n_items if discount_amount > 0 else 0
                }
                transaction_items.append(item)
        
        return pd.DataFrame(transactions), pd.DataFrame(transaction_items)

    def generate_reviews(self, transactions_df, products_df, n_reviews=20000):
        """Generate product reviews"""
        reviews = []
        
        # Only consider completed transactions
        completed_transactions = transactions_df[transactions_df['status'] == 'Completed']
        
        for i in range(min(n_reviews, len(completed_transactions))):
            transaction = completed_transactions.sample(1).iloc[0]
            
            # Random number of reviews per transaction (1-3)
            n_product_reviews = np.random.randint(1, 4)
            
            for j in range(n_product_reviews):
                product = products_df.sample(1).iloc[0]
                rating = np.random.choice([1, 2, 3, 4, 5], p=[0.05, 0.1, 0.2, 0.3, 0.35])
                
                review = {
                    'review_id': f'REV{(i * 3 + j):08d}',
                    'customer_id': transaction['customer_id'],
                    'product_id': product['product_id'],
                    'rating': rating,
                    'review_text': fake.text(max_nb_chars=200) if rating != 3 else '',
                    'review_date': transaction['transaction_date'],
                    'verified_purchase': True
                }
                reviews.append(review)
        
        return pd.DataFrame(reviews)

    def generate_all_data(self, output_path='data/raw/'):
        """Generate all datasets"""
        import os
        
        print("Generating products...")
        products = self.generate_products(500)
        
        print("Generating customers...")
        customers = self.generate_customers(10000)
        
        print("Generating transactions...")
        transactions, transaction_items = self.generate_transactions(customers, products, 50000)
        
        print("Generating reviews...")
        reviews = self.generate_reviews(transactions, products, 20000)
        
        # Update total spent for customers (FIXED VERSION)
        # Calculate total spent per customer from completed transactions only
        completed_transactions = transactions[transactions['status'] == 'Completed']
        customer_totals = completed_transactions.groupby('customer_id')['total_amount'].sum().reset_index()
        customer_totals.columns = ['customer_id', 'total_spent_calculated']
        
        # Merge and update total_spent
        customers = customers.merge(customer_totals, on='customer_id', how='left')
        customers['total_spent'] = customers['total_spent_calculated'].fillna(0)
        customers = customers.drop('total_spent_calculated', axis=1)
        
        # Save to CSV
        os.makedirs(output_path, exist_ok=True)
        
        products.to_csv(f'{output_path}products.csv', index=False)
        customers.to_csv(f'{output_path}customers.csv', index=False)
        transactions.to_csv(f'{output_path}transactions.csv', index=False)
        transaction_items.to_csv(f'{output_path}transaction_items.csv', index=False)
        reviews.to_csv(f'{output_path}reviews.csv', index=False)
        
        print("Data generation complete!")
        print(f"Generated: {len(products)} products")
        print(f"Generated: {len(customers)} customers")
        print(f"Generated: {len(transactions)} transactions")
        print(f"Generated: {len(transaction_items)} transaction items")
        print(f"Generated: {len(reviews)} reviews")
        
        return {
            'products': products,
            'customers': customers,
            'transactions': transactions,
            'transaction_items': transaction_items,
            'reviews': reviews
        }

if __name__ == "__main__":
    generator = BrandTiraDataGenerator()
    data = generator.generate_all_data()
    print("\nSample of products:")
    print(data['products'].head())
    print("\nSample of customers:")
    print(data['customers'].head())
    print("\nSample of transactions:")
    print(data['transactions'].head())
    