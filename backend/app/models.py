# app/models.py
from pydantic import BaseModel, Field, validator
from datetime import datetime, timedelta
from typing import Optional, List, Any, Dict
from enum import Enum


class PageTask(str, Enum):
    """Tâches disponibles pour une page Facebook"""
    MANAGE = "MANAGE"
    CREATE_CONTENT = "CREATE_CONTENT"
    MODERATE = "MODERATE"
    ADVERTISE = "ADVERTISE"
    ANALYZE = "ANALYZE"


class FacebookPageBase(BaseModel):
    page_id: str = Field(..., description="ID unique de la page Facebook")
    page_name: str = Field(..., description="Nom de la page")
    page_token: str = Field(..., description="Token d'accès de la page")
    access_token: str = Field(..., description="Token d'accès utilisateur")
    
    class Config:
        json_schema_extra = {
            "example": {
                "page_id": "123456789012345",
                "page_name": "Ma Boutique en Ligne",
                "page_token": "EAA...long_token...",
                "access_token": "EAA...user_token..."
            }
        }


class FacebookPageCreate(FacebookPageBase):
    category: Optional[str] = Field(None, description="Catégorie de la page")
    tasks: Optional[List[str]] = Field([], description="Tâches autorisées")
    token_expires_at: Optional[datetime] = Field(None, description="Date d'expiration du token")
    refresh_token: Optional[str] = Field(None, description="Token de rafraîchissement")
    # Identification du vendeur à partir de Facebook
    seller_id: Optional[str] = Field(None, description="ID Facebook du propriétaire (seller)")
    seller_name: Optional[str] = Field(None, description="Nom Facebook du propriétaire (seller)")


class FacebookPageUpdate(BaseModel):
    page_name: Optional[str] = None
    page_token: Optional[str] = None
    access_token: Optional[str] = None
    category: Optional[str] = None
    tasks: Optional[List[str]] = None
    token_expires_at: Optional[datetime] = None
    refresh_token: Optional[str] = None
    last_refreshed_at: Optional[datetime] = None
    is_active: Optional[bool] = True
    seller_name: Optional[str] = None


class FacebookPageResponse(FacebookPageBase):
    id: int
    category: Optional[str]
    tasks: Optional[List[str]]
    token_expires_at: Optional[datetime]
    refresh_token: Optional[str]
    last_refreshed_at: Optional[datetime]
    seller_id: Optional[str]
    seller_name: Optional[str]
    is_active: bool = True
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class FacebookPageData(BaseModel):
    """Données complètes reçues depuis l'application Flutter"""
    token: str = Field(..., description="Token utilisateur Facebook")
    pages: Optional[List[dict]] = Field([], description="Liste de toutes les pages")
    selected_page: dict = Field(..., description="Page sélectionnée par l'utilisateur")
    user_id: str = Field(..., description="ID Facebook de l'utilisateur (seller_id)")
    user_name: str = Field(..., description="Nom Facebook de l'utilisateur (seller_name)")
    token_expires_in: Optional[int] = Field(None, description="Durée de validité en secondes")
    
    @validator('selected_page')
    def validate_selected_page(cls, v):
        required_fields = ['id', 'name', 'access_token']
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Le champ '{field}' est manquant dans selected_page")
        return v


class TokenRefreshRequest(BaseModel):
    page_id: str = Field(..., description="ID de la page à rafraîchir")
    new_page_token: str = Field(..., description="Nouveau token de page")
    new_access_token: Optional[str] = Field(None, description="Nouveau token utilisateur")
    expires_in: Optional[int] = Field(None, description="Durée de validité en secondes")
    user_id: str = Field(..., description="ID Facebook du vendeur pour vérification")


class SellerFilter(BaseModel):
    seller_id: str = Field(..., description="ID Facebook du vendeur (seller)")
    seller_name: Optional[str] = Field(None, description="Nom du vendeur pour vérification")


class StatusResponse(BaseModel):
    status: str = "success"
    message: str
    data: Optional[Any] = None


class ErrorResponse(BaseModel):
    status: str = "error"
    error: str
    details: Optional[str] = None


class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    size: int
    pages: int


class SellerStatsResponse(BaseModel):
    seller_id: str
    seller_name: str
    total_pages: int
    active_pages: int
    expired_pages: int
    expiring_soon_pages: int
    pages: List[FacebookPageResponse]