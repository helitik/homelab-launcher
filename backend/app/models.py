from sqlalchemy import Column, Integer, String, ForeignKey

from .database import Base


class Icon(Base):
    __tablename__ = "icons"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    filename = Column(String(255), nullable=False, unique=True)


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    display_order = Column(Integer, nullable=False, default=0)


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    icon_id = Column(Integer, ForeignKey("icons.id", ondelete="RESTRICT"), nullable=False)
    url = Column(String(500), nullable=False)
    ip_address = Column(String(45), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    display_order = Column(Integer, nullable=False, default=0)
