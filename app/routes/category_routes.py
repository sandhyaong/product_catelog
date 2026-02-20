from fastapi import APIRouter, Depends
from app.db.database import db
from app.schemas.category_schema import CategoryCreate
from app.middleware.auth_middleware import require_roles

router = APIRouter()

@router.post("/")
async def create_category(
    category: CategoryCreate,
    user=Depends(require_roles("admin"))
):
    result = await db.categories.insert_one({
        "name": category.name
    })

    return {"message": "Category created", "id": str(result.inserted_id)}


@router.get("/")
async def list_categories():
    categories = []

    async for category in db.categories.find():
        categories.append({
            "id": str(category["_id"]),
            "name": category["name"]
        })

    return categories

@router.get("/with-count")
async def category_with_product_count():
    pipeline = [
        {
            "$lookup": {
                "from": "products",
                "localField": "name",
                "foreignField": "category",
                "as": "products"
            }
        },
        {
            "$project": {
                "name": 1,
                "product_count": {"$size": "$products"}
            }
        }
    ]

    result = []
    async for doc in db.categories.aggregate(pipeline):
        result.append({
            "id": str(doc["_id"]),
            "name": doc["name"],
            "product_count": doc["product_count"]
        })

    return result