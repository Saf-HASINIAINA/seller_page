# app/auth.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import logging
from app.config import settings

logger = logging.getLogger(__name__)

# Schéma d'authentification Bearer
security = HTTPBearer(auto_error=False)


def verify_api_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> str:
    """Vérifier le token API"""
    
    # Si l'API est en mode debug et qu'aucun token n'est fourni, autoriser
    if settings.API_DEBUG and credentials is None:
        logger.warning("Mode DEBUG: Accès sans token autorisé")
        return "debug_token"
    
    # Vérifier si des tokens sont configurés
    if not settings.API_TOKENS:
        logger.error("Aucun token API configuré dans les variables d'environnement")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Configuration API invalide"
        )
    
    # Vérifier si un token est fourni
    if credentials is None:
        logger.warning("Tentative d'accès sans token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token d'authentification requis",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    
    # Vérifier si le token est valide
    if token not in settings.API_TOKENS:
        logger.warning(f"Token invalide fourni: {token[:10]}...")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token API invalide",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    logger.debug(f"Token API valide: {token[:10]}...")
    return token
