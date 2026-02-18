from pydantic import BaseModel, field_validator
from typing import Optional


# --- Icon schemas ---

class IconBase(BaseModel):
    name: str
    filename: str


class IconResponse(IconBase):
    id: int

    class Config:
        from_attributes = True


# --- Category schemas ---

class CategoryBase(BaseModel):
    name: str
    display_order: int = 0


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    display_order: Optional[int] = None


class CategoryResponse(CategoryBase):
    id: int

    class Config:
        from_attributes = True


# --- Item schemas ---

class ItemBase(BaseModel):
    name: str
    icon_id: Optional[int] = None
    url: str
    ip_address: str
    category_id: Optional[int] = None
    display_order: int = 0

    @field_validator('url')
    @classmethod
    def url_must_have_scheme(cls, v: str) -> str:
        if not v.startswith(('http://', 'https://')):
            raise ValueError("L'URL doit commencer par http:// ou https://")
        return v


class ItemCreate(ItemBase):
    pass


class ItemUpdate(BaseModel):
    name: Optional[str] = None
    icon_id: Optional[int] = None
    url: Optional[str] = None
    ip_address: Optional[str] = None
    category_id: Optional[int] = None
    display_order: Optional[int] = None

    @field_validator('url')
    @classmethod
    def url_must_have_scheme(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.startswith(('http://', 'https://')):
            raise ValueError("L'URL doit commencer par http:// ou https://")
        return v


class ItemResponse(ItemBase):
    id: int

    class Config:
        from_attributes = True
