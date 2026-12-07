"""Kyrgyzstan Solution Center endpoints."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.ai_assistant import serialize_solution
from app.database import get_db
from app.models import Solution
from app.schemas import SolutionOut

router = APIRouter(prefix="/api/solutions", tags=["solutions"])


@router.get("", response_model=list[SolutionOut])
def list_solutions(
    country_code: str = Query(default="KG"),
    category: Optional[str] = Query(default=None),
    venue_type: Optional[str] = Query(default=None),
    effort_level: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Solution).filter(Solution.country_code == country_code.upper())
    if category:
        query = query.filter(Solution.category == category)
    if venue_type:
        query = query.filter(Solution.venue_type == venue_type)
    if effort_level:
        query = query.filter(Solution.effort_level == effort_level)

    rows = query.order_by(Solution.id.asc()).all()
    items = [serialize_solution(s) for s in rows]

    if q and q.strip():
        needle = q.strip().lower()
        items = [
            s
            for s in items
            if needle in s.title_ky.lower()
            or needle in s.title_ru.lower()
            or needle in s.title_en.lower()
            or needle in s.summary_ky.lower()
            or needle in s.summary_ru.lower()
            or needle in s.summary_en.lower()
            or needle in s.local_context_ky.lower()
            or needle in s.local_context_ru.lower()
            or needle in s.local_context_en.lower()
        ]
    return items


@router.get("/{solution_id}", response_model=SolutionOut)
def get_solution(solution_id: int, db: Session = Depends(get_db)):
    sol = db.get(Solution, solution_id)
    if not sol:
        raise HTTPException(status_code=404, detail="Solution not found.")
    return serialize_solution(sol)
