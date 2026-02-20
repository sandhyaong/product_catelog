from fastapi import APIRouter, Depends, HTTPException
from app.db.database import db
from app.schemas.product_schema import ProductCreate, ProductUpdate
from app.middleware.auth_middleware import require_roles
from datetime import datetime
from bson import ObjectId
from app.services.audit_service import log_action

router = APIRouter()

# CREATE PRODUCT (Admin Only)
@router.post("/")
async def create_product(
    product: ProductCreate,
    user=Depends(require_roles("admin"))
):
    product_dict = product.dict()
    product_dict.update({
        "created_at": datetime.utcnow(),
        "is_deleted": False
    })

    result = await db.products.insert_one(product_dict)
    await log_action(
    user.get("sub"),
    "CREATE",
    "PRODUCT",
    str(result.inserted_id),
    changes=product_dict
)
    return {"message": "Product created", "id": str(result.inserted_id)}


# LIST PRODUCTS (With Pagination + Search)
@router.get("/")
async def list_products(
    page: int = 1,
    limit: int = 10,
    search: str = None,
    sort_by: str = "created_at",
    order: str = "desc"
):
    query = {"is_deleted": False}

    if search:
        query["name"] = {"$regex": search, "$options": "i"}

    total = await db.products.count_documents(query)

    skip = (page - 1) * limit

    sort_direction = -1 if order == "desc" else 1

    cursor = (
        db.products.find(query)
        .sort(sort_by, sort_direction)
        .skip(skip)
        .limit(limit)
    )

    products = []

    async for product in cursor:
        products.append({
            "id": str(product["_id"]),
            "name": product.get("name"),
            "description": product.get("description"),
            "price": product.get("price"),
            "stock": product.get("stock"),
            "category": product.get("category"),
            "created_at": product.get("created_at"),
        })

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": (total + limit - 1) // limit,
        "data": products
    }

# UPDATE PRODUCT
# @router.put("/{product_id}")
# async def update_product(
#     product_id: str,
#     product: ProductUpdate,
#     user=Depends(require_roles("admin"))
# ):
#     update_data = {k: v for k, v in product.dict().items() if v is not None}

#     await db.products.update_one(
#         {"_id": ObjectId(product_id)},
#         {"$set": update_data}
#     )

#     return {"message": "Product updated"}
@router.patch("/{product_id}")
async def update_product(
    product_id: str,
    product: ProductUpdate,
    user=Depends(require_roles("admin"))
):
    update_data = product.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(status_code=400, detail="No fields provided")

    # 🔹 1. Fetch old product
    old_product = await db.products.find_one(
        {"_id": ObjectId(product_id), "is_deleted": False}
    )

    if not old_product:
        raise HTTPException(status_code=404, detail="Product not found")

    # 🔹 2. Update
    await db.products.update_one(
        {"_id": ObjectId(product_id)},
        {"$set": update_data}
    )

    # 🔹 3. Audit log
    await log_action(
        user.get("sub"),
        "UPDATE",
        "PRODUCT",
        product_id,
        changes={
            "before": old_product,
            "after": update_data
        }
    )

    return {"message": "Product updated successfully"}
# SOFT DELETE
@router.delete("/{product_id}")
async def delete_product(
    product_id: str,
    user=Depends(require_roles("admin"))
):
    await db.products.update_one(
        {"_id": ObjectId(product_id)},
        {"$set": {"is_deleted": True}}
    )
    await log_action(
        user.get("sub"),
        "DELETE",
        "PRODUCT",
        product_id
    )
    return {"message": "Product soft deleted"}