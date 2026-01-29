from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List

from app.database.db_manager import db
from app.database.models import Product
from app.api.schemas import ProductResponse

app = FastAPI(title="Maddog API", version="1.0")

# Dependency to get DB session
async def get_db():
    async with db.session_factory() as session:
        yield session

@app.get("/")
async def root():
    return {"message": "Maddog Parser API is running! Go to /docs to see data."}

@app.get("/products", response_model=List[ProductResponse])
async def get_all_products(
    skip: int = 0, 
    limit: int = 20, 
    db_session: AsyncSession = Depends(get_db)
):
    """
    Returns a list of products. Pagination available via skip/limit.
    """
    stmt = select(Product).offset(skip).limit(limit).order_by(Product.id.desc())
    result = await db_session.execute(stmt)
    products = result.scalars().all()
    return products

@app.get("/products/category/{category_name}", response_model=List[ProductResponse])
async def get_products_by_category(
    category_name: str, 
    db_session: AsyncSession = Depends(get_db)
):
    """
    Search by category (e.g., 'Komputery PC')
    """
    stmt = select(Product).where(Product.category == category_name).limit(50)
    result = await db_session.execute(stmt)
    products = result.scalars().all()
    
    if not products:
        raise HTTPException(status_code=404, detail="Category not found or empty")
        
    return products

@app.get("/products/{model_slug}", response_model=ProductResponse)
async def get_one_product(
    model_slug: str,
    db_session: AsyncSession = Depends(get_db)
):
    """
    Get one product by its model (slug)
    """
    stmt = select(Product).where(Product.model == model_slug)
    result = await db_session.execute(stmt)
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
        
    return product