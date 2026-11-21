"""
Seed Test Data Script
Generates test customers and accounts for development
"""
import asyncio
import sys
from pathlib import Path
from decimal import Decimal
from datetime import datetime
import random

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.config import settings
from app.models.customer import Customer, Account


async def generate_customers_and_accounts(session: AsyncSession, count: int = 50):
    """Generate test customers with accounts"""
    print(f"Generating {count} test customers with accounts...")
    
    first_names = ["John", "Jane", "Michael", "Sarah", "David", "Emily", "Robert", "Lisa", "James", "Mary"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez"]
    countries = ["USA", "GBR", "CAN", "AUS", "DEU", "FRA"]
    cities = ["New York", "London", "Toronto", "Sydney", "Berlin", "Paris"]
    
    customers_created = 0
    accounts_created = 0
    
    for i in range(1, count + 1):
        first_name = random.choice(first_names)
        last_name = random.choice(last_names)
        country = random.choice(countries)
        city = random.choice(cities)
        
        # Create customer
        customer = Customer(
            customer_reference=f"CUST{str(i).zfill(6)}",
            first_name=first_name,
            last_name=last_name,
            email=f"{first_name.lower()}.{last_name.lower()}{i}@example.com",
            phone=f"+1{random.randint(1000000000, 9999999999)}",
            status="active",
            kyc_verified=True,
            risk_rating="low",
            registration_date=datetime.utcnow(),
            registration_channel="online",
            country_code=country,
            city=city
        )
        session.add(customer)
        await session.flush()
        customers_created += 1
        
        # Create 1-2 accounts per customer
        num_accounts = random.randint(1, 2)
        for j in range(num_accounts):
            account_suffix = f"{str(i).zfill(6)}{j+1}"
            account_type = random.choice(["checking", "savings"])
            
            account = Account(
                account_number=f"ACC{account_suffix}",
                account_reference=f"REF{account_suffix}",
                customer_id=customer.id,
                account_type=account_type,
                currency="USD",
                status="active",
                current_balance=Decimal(random.uniform(1000, 100000)).quantize(Decimal("0.01")),
                available_balance=Decimal(random.uniform(1000, 100000)).quantize(Decimal("0.01")),
                opened_at=datetime.utcnow(),
                daily_transaction_limit=Decimal("50000.00"),
                monthly_transaction_limit=Decimal("500000.00")
            )
            session.add(account)
            accounts_created += 1
    
    await session.flush()
    
    print(f"✓ Created {customers_created} customers")
    print(f"✓ Created {accounts_created} accounts")


async def seed_test_data():
    """Main seeding function"""
    print("=" * 60)
    print("BankShield AI - Seeding Test Data")
    print("=" * 60)
    print()
    
    # Create async engine
    database_url = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(database_url, echo=False)
    
    # Create async session factory
    async_session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    try:
        async with async_session_factory() as session:
            # Generate test data
            await generate_customers_and_accounts(session, count=50)
            
            # Commit all changes
            await session.commit()
            print()
        
        print("=" * 60)
        print("✅ Test data seeding completed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Error during seeding: {e}")
        raise
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_test_data())
