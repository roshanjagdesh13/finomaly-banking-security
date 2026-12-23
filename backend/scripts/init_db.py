"""
Database Initialization Script
Creates initial roles, permissions, and admin user
"""
import argparse
import asyncio
import getpass
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from pydantic import EmailStr, TypeAdapter

from app.core.config import settings
from app.core.security import get_password_hash, validate_password_strength
from app.core.database import async_session_maker, close_db, init_db
from app.models.user import User, Role, Permission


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
    
    names = [entry["name"] for entry in permissions_data]
    existing = await session.scalars(select(Permission).where(Permission.name.in_(names)))
    created_permissions = {permission.name: permission for permission in existing}
    for entry in permissions_data:
        if entry["name"] not in created_permissions:
            permission = Permission(**entry)
            session.add(permission)
            created_permissions[entry["name"]] = permission

    await session.flush()
    print(f"✓ Created {len(permissions_data)} permissions")
    
    return created_permissions


async def create_roles(session: AsyncSession, permissions_map: dict):
    """Create default roles with permissions"""
    print("Creating roles...")
    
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
    # Banking Operations Officer - Transaction monitoring
    operations_permissions = [
        "transactions:read",
        "alerts:read",
        "analytics:read",
    ]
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
    definitions = (
        ("admin", "Super Administrator", "Full system access with all permissions", list(permissions_map)),
        ("analyst", "Fraud Analyst", "Investigate suspicious transactions and manage fraud cases", analyst_permissions),
        ("operations", "Banking Operations Officer", "Monitor transactions and view alerts", operations_permissions),
        ("auditor", "Auditor", "Read-only access for compliance and reporting", auditor_permissions),
    )
    roles = {}
    for key, name, description, permissions in definitions:
        role = await session.scalar(select(Role).where(Role.name == name))
        if role is None:
            role = Role(name=name, description=description, is_system_role=True)
            role.permissions = [permissions_map[permission] for permission in permissions]
            session.add(role)
        elif not role.is_system_role:
            raise ValueError(f"Non-system role already uses reserved name: {name}")
        roles[key] = role
    await session.flush()
    return roles


async def initialize_database(username: str, email: str, password: str) -> bool:
    """Bootstrap a new database; never promote or replace an existing user."""
    if settings.is_production:
        raise ValueError("This bootstrap is for local review databases only; use managed migrations and provisioning for production.")
    username = username.strip()
    if not username or len(username) > 100:
        raise ValueError("Admin username must be 1–100 characters.")
    email = TypeAdapter(EmailStr).validate_python(email.strip()).lower()
    valid, reason = validate_password_strength(password)
    if not valid:
        raise ValueError(reason)
    await init_db()
    async with async_session_maker() as session:
        existing = list(await session.scalars(
            select(User).options(selectinload(User.roles)).where(
                or_(User.username == username, User.email == email)
            )
        ))
        if existing:
            if (len(existing) == 1 and existing[0].username == username
                    and existing[0].email == email and existing[0].is_admin
                    and existing[0].is_active):
                return False
            raise ValueError("The username or email is already in use. No account was changed.")

        permissions = await create_permissions(session)
        roles = await create_roles(session, permissions)
        admin = User(
            email=email,
            username=username,
            hashed_password=get_password_hash(password),
            first_name="Local",
            last_name="Administrator",
            is_active=True,
            is_verified=True,
        )
        admin.roles.append(roles["admin"])
        session.add(admin)
        await session.commit()
        return True


async def main() -> None:
    parser = argparse.ArgumentParser(description="Set up Finomaly and create one explicitly named local administrator.")
    parser.add_argument("--username", required=True)
    parser.add_argument("--email", required=True)
    args = parser.parse_args()
    supplied = os.environ.get("FINOMALY_BOOTSTRAP_PASSWORD")
    if supplied is None and not sys.stdin.isatty():
        parser.error("Use an interactive terminal or supply FINOMALY_BOOTSTRAP_PASSWORD securely.")
    password = supplied if supplied is not None else getpass.getpass("Choose an administrator password: ")
    try:
        created = await initialize_database(args.username, args.email, password)
        print("Administrator created." if created else "Administrator already exists; no changes made.")
    except ValueError as exc:
        parser.exit(2, f"Bootstrap stopped: {exc}\n")
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(main())
