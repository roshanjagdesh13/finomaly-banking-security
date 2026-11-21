"""
Database Initialization Script
Creates initial roles, permissions, and admin user
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.security import get_password_hash
from app.core.database import Base
from app.models.user import User, Role, Permission


async def create_tables(engine):
    """Create all database tables"""
    print("Creating database tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✓ Tables created successfully")


async def create_permissions(session: AsyncSession):
    """Create default permissions"""
    print("Creating permissions...")
    
    permissions_data = [
        # Transaction permissions
        {"name": "transactions:read", "resource": "transactions", "action": "read", "description": "View transactions"},
        {"name": "transactions:create", "resource": "transactions", "action": "create", "description": "Create transactions"},
        {"name": "transactions:update", "resource": "transactions", "action": "update", "description": "Update transactions"},
        
        # Alert permissions
        {"name": "alerts:read", "resource": "alerts", "action": "read", "description": "View fraud alerts"},
        {"name": "alerts:investigate", "resource": "alerts", "action": "investigate", "description": "Investigate alerts"},
        {"name": "alerts:resolve", "resource": "alerts", "action": "resolve", "description": "Resolve alerts"},
        
        # Investigation permissions
        {"name": "investigations:read", "resource": "investigations", "action": "read", "description": "View investigations"},
        {"name": "investigations:create", "resource": "investigations", "action": "create", "description": "Create investigations"},
        {"name": "investigations:update", "resource": "investigations", "action": "update", "description": "Update investigations"},
        
        # Rule permissions
        {"name": "rules:read", "resource": "rules", "action": "read", "description": "View fraud rules"},
        {"name": "rules:create", "resource": "rules", "action": "create", "description": "Create fraud rules"},
        {"name": "rules:update", "resource": "rules", "action": "update", "description": "Update fraud rules"},
        {"name": "rules:delete", "resource": "rules", "action": "delete", "description": "Delete fraud rules"},
        
        # ML Model permissions
        {"name": "ml_models:read", "resource": "ml_models", "action": "read", "description": "View ML models"},
        {"name": "ml_models:train", "resource": "ml_models", "action": "train", "description": "Train ML models"},
        {"name": "ml_models:deploy", "resource": "ml_models", "action": "deploy", "description": "Deploy ML models"},
        
        # User management permissions
        {"name": "users:read", "resource": "users", "action": "read", "description": "View users"},
        {"name": "users:create", "resource": "users", "action": "create", "description": "Create users"},
        {"name": "users:update", "resource": "users", "action": "update", "description": "Update users"},
        {"name": "users:delete", "resource": "users", "action": "delete", "description": "Delete users"},
        
        # Analytics permissions
        {"name": "analytics:read", "resource": "analytics", "action": "read", "description": "View analytics"},
        {"name": "reports:generate", "resource": "reports", "action": "generate", "description": "Generate reports"},
        
        # Audit permissions
        {"name": "audit_logs:read", "resource": "audit_logs", "action": "read", "description": "View audit logs"},
    ]
    
    created_permissions = {}
    for perm_data in permissions_data:
        permission = Permission(**perm_data)
        session.add(permission)
        created_permissions[perm_data["name"]] = permission
    
    await session.flush()
    print(f"✓ Created {len(permissions_data)} permissions")
    
    return created_permissions


async def create_roles(session: AsyncSession, permissions_map: dict):
    """Create default roles with permissions"""
    print("Creating roles...")
    
    # Super Administrator - Full access
    admin_role = Role(
        name="Super Administrator",
        description="Full system access with all permissions",
        is_system_role=True
    )
    admin_role.permissions = list(permissions_map.values())
    session.add(admin_role)
    
    # Fraud Analyst - Investigation and alert management
    analyst_permissions = [
        "transactions:read",
        "alerts:read",
        "alerts:investigate",
        "alerts:resolve",
        "investigations:read",
        "investigations:create",
        "investigations:update",
        "rules:read",
        "ml_models:read",
        "analytics:read",
    ]
    analyst_role = Role(
        name="Fraud Analyst",
        description="Investigate suspicious transactions and manage fraud cases",
        is_system_role=True
    )
    analyst_role.permissions = [permissions_map[p] for p in analyst_permissions if p in permissions_map]
    session.add(analyst_role)
    
    # Banking Operations Officer - Transaction monitoring
    operations_permissions = [
        "transactions:read",
        "alerts:read",
        "analytics:read",
    ]
    operations_role = Role(
        name="Banking Operations Officer",
        description="Monitor transactions and view alerts",
        is_system_role=True
    )
    operations_role.permissions = [permissions_map[p] for p in operations_permissions if p in permissions_map]
    session.add(operations_role)
    
    # Auditor - Read-only access for compliance
    auditor_permissions = [
        "transactions:read",
        "alerts:read",
        "investigations:read",
        "rules:read",
        "audit_logs:read",
        "analytics:read",
        "reports:generate",
    ]
    auditor_role = Role(
        name="Auditor",
        description="Read-only access for compliance and reporting",
        is_system_role=True
    )
    auditor_role.permissions = [permissions_map[p] for p in auditor_permissions if p in permissions_map]
    session.add(auditor_role)
    
    await session.flush()
    print("✓ Created 4 roles")
    
    return {
        "admin": admin_role,
        "analyst": analyst_role,
        "operations": operations_role,
        "auditor": auditor_role
    }


async def create_admin_user(session: AsyncSession, admin_role: Role):
    """Create default admin user"""
    print("Creating admin user...")
    
    admin_email = "admin@bankshield.ai"
    admin_username = "admin"
    admin_password = "BankShield2024!Admin"  # Change this in production!
    
    admin_user = User(
        email=admin_email,
        username=admin_username,
        hashed_password=get_password_hash(admin_password),
        first_name="System",
        last_name="Administrator",
        is_active=True,
        is_verified=True,
    )
    admin_user.roles.append(admin_role)
    
    session.add(admin_user)
    await session.flush()
    
    print(f"✓ Created admin user")
    print(f"  Email: {admin_email}")
    print(f"  Username: {admin_username}")
    print(f"  Password: {admin_password}")
    print(f"  ⚠️  IMPORTANT: Change the admin password after first login!")


async def create_demo_analyst(session: AsyncSession, analyst_role: Role):
    """Create demo analyst user"""
    print("Creating demo analyst...")
    
    analyst = User(
        email="analyst@bankshield.ai",
        username="fraud_analyst",
        hashed_password=get_password_hash("Analyst2024!"),
        first_name="Jane",
        last_name="Smith",
        is_active=True,
        is_verified=True,
    )
    analyst.roles.append(analyst_role)
    
    session.add(analyst)
    await session.flush()
    
    print("✓ Created demo analyst user")
    print(f"  Email: analyst@bankshield.ai")
    print(f"  Username: fraud_analyst")


async def initialize_database():
    """Main initialization function"""
    print("=" * 60)
    print("BankShield AI - Database Initialization")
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
        # Create tables
        await create_tables(engine)
        print()
        
        # Create initial data in a session
        async with async_session_factory() as session:
            # Create permissions
            permissions_map = await create_permissions(session)
            print()
            
            # Create roles
            roles_map = await create_roles(session, permissions_map)
            print()
            
            # Create admin user
            await create_admin_user(session, roles_map["admin"])
            print()
            
            # Create demo analyst
            await create_demo_analyst(session, roles_map["analyst"])
            print()
            
            # Commit all changes
            await session.commit()
        
        print("=" * 60)
        print("✅ Database initialization completed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Error during initialization: {e}")
        raise
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(initialize_database())
