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
            'customer_reference': 'synthetic-' + fake.uuid4(),
            'first_name': fake.first_name(),
            'last_name': fake.last_name(),
            'email': fake.email(),
            'phone': fake.phone_number(),
            'country_code': random.choice(self.countries),
            'city': fake.city(),
            'registration_date': fake.date_time_between(start_date='-2y', end_date='now'),
        }
    
    def generate_account(self, customer_id: str) -> Dict:
        """Generate a bank account"""
        account_types = ['checking', 'savings', 'credit']
        return {
            'account_reference': 'synthetic-' + fake.uuid4(),
            'customer_id': customer_id,
            'account_number': fake.bban(),
            'account_type': random.choice(account_types),
            'current_balance': round(random.uniform(100, 50000), 2),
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
            'transaction_id': 'synthetic-' + fake.uuid4(),
            'sender_account_id': account_id,
            'transaction_type': random.choice(self.transaction_types),
            'amount': amount,
            'currency': 'USD',
            'merchant_name': random.choice(self.merchants),
            'merchant_category': random.choice(['retail', 'food', 'travel', 'online', 'services']),
            'transaction_timestamp': timestamp,
            'channel': random.choice(['card_present', 'card_not_present']),
            'transaction_country': customer_country if random.random() > 0.05 else random.choice(self.countries),
            'transaction_city': fake.city(),
            'device_id': fake.uuid4() if random.random() > 0.3 else None,
            'ip_address': '192.0.2.1',
            'status': 'completed',
            'is_fraud': False,
            'metadata_json': {'synthetic': True},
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
            'transaction_id': 'synthetic-' + fake.uuid4(),
            'sender_account_id': account_id,
            'transaction_type': random.choice(['purchase', 'withdrawal']),
            'amount': amount,
            'currency': 'USD',
            'merchant_name': random.choice(self.merchants),
            'merchant_category': random.choice(['retail', 'online', 'travel']),
            'transaction_timestamp': timestamp,
            'channel': 'card_not_present' if pattern == 'card_not_present' else random.choice(['card_present', 'card_not_present']),
            'transaction_country': customer_country if pattern != 'foreign_country' else random.choice(self.countries),
            'transaction_city': fake.city(),
            'device_id': None if pattern == 'card_not_present' else fake.uuid4(),
            'ip_address': '192.0.2.1',
            'status': 'completed',
            'is_fraud': True,
            'metadata_json': {'synthetic': True},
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
        elapsed = max(0, (datetime.now() - start_date).total_seconds())
        timestamps = sorted(start_date + timedelta(seconds=random.random() * elapsed) for _ in range(count))
        for current_date in timestamps:
            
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
    if not settings.is_testing:
        raise ValueError("Synthetic generation requires ENVIRONMENT=testing on an isolated database")
    if not (num_customers > 0 and num_transactions > 0 and 0 <= fraud_rate <= 1):
        raise ValueError("Positive customer/transaction counts and fraud rate between 0 and 1 are required")
    print("=" * 60)
    print("Finomaly - Synthetic Data Generator")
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
            
            accounts_data = []
            for _ in range(num_customers):
                customer_data = generator.generate_customer()
                customer = Customer(**customer_data)
                session.add(customer)
                await session.flush()
                for _ in range(random.randint(1, 2)):
                    account_data = generator.generate_account(customer.id)
                    account_data["available_balance"] = account_data["current_balance"]
                    account = Account(**account_data)
                    session.add(account)
                    await session.flush()
                    accounts_data.append((account.id, customer_data["country_code"]))

            start_date = datetime.now() - timedelta(days=90)
            quotient, remainder = divmod(num_transactions, len(accounts_data))
            total_generated = 0
            fraud_count = 0
            for i, (account_id, country) in enumerate(accounts_data):
                count = quotient + int(i < remainder)
                transactions = generator.generate_transactions(account_id, country, count, start_date)
                for txn_data in transactions:
                    session.add(Transaction(**txn_data))
                    fraud_count += int(txn_data["is_fraud"])
                total_generated += len(transactions)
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
    
    parser.add_argument('--confirm-synthetic', action='store_true',
                        help='Confirm this is an isolated test database, never production')
    args = parser.parse_args()
    if not args.confirm_synthetic or not settings.is_testing:
        parser.error("Use --confirm-synthetic and ENVIRONMENT=testing with a dedicated synthetic database.")
    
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
