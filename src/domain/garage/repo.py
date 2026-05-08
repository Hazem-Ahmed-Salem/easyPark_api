from sqlalchemy import text, select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.garage import Garage,GaragePricing, GarageStatus



async def get_nearby_garages(db, lat, lng, radius=5000, limit=100):
    query = text("""
        SELECT 
            g.id,
            g.name,
            g.max_spots,
            g.has_valet,
            g.phone_number,

            ST_Y(g.location::geometry) AS lat,
            ST_X(g.location::geometry) AS lng,

            gp.id AS pricing_id,
            gp.pricing_type,
            gp.price,
            gp.max_cap

        FROM garages g

        LEFT JOIN garage_pricing gp
            ON gp.garage_id = g.id
            AND gp.is_active = TRUE

        WHERE g.status = :status
        AND ST_DWithin(
            g.location,
            ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography,
            :radius
        )

        LIMIT :limit
    """)

    result = await db.execute(query, {
        "lat": lat,
        "lng": lng,
        "radius": radius,
        "limit": limit,
        "status": GarageStatus.ACTIVE.value.upper(),
    })

    rows = result.mappings().all()

    return rows


# async def get_nearby_garages(db, lat, lng, radius=5000, limit=100):
#     query = text("""
#         SELECT 
#             g.id,
#             g.name,
#             g.max_spots,
#             g.has_valet,
#             ST_Y(g.location::geometry) AS latitude,
#             ST_X(g.location::geometry) AS longitude
#         FROM garages g
#         WHERE g.status = :status
#         AND ST_DWithin(
#             g.location,
#             ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography,
#             :radius
#         )
#         LIMIT :limit
#     """)


#     result = await db.execute(query, {
#         "lat": lat,
#         "lng": lng,
#         "radius": radius,
#         "limit": limit,
#         "status": GarageStatus.ACTIVE.value.upper(),  # 👈 IMPORTANT
#     })

#     return result.mappings().all()



# async def get_nearby_garages(
#     db: AsyncSession,
#     lat: float,
#     lng: float,
#     radius: int = 10000,  # meters
# ):
#     # 📍 Create user point (IMPORTANT: lng, lat order)
#     user_location = func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326)

#     stmt = (
#         select(Garage)
#         .options(
#             # ✅ load only ACTIVE pricing
#             selectinload(Garage.pricing.and_(GaragePricing.is_active))
#         )
#         .where(
#             # ✅ only active garages
#             Garage.status == GarageStatus.ACTIVE,

#             # ✅ spatial filter
#             func.ST_DWithin(
#                 Garage.location,
#                 user_location,
#                 radius
#             )
#         )
#     )

#     result = await db.execute(stmt)

#     # ✅ VERY IMPORTANT → avoids duplicates in some cases
#     garages = result.scalars().unique().all()

#     return garages

# async def get_all_garages(db):
#     query = text("""
#         SELECT 
#             g.id,
#             g.name,
#             g.max_spots,
#             g.has_valet,
#             ST_Y(g.location::geometry) AS latitude,
#             ST_X(g.location::geometry) AS longitude
#         FROM garages g
#         WHERE g.status = :status
#     """)

#     result = await db.execute(query, {
#         "status": GarageStatus.ACTIVE.value.upper(),
#     })

#     return result.mappings().all()