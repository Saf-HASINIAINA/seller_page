# app/main.py - Version corrigée pour Render
import logging
import os
from fastapi import FastAPI, HTTPException, Depends, status, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from typing import Any, List, Dict

from app.config import settings
from app.database import get_supabase_client, test_connection
from app.models import (
    FacebookPageData, 
    FacebookPageResponse,
    SellerFilter,
    SellerStatsResponse,
    StatusResponse,
    ErrorResponse,
    TokenRefreshRequest
)
from app.crud import PageCRUD
from app.auth import verify_api_token

# Configuration du logging pour Render
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),  # Render utilise stdout pour les logs
    ]
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestionnaire de durée de vie de l'application"""
    # Démarrage
    logger.info(f"🚀 Démarrage de l'API Facebook Pages Manager")
    logger.info(f"📦 Environnement: {settings.ENVIRONMENT}")
    logger.info(f"🔗 Port: {os.getenv('PORT', '8000')}")
    
    # Tester la connexion à la base de données
    if test_connection():
        logger.info("✅ Base de données connectée avec succès")
    else:
        logger.error("❌ Impossible de se connecter à la base de données")
    
    yield
    
    # Arrêt
    logger.info("👋 Arrêt de l'API")


# Créer l'application FastAPI - SIMPLIFIÉE pour Render
app = FastAPI(
    title="Facebook Pages Manager API",
    description="API backend pour gérer les pages Facebook et leurs tokens d'accès",
    version="2.0.0",
    docs_url="/docs",  # Gardez les docs pour le développement
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# Configurer CORS - IMPORTANT pour Render
if settings.ALLOWED_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )
    logger.info(f"🌐 CORS activé pour: {settings.ALLOWED_ORIGINS}")


# Middleware pour logger les requêtes
@app.middleware("http")
async def log_requests(request, call_next):
    logger.info(f"📥 {request.method} {request.url.path}")
    response = await call_next(request)
    logger.info(f"📤 {request.method} {request.url.path} - {response.status_code}")
    return response


# ============================================
# ROUTES ESSENTIELLES
# ============================================

@app.get("/", response_model=StatusResponse)
async def root():
    """Route racine - Vérifier que l'API fonctionne"""
    return {
        "status": "success",
        "message": "Facebook Pages Manager API - Opérationnel",
        "data": {
            "version": "2.0.0",
            "environment": settings.ENVIRONMENT,
            "endpoints": {
                "health": "/health",
                "save_page": "/api/seller/pages/save",
                "docs": "/docs"
            }
        }
    }


@app.get("/health", response_model=StatusResponse)
async def health_check():
    """Vérifier l'état de santé de l'API - REQUIS par Render"""
    try:
        db_ok = test_connection()
        
        return {
            "status": "healthy" if db_ok else "degraded",
            "message": "API et base de données opérationnelles" if db_ok else "Problème de connexion à la base de données",
            "data": {
                "database": "connected" if db_ok else "disconnected",
                "environment": settings.ENVIRONMENT,
                "service": "facebook-pages-api"
            }
        }
    except Exception as e:
        logger.error(f"Erreur health check: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Health check failed"
        )


# ============================================
# ROUTE PRINCIPALE POUR FLUTTER
# ============================================

@app.post("/api/seller/pages/save", response_model=StatusResponse)
async def save_seller_facebook_page(
    data: FacebookPageData,
    token: str = Depends(verify_api_token)
):
    """
    ✅ ROUTE PRINCIPALE - Sauvegarder une page Facebook pour un seller
    
    Le seller est identifié par son user_id et user_name Facebook
    """
    try:
        logger.info(f"📥 Tentative de sauvegarde pour le seller {data.user_name}")
        
        # Vérifier les infos du seller
        if not data.user_id or not data.user_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="user_id et user_name sont requis pour identifier le seller"
            )
        
        result = await PageCRUD.process_facebook_data(data.dict())
        
        if "error" in result:
            logger.error(f"❌ Erreur sauvegarde: {result['error']}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["error"]
            )
        
        logger.info(f"✅ Page sauvegardée pour {data.user_name}")
        return StatusResponse(
            status="success",
            message=result.get("message", "Page sauvegardée avec succès"),
            data=result.get("data")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur serveur: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur serveur: {str(e)}"
        )


# ============================================
# ROUTES POUR LES SELLERS (OPTIONNELLES)
# ============================================

@app.post("/api/seller/pages", response_model=SellerStatsResponse)
async def get_seller_pages(
    filter_data: SellerFilter,
    token: str = Depends(verify_api_token),
    only_active: bool = Query(True, description="Filtrer uniquement les pages actives")
):
    """Récupérer toutes les pages d'un seller"""
    try:
        # Récupérer les pages du seller
        pages = await PageCRUD.get_seller_pages(filter_data.seller_id, only_active)
        
        # Récupérer les statistiques
        stats = await PageCRUD.get_seller_stats(filter_data.seller_id)
        
        return SellerStatsResponse(
            seller_id=filter_data.seller_id,
            seller_name=filter_data.seller_name or (pages[0]['seller_name'] if pages else "Inconnu"),
            total_pages=stats['total'],
            active_pages=stats['active'],
            expired_pages=stats['expired'],
            expiring_soon_pages=stats['expiring_soon'],
            pages=pages
        )
        
    except Exception as e:
        logger.error(f"❌ Erreur récupération pages seller: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.post("/api/seller/pages/{page_id}", response_model=FacebookPageResponse)
async def get_seller_page(
    page_id: str,
    filter_data: SellerFilter,
    token: str = Depends(verify_api_token)
):
    """Récupérer une page spécifique d'un seller"""
    try:
        page = await PageCRUD.get_page_for_seller(page_id, filter_data.seller_id)
        if not page:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Page avec ID {page_id} non trouvée pour ce seller"
            )
        return page
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur récupération page seller: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# ============================================
# ROUTES DE GESTION (OPTIONNELLES)
# ============================================

@app.get("/api/pages", response_model=List[FacebookPageResponse])
async def get_all_pages(
    token: str = Depends(verify_api_token),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0)
):
    """Récupérer toutes les pages enregistrées (admin)"""
    try:
        pages = await PageCRUD.get_all_pages(limit=limit, offset=offset)
        return pages
    except Exception as e:
        logger.error(f"❌ Erreur récupération pages: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.delete("/api/seller/pages/{page_id}/delete", response_model=StatusResponse)
async def delete_seller_page(
    page_id: str,
    filter_data: SellerFilter,
    token: str = Depends(verify_api_token)
):
    """Supprimer une page d'un seller spécifique"""
    try:
        success = await PageCRUD.delete_page_for_seller(page_id, filter_data.seller_id)
        
        if success:
            return StatusResponse(
                status="success",
                message=f"Page {page_id} supprimée avec succès"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Page non trouvée"
            )
        
    except Exception as e:
        logger.error(f"❌ Erreur suppression page: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# ============================================
# ROUTES SUPPRIMÉES/COMMENTÉES POUR RENDER
# ============================================

"""
# ⚠️ ROUTES COMMENTÉES CAR NON ESSENTIELLES POUR LE MVP
# Vous pouvez les décommenter plus tard si nécessaire

@app.get("/api/pages/{page_id}", response_model=FacebookPageResponse)
async def get_page(
    page_id: str,
    token: str = Depends(verify_api_token)
):
    # Récupérer une page spécifique par son ID Facebook
    pass

@app.get("/api/pages/search", response_model=List[FacebookPageResponse])
async def search_pages(
    query: str = Query(..., min_length=1),
    token: str = Depends(verify_api_token),
    limit: int = Query(20, ge=1, le=100)
):
    # Rechercher des pages par nom
    pass

@app.get("/api/stats", response_model=StatusResponse)
async def get_stats(token: str = Depends(verify_api_token)):
    # Obtenir des statistiques sur les pages enregistrées
    pass

@app.post("/webhook/facebook")
async def facebook_webhook(data: dict):
    # Webhook pour recevoir les notifications de Facebook
    pass

@app.post("/api/seller/pages/refresh-token", response_model=StatusResponse)
async def refresh_seller_page_token(
    request: TokenRefreshRequest,
    token: str = Depends(verify_api_token)
):
    # Rafraîchir le token d'une page pour un seller
    pass

@app.post("/api/seller/pages/expiring-soon", response_model=List[FacebookPageResponse])
async def get_seller_expiring_pages(
    filter_data: SellerFilter,
    token: str = Depends(verify_api_token),
    days: int = Query(7, ge=1, le=30)
):
    # Récupérer les pages d'un seller dont le token expire bientôt
    pass

@app.post("/api/seller/pages/expired", response_model=List[FacebookPageResponse])
async def get_seller_expired_pages(
    filter_data: SellerFilter,
    token: str = Depends(verify_api_token)
):
    # Récupérer les pages d'un seller avec token expiré
    pass

@app.post("/api/seller/pages/{page_id}/deactivate", response_model=StatusResponse)
async def deactivate_seller_page(
    page_id: str,
    filter_data: SellerFilter,
    token: str = Depends(verify_api_token)
):
    # Désactiver une page pour un seller spécifique
    pass

@app.get("/api/sellers/stats", response_model=List[Dict[str, Any]])
async def get_all_sellers_stats(
    token: str = Depends(verify_api_token),
    limit: int = Query(20, ge=1, le=100)
):
    # Récupérer les statistiques de tous les sellers
    pass
"""

# ============================================
# GESTION DES ERREURS
# ============================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    logger.error(f"❌ HTTP Exception {exc.status_code}: {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            status="error",
            error=exc.detail,
            details=str(exc) if settings.ENVIRONMENT == "development" else None
        ).dict()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"💥 Exception non gérée: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            status="error",
            error="Erreur interne du serveur",
            details=str(exc) if settings.ENVIRONMENT == "development" else None
        ).dict()
    )


# ============================================
# POINT D'ENTRÉE POUR RENDER
# ============================================

if __name__ == "__main__":
    import uvicorn
    
    # IMPORTANT: Render utilise la variable d'environnement PORT
    port = int(os.getenv("PORT", 8000))
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",  # Écouter sur toutes les interfaces
        port=port,
        reload=False,  # Désactiver reload en production
        log_level=settings.LOG_LEVEL.lower(),
        access_log=True  # Activer les logs d'accès
    )