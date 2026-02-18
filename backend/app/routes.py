import os
import re

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from .database import get_db
from .models import Item, Category, Icon
from .schemas import (
    ItemCreate, ItemUpdate, ItemResponse,
    CategoryCreate, CategoryUpdate, CategoryResponse,
    IconResponse,
)
from .config import ICONS_DIR

router = APIRouter(prefix="/api")

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif"}
MAX_FILE_SIZE = 2 * 1024 * 1024  # 2 MB


# --- Items ---

@router.get("/items", response_model=list[ItemResponse])
def list_items(db: Session = Depends(get_db)):
    return db.query(Item).order_by(Item.display_order, Item.id).all()


@router.put("/items/reorder")
def reorder_items(order: list[int], db: Session = Depends(get_db)):
    for position, item_id in enumerate(order):
        item = db.query(Item).filter(Item.id == item_id).first()
        if item:
            item.display_order = position + 1
    db.commit()
    return {"ok": True}


@router.post("/items", response_model=ItemResponse, status_code=201)
def create_item(item: ItemCreate, db: Session = Depends(get_db)):
    db_item = Item(**item.model_dump())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item


@router.put("/items/{item_id}", response_model=ItemResponse)
def update_item(item_id: int, item: ItemUpdate, db: Session = Depends(get_db)):
    db_item = db.query(Item).filter(Item.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    update_data = item.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_item, key, value)
    db.commit()
    db.refresh(db_item)
    return db_item


@router.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int, db: Session = Depends(get_db)):
    db_item = db.query(Item).filter(Item.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    db.delete(db_item)
    db.commit()


# --- Categories ---

@router.get("/categories", response_model=list[CategoryResponse])
def list_categories(db: Session = Depends(get_db)):
    return db.query(Category).order_by(Category.display_order, Category.id).all()


@router.post("/categories", response_model=CategoryResponse, status_code=201)
def create_category(category: CategoryCreate, db: Session = Depends(get_db)):
    db_cat = Category(**category.model_dump())
    db.add(db_cat)
    db.commit()
    db.refresh(db_cat)
    return db_cat


@router.put("/categories/reorder")
def reorder_categories(order: list[int], db: Session = Depends(get_db)):
    for position, cat_id in enumerate(order):
        cat = db.query(Category).filter(Category.id == cat_id).first()
        if cat:
            cat.display_order = position + 1
    db.commit()
    return {"ok": True}


@router.put("/categories/{category_id}", response_model=CategoryResponse)
def update_category(category_id: int, category: CategoryUpdate, db: Session = Depends(get_db)):
    db_cat = db.query(Category).filter(Category.id == category_id).first()
    if not db_cat:
        raise HTTPException(status_code=404, detail="Category not found")
    update_data = category.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_cat, key, value)
    db.commit()
    db.refresh(db_cat)
    return db_cat


@router.delete("/categories/{category_id}", status_code=204)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    db_cat = db.query(Category).filter(Category.id == category_id).first()
    if not db_cat:
        raise HTTPException(status_code=404, detail="Category not found")
    db.delete(db_cat)
    db.commit()


# --- Icons ---

@router.get("/icons", response_model=list[IconResponse])
def list_icons(db: Session = Depends(get_db)):
    return db.query(Icon).order_by(Icon.name).all()


@router.post("/icons", response_model=IconResponse, status_code=201)
async def create_icon(
    name: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    # Validate name
    name = name.strip()
    if not name or len(name) > 100:
        raise HTTPException(status_code=400, detail="Name must be between 1 and 100 characters")

    # Validate MIME type
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    # Validate extension
    _, ext = os.path.splitext(file.filename or "")
    ext = ext.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Allowed extensions: {', '.join(sorted(ALLOWED_EXTENSIONS))}")

    # Validate file size
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File size must not exceed 2 MB")

    # Sanitize filename from name
    sanitized = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
    filename = f"{sanitized}{ext}"

    # Check duplicate filename
    existing = db.query(Icon).filter(Icon.filename == filename).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"An icon with filename '{filename}' already exists")

    # Save file to disk
    os.makedirs(ICONS_DIR, exist_ok=True)
    dest = os.path.join(ICONS_DIR, filename)
    with open(dest, "wb") as f:
        f.write(content)

    # Save to DB
    db_icon = Icon(name=name, filename=filename)
    db.add(db_icon)
    db.commit()
    db.refresh(db_icon)
    return db_icon


@router.delete("/icons/{icon_id}", status_code=204)
def delete_icon(icon_id: int, db: Session = Depends(get_db)):
    db_icon = db.query(Icon).filter(Icon.id == icon_id).first()
    if not db_icon:
        raise HTTPException(status_code=404, detail="Icon not found")

    # Check if used by any items
    usage_count = db.query(Item).filter(Item.icon_id == icon_id).count()
    if usage_count > 0:
        raise HTTPException(status_code=409, detail=f"Icon is used by {usage_count} item(s)")

    # Delete file from disk
    filepath = os.path.join(ICONS_DIR, db_icon.filename)
    if os.path.isfile(filepath):
        os.remove(filepath)

    db.delete(db_icon)
    db.commit()
