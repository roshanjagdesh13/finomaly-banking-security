"""
Synthetic Transaction Data Generator
Generates realistic banking transaction data with configurable fraud rates
"""
import asyncio
import sys
import random
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from faker import Faker

from app.core.config import settings
from app.models.customer import Customer, Account
from app.models.transaction import Transaction
from app.core.database import Base

fake = Faker()
Faker.seed(settings.SYNTHETIC_DATA_SEED)
random.seed(settings.SYNTHETIC_DATA_SEED)


class SyntheticDataGenerator:
    """Generate realistic synthetic banking data"""
    
    def __init__(self, fraud_rate: float = 0.03):
        self.fraud_rate = fraud_rate
        self.merchants = self._generate_merchants()
        self.countries = ['US', 'CA', 'GB', 'DE', 'FR', 'AU', 'JP', 'SG', 'CN', 'IN']
        self.transaction_types = ['purchase', 'withdrawal', 'transfer', 'deposit', 'payment']
        
    def _generate_merchants(self) -> List[str]:
        """Generate list of merchant names"""
        categories = [
            'Restaurant', 'Grocery', 'Gas Station', 'Online Retailer',
            'Department Store', 'Electronics', 'Pharmacy', 'Hotel',
            'Airline', 'Entertainment', 'Subscription Service', 'Utility'
        ]
        merchants = []
        for category in categories:
            for i in range(10):
                merchants.append(f"{fake.company()} {category}")
        return merchants
    
    def generate_customer(self) -> Dict:
        """Generate a customer with account"""
        return {
            'customer_id': fake.uuid4(),
            'first_name': fake.first_name(),
            'last_name': fake.last_name(),
            'email': fake.email(),
            'phone': fake.phone_number(),
            'date_of_birth': fake.date_of_birth(minimum_age=18, maximum_age=80),
            'country': random.choice(self.countries),
            'city': fake.city(),
            'postal_code': fake.postcode(),
            'created_at': fake.date_time_between(start_date='-2y', end_date='now'),
        }
    
    def generate_account(self, customer_id: str) -> Dict:
        """Generate a bank account"""
        account_types = ['checking', 'savings', 'credit']
        return {
            'account_id': fake.uuid4(),
            'customer_id': customer_id,
            'account_number': fake.bban(),
            'account_type': random.choice(account_types),
            'balance': round(random.uniform(100, 50000), 2),
            'currency': 'USD',
            'status': 'active',
            'opened_at': fake.date_time_between(start_date='-1y', end_date='now'),
        }
    
    def generate_normal_transaction(
        self,
        account_id: str,
        customer_country: str,
        timestamp: datetime
    ) -> Dict:
        """Generate a normal (non-fraudulent) transaction"""
        amount = round(random.lognormvariate(3.5, 1.5), 2)  # Realistic amount distribution
        amount = max(5.0, min(amount, 5000.0))  # Cap between $5 and $5000
        
        return {
            'transaction_id': fake.uuid4(),
            'account_id': account_id,
            'transaction_type': random.choice(self.transaction_types),
            'amount': amount,
            'currency': 'USD',
            'merchant_name': random.choice(self.merchants),
            'merchant_category': random.choice(['retail', 'food', 'travel', 'online', 'services']),
            'transaction_timestamp': timestamp,
            'card_present': random.choice([True, False]),
            'location_country': customer_country if random.random() > 0.05 else random.choice(self.countries),
            'location_city': fake.city(),
            'device_id': fake.uuid4() if random.random() > 0.3 else None,
            'ip_address': fake.ipv4(),
            'status': 'completed',
            'is_fraudulent': False,
        }
    
    def generate_fraudulent_transaction(
        self,
        account_id: str,
        customer_country: str,
        timestamp: datetime
    ) -> Dict:
        """Generate a fraudulent transaction with suspicious patterns"""
        fraud_patterns = [
            'large_amount',
            'foreign_country',
            'rapid_succession',
            'unusual_merchant',
            'card_not_present',
        ]
        
        pattern = random.choice(fraud_patterns)
        
        if pattern == 'large_amount':
            amount = round(random.uniform(5000, 50000), 2)
        elif pattern == 'foreign_country':
            amount = round(random.uniform(100, 2000), 2)
            customer_country = random.choice([c for c in self.countries if c != customer_country])
        elif pattern == 'rapid_succession':
            amount = round(random.uniform(100, 1000), 2)
        else:
            amount = round(random.uniform(200, 3000), 2)
        
        return {
            'transaction_id': fake.uuid4(),
            'account_id': account_id,
            'transaction_type': random.choice(['purchase', 'withdrawal']),
            'amount': amount,
            'currency': 'USD',
            'merchant_name': random.choice(self.merchants),
            'merchant_category': random.choice(['retail', 'online', 'travel']),
            'transaction_timestamp': timestamp,
            'card_present': False if pattern == 'card_not_present' else random.choice([True, False]),
            'location_country': customer_country if pattern != 'foreign_country' else random.choice(self.countries),
            'location_city': fake.city(),
            'device_id': None if pattern == 'card_not_present' else fake.uuid4(),
            'ip_address': fake.ipv4(),
            'status': 'completed',
            'is_fraudulent': True,
        }
    
    def generate_transactions(
        self,
        account_id: str,
        customer_country: str,
        count: int,
        start_date: datetime
    ) -> List[Dict]:
        """Generate a series of transactions for an account"""
        transactions = []
        current_date = start_date
        
        for i in range(count):
            # Random time increment (realistic transaction spacing)
            hours_increment = random.expovariate(1/24)  # Average 1 transaction per day
            current_date += timedelta(hours=hours_increment)
            
            # Determine if this transaction should be fraudulent
            is_fraud = random.random() < self.fraud_rate
            
            if is_fraud:
                transaction = self.generate_fraudulent_transaction(
                    account_id, customer_country, current_date
                )
            else:
                transaction = self.generate_normal_transaction(
                    account_id, customer_country, current_date
                )
            
            transactions.append(transaction)
        
        return transactions


async def create_synthetic_data(
    num_customers: int,
    num_transactions: int,
    fraud_rate: float
):
    """Create synthetic data in the database"""
    print("=" * 60)
    print("BankShield AI - Synthetic Data Generator")
    print("=" * 60)
    print(f"Customers: {num_customers}")
    print(f"Transactions: {num_transactions}")
    print(f"Fraud Rate: {fraud_rate * 100:.1f}%")
    print()
    
    # Create async engine
    database_url = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(database_url, echo=False)
    
    async_session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    generator = SyntheticDataGenerator(fraud_rate=fraud_rate)
    
    try:
        async with async_session_factory() as session:
            print("📊 Generating customers and accounts...")
            
            customers_data = []
            accounts_data = []
            
            for i in range(num_customers):
                customer_data = generator.generate_customer()
                customer = Customer(**customer_data)
                session.add(customer)
                customers_data.append(customer_data)
                
                # Create 1-2 accounts per customer
                num_accounts = random.randint(1, 2)
                for _ in range(num_accounts):
                    account_data = generator.generate_account(customer_data['customer_id'])
                    account = Account(**account_data)
                    session.add(account)
                    accounts_data.append(account_data)
                
                if (i + 1) % 100 == 0:
                    print(f"  Created {i + 1} customers...")
            
            await session.flush()
            print(f"✓ Created {num_customers} customers and {len(accounts_data)} accounts")
            print()
            
            print("💳 Generating transactions...")
            transactions_per_account = num_transactions // len(accounts_data)
            start_date = datetime.now() - timedelta(days=90)
            
            total_generated = 0
            fraud_count = 0
            
            for i, account_data in enumerate(accounts_data):
                # Find customer country for this account
                customer_data = next(c for c in customers_data if c['customer_id'] == account_data['customer_id'])
                
                transactions = generator.generate_transactions(
                    account_data['account_id'],
                    customer_data['country'],
                    transactions_per_account,
                    start_date
                )
                
                for txn_data in transactions:
                    transaction = Transaction(**txn_data)
                    session.add(transaction)
                    if txn_data['is_fraudulent']:
                        fraud_count += 1
                
                total_generated += len(transactions)
                
                if (i + 1) % 50 == 0:
                    print(f"  Generated {total_generated} transactions...")
                    await session.flush()
            
            await session.commit()
            
            print(f"✓ Created {total_generated} transactions")
            print(f"  Normal: {total_generated - fraud_count}")
            print(f"  Fraudulent: {fraud_count} ({fraud_count/total_generated*100:.1f}%)")
            print()
            
            print("=" * 60)
            print("✅ Synthetic data generation completed!")
            print("=" * 60)
            
    except Exception as e:
        print(f"❌ Error generating synthetic data: {e}")
        raise
    finally:
        await engine.dispose()


def main():
    parser = argparse.ArgumentParser(description='Generate synthetic banking transaction data')
    parser.add_argument('--customers', type=int, default=500, help='Number of customers to generate')
    parser.add_argument('--transactions', type=int, default=10000, help='Number of transactions to generate')
    parser.add_argument('--fraud-rate', type=float, default=0.03, help='Fraud rate (0.0 to 1.0)')
    parser.add_argument('--seed', type=int, default=42, help='Random seed for reproducibility')
    
    args = parser.parse_args()
    
    # Set seeds
    Faker.seed(args.seed)
    random.seed(args.seed)
    
    # Generate data
    asyncio.run(create_synthetic_data(
        num_customers=args.customers,
        num_transactions=args.transactions,
        fraud_rate=args.fraud_rate
    ))


if __name__ == "__main__":
    main()
