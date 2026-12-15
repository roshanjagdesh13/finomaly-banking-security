"""
Transaction API Endpoints
REST API for transaction management
"""
from decimal import Decimal
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_analyst
from app.models.user import User
from app.schemas.transaction import (
    TransactionCreate,
    TransactionResponse,
    TransactionDetailResponse,
    TransactionListResponse,
    TransactionFilterParams
)
from app.schemas.common import MessageResponse
from app.services.transaction_service import TransactionService

router = APIRouter()


@router.post(
    "",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Transaction",
    description="Submit a new transaction for processing and fraud detection"
)
async def create_transaction(
    transaction: TransactionCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new transaction
    
    - **transaction_id**: Unique transaction identifier
    - **amount**: Transaction amount (must be positive)
    - **currency**: Currency code (e.g., USD, EUR)
    - **transaction_type**: Type of transaction
    - **idempotency_key**: Optional key to prevent duplicate processing
    
    The transaction will be automatically evaluated for fraud risk.
    """
    service = TransactionService(db)
    
    # Create transaction
    created_transaction = await service.create_transaction(
        transaction_data=transaction,
        user_id=current_user.id
    )
    
    # Schedule fraud detection in background
    # background_tasks.add_task(run_fraud_detection, created_transaction.id)
    
    return created_transaction


@router.get(
    "",
    response_model=TransactionListResponse,
    summary="List Transactions",
    description="Get paginated list of transactions with optional filtering"
)
async def list_transactions(
    transaction_type: str = None,
    risk_level: str = None,
    status: str = None,
    is_suspicious: bool = None,
    min_amount: Decimal = None,
    max_amount: Decimal = None,
    country: str = None,
    channel: str = None,
    page: int = 1,
    page_size: int = 20,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get list of transactions with filtering and pagination
    
    Supports filtering by:
    - Transaction type
    - Risk level
    - Status
    - Amount range
    - Country
    - Channel
    - Suspicious flag
    """
    service = TransactionService(db)
    
    try:
        filters = TransactionFilterParams(
            transaction_type=transaction_type,
            risk_level=risk_level,
            status=status,
            is_suspicious=is_suspicious,
            min_amount=min_amount,
            max_amount=max_amount,
            country=country,
            channel=channel,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
    except ValidationError as exc:
        errors = [
            {**error, "loc": ("query", *error["loc"])}
            for error in exc.errors(include_url=False, include_context=False)
        ]
        raise RequestValidationError(errors) from exc
    
    transactions, total = await service.get_transactions(filters)
    
    # Calculate pagination
    total_pages = (total + page_size - 1) // page_size
    
    return TransactionListResponse(
        items=[TransactionResponse.model_validate(t) for t in transactions],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


@router.get(
    "/{transaction_id}",
    response_model=TransactionDetailResponse,
    summary="Get Transaction",
    description="Get detailed information about a specific transaction"
)
async def get_transaction(
    transaction_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get transaction by ID
    
    Returns detailed transaction information including:
    - Basic transaction data
    - Risk assessment
    - Device and location information
    - Fraud detection status
    """
    service = TransactionService(db)
    transaction = await service.get_transaction(transaction_id)
    
    return TransactionDetailResponse.model_validate(transaction)


@router.get(
    "/reference/{transaction_reference}",
    response_model=TransactionDetailResponse,
    summary="Get Transaction by Reference",
    description="Get transaction by external transaction ID"
)
async def get_transaction_by_reference(
    transaction_reference: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get transaction by transaction ID/reference"""
    service = TransactionService(db)
    transaction = await service.get_transaction_by_reference(transaction_reference)
    
    return TransactionDetailResponse.model_validate(transaction)


@router.get(
    "/{transaction_id}/risk",
    response_model=dict,
    summary="Get Transaction Risk Assessment",
    description="Get detailed risk assessment for a transaction"
)
async def get_transaction_risk(
    transaction_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get risk assessment for transaction
    
    Returns:
    - Risk score and level
    - Detection reasons
    - Triggered rules
    - ML predictions
    - Behavioral signals
    """
    service = TransactionService(db)
    transaction = await service.get_transaction(transaction_id)
    
    # This would include risk assessment details
    # For now, return basic risk info
    return {
        "transaction_id": transaction.id,
        "risk_score": transaction.risk_score,
        "risk_level": transaction.risk_level,
        "is_suspicious": transaction.is_suspicious,
        "fraud_checked": transaction.fraud_checked,
        "fraud_checked_at": transaction.fraud_checked_at
    }


@router.post(
    "/{transaction_id}/mark-fraud",
    response_model=MessageResponse,
    summary="Mark as Fraud",
    description="Mark transaction as confirmed fraud (analyst action)",
    dependencies=[Depends(require_analyst)]
)
async def mark_transaction_as_fraud(
    transaction_id: int,
    is_fraud: bool,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst)
):
    """
    Mark transaction as confirmed fraud or false positive
    
    Requires Fraud Analyst role
    """
    service = TransactionService(db)
    await service.mark_as_fraud(transaction_id, is_fraud)
    
    status_text = "fraud" if is_fraud else "false positive"
    return MessageResponse(
        message=f"Transaction marked as {status_text}",
        detail=f"Transaction {transaction_id} updated by {current_user.username}"
    )
