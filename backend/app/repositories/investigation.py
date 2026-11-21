"""
Investigation Repositories
Database operations for investigations, notes, and evidence
"""
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy import select, and_, desc, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.investigation import Investigation, InvestigationNote, InvestigationEvidence
from app.repositories.base import BaseRepository


class InvestigationRepository(BaseRepository[Investigation]):
    """Repository for investigation operations"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(Investigation, db)
    
    async def get(self, id: int) -> Optional[Investigation]:
        """Get investigation with relationships loaded"""
        result = await self.db.execute(
            select(Investigation)
            .options(
                selectinload(Investigation.alert),
                selectinload(Investigation.notes),
                selectinload(Investigation.evidence)
            )
            .where(Investigation.id == id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_case_number(self, case_number: str) -> Optional[Investigation]:
        """Get investigation by case number"""
        result = await self.db.execute(
            select(Investigation)
            .options(
                selectinload(Investigation.alert),
                selectinload(Investigation.notes),
                selectinload(Investigation.evidence)
            )
            .where(Investigation.case_number == case_number)
        )
        return result.scalar_one_or_none()
    
    async def get_investigations_paginated(
        self,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None
    ) -> Tuple[List[Investigation], int]:
        """Get paginated investigations with filtering"""
        query = select(Investigation).options(
            selectinload(Investigation.alert),
            selectinload(Investigation.assigned_analyst)
        )
        count_query = select(func.count()).select_from(Investigation)
        
        # Apply filters
        if filters:
            conditions = []
            
            if filters.get("status"):
                conditions.append(Investigation.status == filters["status"])
            
            if filters.get("priority"):
                conditions.append(Investigation.priority == filters["priority"])
            
            if filters.get("assigned_to"):
                conditions.append(Investigation.assigned_to == filters["assigned_to"])
            
            if filters.get("investigation_type"):
                conditions.append(Investigation.investigation_type == filters["investigation_type"])
            
            if conditions:
                query = query.where(and_(*conditions))
                count_query = count_query.where(and_(*conditions))
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar_one()
        
        # Apply sorting
        query = query.order_by(desc(Investigation.opened_at))
        
        # Apply pagination
        skip = (page - 1) * page_size
        query = query.offset(skip).limit(page_size)
        
        # Execute query
        result = await self.db.execute(query)
        investigations = list(result.scalars().all())
        
        return investigations, total
    
    async def get_open_investigations(self, limit: int = 100) -> List[Investigation]:
        """Get open investigations"""
        result = await self.db.execute(
            select(Investigation)
            .where(Investigation.status.in_(['open', 'in_progress', 'escalated']))
            .order_by(desc(Investigation.opened_at))
            .limit(limit)
        )
        return list(result.scalars().all())


class InvestigationNoteRepository(BaseRepository[InvestigationNote]):
    """Repository for investigation notes"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(InvestigationNote, db)
    
    async def get_by_investigation(
        self,
        investigation_id: int
    ) -> List[InvestigationNote]:
        """Get all notes for an investigation"""
        result = await self.db.execute(
            select(InvestigationNote)
            .options(selectinload(InvestigationNote.author))
            .where(InvestigationNote.investigation_id == investigation_id)
            .order_by(InvestigationNote.created_at)
        )
        return list(result.scalars().all())


class InvestigationEvidenceRepository(BaseRepository[InvestigationEvidence]):
    """Repository for investigation evidence"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(InvestigationEvidence, db)
    
    async def get_by_investigation(
        self,
        investigation_id: int
    ) -> List[InvestigationEvidence]:
        """Get all evidence for an investigation"""
        result = await self.db.execute(
            select(InvestigationEvidence)
            .options(selectinload(InvestigationEvidence.collector))
            .where(InvestigationEvidence.investigation_id == investigation_id)
            .order_by(InvestigationEvidence.collected_at)
        )
        return list(result.scalars().all())
