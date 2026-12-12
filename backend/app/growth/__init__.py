"""Person C's growth features. In backend/app/main.py add ONE line:
    from app.growth import router as growth_router; app.include_router(growth_router)
"""
from fastapi import APIRouter
from .quiz import router as quiz_router
from .genome import router as genome_router
from .notes import router as notes_router
from .revise import router as revise_router
from .company import router as company_router

router = APIRouter()
router.include_router(quiz_router)
router.include_router(genome_router)
router.include_router(notes_router)
router.include_router(revise_router)
router.include_router(company_router)