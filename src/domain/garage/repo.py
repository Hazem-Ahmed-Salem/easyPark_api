from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.garage import GarageStatus


async def get_nearby_garages(db, lat, lng, radius=5000, limit=100):
    query = text("""
        SELECT 
            g.id,
            g.name,
            g.max_spots,
            g.has_valet,
            ST_Y(g.location::geometry) AS latitude,
            ST_X(g.location::geometry) AS longitude
        FROM garages g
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
        "status": GarageStatus.ACTIVE.value.upper(),  # 👈 IMPORTANT
    })

    return result.mappings().all()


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