"""
/api/v1/listings  — Listing CRUD endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db, ListingDB
from app.models.schemas import ListingCreate, ListingOut
from app.ml.predictor import predictor

router = APIRouter(prefix="/listings", tags=["Listings"])


@router.post("/", response_model=ListingOut, status_code=201)
def create_listing(payload: ListingCreate, db: Session = Depends(get_db)):
    """Create a new listing and auto-predict its price."""
    pred = predictor.predict(payload.model_dump())
    listing = ListingDB(
        **payload.model_dump(),
        predicted_price=pred["predicted_price_usd"],
    )
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return listing


@router.get("/", response_model=List[ListingOut])
def get_listings(
    city: Optional[str] = Query(None),
    room_type: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """List all stored listings with optional filters."""
    q = db.query(ListingDB)
    if city:
        q = q.filter(ListingDB.city == city)
    if room_type:
        q = q.filter(ListingDB.room_type == room_type)
    if min_price is not None:
        q = q.filter(ListingDB.actual_price >= min_price)
    if max_price is not None:
        q = q.filter(ListingDB.actual_price <= max_price)
    return q.offset(skip).limit(limit).all()


@router.get("/{listing_id}", response_model=ListingOut)
def get_listing(listing_id: int, db: Session = Depends(get_db)):
    listing = db.query(ListingDB).filter(ListingDB.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    return listing


@router.delete("/{listing_id}", status_code=204)
def delete_listing(listing_id: int, db: Session = Depends(get_db)):
    listing = db.query(ListingDB).filter(ListingDB.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    db.delete(listing)
    db.commit()
