# app/crud.py
import logging
import asyncio
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from app.database import get_supabase_client
from app.models import FacebookPageCreate

logger = logging.getLogger(__name__)


class PageCRUD:

    @staticmethod
    def _serialize_datetime(obj: Any) -> Any:
        """Sérialiser les objets datetime en chaînes ISO"""
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif isinstance(obj, dict):
            return {k: PageCRUD._serialize_datetime(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [PageCRUD._serialize_datetime(item) for item in obj]
        return obj

    @staticmethod
    async def create_page(page_data: FacebookPageCreate) -> Optional[Dict[str, Any]]:
        """Créer ou mettre à jour une page dans la base de données"""
        try:
            client = get_supabase_client()
            
            # Vérifier que seller_id est présent
            if not page_data.seller_id:
                raise ValueError("seller_id est requis")
            
            # Convertir l'objet Pydantic en dictionnaire et sérialiser les dates
            page_dict = page_data.dict(exclude_none=True)
            page_dict = PageCRUD._serialize_datetime(page_dict)
            
            # Vérifier si la page existe déjà pour ce seller
            existing = client.table('facebook_pages') \
                .select('*') \
                .eq('page_id', page_data.page_id) \
                .eq('seller_id', page_data.seller_id) \
                .execute()
            
            now = datetime.utcnow()
            now_iso = now.isoformat()
            
            if existing.data and len(existing.data) > 0:
                # Même seller, mettre à jour la page existante
                update_data = {
                    "page_name": page_data.page_name,
                    "page_token": page_data.page_token,
                    "access_token": page_data.access_token,
                    "category": page_data.category,
                    "tasks": page_data.tasks or [],
                    "seller_name": page_data.seller_name,
                    "last_refreshed_at": now_iso,
                    "is_active": True,
                    "updated_at": now_iso
                }
                
                # Ajouter les champs optionnels seulement s'ils existent
                if page_data.token_expires_at:
                    update_data["token_expires_at"] = page_data.token_expires_at.isoformat()
                if page_data.refresh_token:
                    update_data["refresh_token"] = page_data.refresh_token
                
                # Incrémenter le compteur de rafraîchissement
                if existing.data[0].get('refresh_count'):
                    update_data['refresh_count'] = existing.data[0]['refresh_count'] + 1
                else:
                    update_data['refresh_count'] = 1
                
                result = client.table('facebook_pages') \
                    .update(update_data) \
                    .eq('id', existing.data[0]['id']) \
                    .execute()
                
                logger.info(f"Page mise à jour pour le seller {page_data.seller_name}: {page_data.page_name}")
            else:
                # Vérifier si la page existe mais pour un autre seller
                # (même page_id mais différent seller_id)
                existing_other_seller = client.table('facebook_pages') \
                    .select('*') \
                    .eq('page_id', page_data.page_id) \
                    .neq('seller_id', page_data.seller_id) \
                    .execute()
                
                if existing_other_seller.data and len(existing_other_seller.data) > 0:
                    logger.warning(f"Page {page_data.page_id} existe déjà pour un autre seller")
                    # On crée quand même une nouvelle entrée (même page peut être gérée par différents sellers)
                
                # Créer une nouvelle entrée
                page_dict['created_at'] = now_iso
                page_dict['updated_at'] = now_iso
                page_dict['last_refreshed_at'] = now_iso
                page_dict['is_active'] = True
                page_dict['refresh_count'] = 0
                
                result = client.table('facebook_pages') \
                    .insert(page_dict) \
                    .execute()
                
                logger.info(f"Nouvelle page créée pour le seller {page_data.seller_name}: {page_data.page_name}")
            
            if result.data and len(result.data) > 0:
                return result.data[0]
            
            return None

        except Exception as e:
            logger.error(f"Erreur création/update page: {e}", exc_info=True)
            raise

    @staticmethod
    async def get_page_for_seller(page_id: str, seller_id: str) -> Optional[Dict[str, Any]]:
        """Récupérer une page spécifique pour un seller donné"""
        try:
            client = get_supabase_client()
            
            result = client.table('facebook_pages') \
                .select('*') \
                .eq('page_id', page_id) \
                .eq('seller_id', seller_id) \
                .execute()
            
            if result.data and len(result.data) > 0:
                page = result.data[0]
                
                # Ajouter le statut du token
                if page.get('token_expires_at'):
                    try:
                        expires_at = datetime.fromisoformat(page['token_expires_at'].replace('Z', '+00:00'))
                        if datetime.utcnow() > expires_at:
                            page['token_status'] = 'expired'
                        elif (expires_at - datetime.utcnow()) < timedelta(days=7):
                            page['token_status'] = 'expiring_soon'
                        else:
                            page['token_status'] = 'valid'
                    except (ValueError, TypeError):
                        page['token_status'] = 'unknown'
                else:
                    page['token_status'] = 'unknown'
                
                return page
            return None
        except Exception as e:
            logger.error(f"Erreur récupération page seller: {e}")
            raise

    @staticmethod
    async def get_seller_pages(seller_id: str, only_active: bool = True) -> List[Dict[str, Any]]:
        """Récupérer toutes les pages d'un seller spécifique"""
        try:
            client = get_supabase_client()
            
            query = client.table('facebook_pages') \
                .select('*') \
                .eq('seller_id', seller_id)
            
            if only_active:
                query = query.eq('is_active', True)
            
            result = query.order('created_at', desc=True).execute()
            
            pages = result.data if result.data else []
            
            # Ajouter le statut du token pour chaque page
            for page in pages:
                if page.get('token_expires_at'):
                    try:
                        expires_at = datetime.fromisoformat(page['token_expires_at'].replace('Z', '+00:00'))
                        if datetime.utcnow() > expires_at:
                            page['token_status'] = 'expired'
                        elif (expires_at - datetime.utcnow()) < timedelta(days=7):
                            page['token_status'] = 'expiring_soon'
                        else:
                            page['token_status'] = 'valid'
                    except (ValueError, TypeError):
                        page['token_status'] = 'unknown'
                else:
                    page['token_status'] = 'unknown'
            
            return pages
        except Exception as e:
            logger.error(f"Erreur récupération pages seller: {e}")
            raise

    @staticmethod
    async def refresh_page_token_for_seller(
        page_id: str, 
        seller_id: str,
        new_page_token: str, 
        new_access_token: Optional[str] = None,
        expires_in: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """Rafraîchir le token d'une page pour un seller spécifique"""
        try:
            client = get_supabase_client()
            
            # Récupérer la page pour ce seller
            page_result = client.table('facebook_pages') \
                .select('*') \
                .eq('page_id', page_id) \
                .eq('seller_id', seller_id) \
                .execute()
            
            if not page_result.data or len(page_result.data) == 0:
                logger.warning(f"Page non trouvée pour le seller {seller_id}: {page_id}")
                return None
            
            page = page_result.data[0]
            
            now = datetime.utcnow()
            token_expires_at = None
            
            if expires_in:
                token_expires_at = (now + timedelta(seconds=expires_in)).isoformat()
            
            update_data = {
                "page_token": new_page_token,
                "last_refreshed_at": now.isoformat(),
                "is_active": True,
                "updated_at": now.isoformat()
            }
            
            if token_expires_at:
                update_data["token_expires_at"] = token_expires_at
            
            if new_access_token:
                update_data["access_token"] = new_access_token
            
            # Incrémenter le compteur
            if page.get('refresh_count'):
                update_data['refresh_count'] = page['refresh_count'] + 1
            else:
                update_data['refresh_count'] = 1
            
            result = client.table('facebook_pages') \
                .update(update_data) \
                .eq('id', page['id']) \
                .execute()
            
            if result.data and len(result.data) > 0:
                logger.info(f"Token rafraîchi pour la page {page_id} du seller {seller_id}")
                return result.data[0]
            
            return None

        except Exception as e:
            logger.error(f"Erreur rafraîchissement token seller: {e}")
            raise

    @staticmethod
    async def get_all_pages(limit: int = 100, offset: int = 0, 
                          seller_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Récupérer toutes les pages avec filtre optionnel par seller"""
        try:
            client = get_supabase_client()
            
            query = client.table('facebook_pages').select('*')
            
            if seller_id:
                query = query.eq('seller_id', seller_id)
            
            result = query.order('created_at', desc=True) \
                .range(offset, offset + limit - 1) \
                .execute()
            
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Erreur récupération pages: {e}")
            raise

    @staticmethod
    async def get_expiring_pages_for_seller(seller_id: str, days_threshold: int = 7) -> List[Dict[str, Any]]:
        """Récupérer les pages d'un seller dont le token expire bientôt"""
        try:
            client = get_supabase_client()
            
            # Calculer la date limite
            threshold_date = (datetime.utcnow() + timedelta(days=days_threshold)).isoformat()
            now_iso = datetime.utcnow().isoformat()
            
            result = client.table('facebook_pages') \
                .select('*') \
                .lt('token_expires_at', threshold_date) \
                .gt('token_expires_at', now_iso) \
                .eq('seller_id', seller_id) \
                .eq('is_active', True) \
                .execute()
            
            pages = result.data if result.data else []
            
            for page in pages:
                page['token_status'] = 'expiring_soon'
            
            return pages
        except Exception as e:
            logger.error(f"Erreur récupération pages expirantes seller: {e}")
            return []

    @staticmethod
    async def get_expired_pages_for_seller(seller_id: str) -> List[Dict[str, Any]]:
        """Récupérer les pages d'un seller avec token expiré"""
        try:
            client = get_supabase_client()
            
            now_iso = datetime.utcnow().isoformat()
            
            result = client.table('facebook_pages') \
                .select('*') \
                .lt('token_expires_at', now_iso) \
                .eq('seller_id', seller_id) \
                .eq('is_active', True) \
                .execute()
            
            pages = result.data if result.data else []
            
            for page in pages:
                page['token_status'] = 'expired'
            
            return pages
        except Exception as e:
            logger.error(f"Erreur récupération pages expirées seller: {e}")
            return []

    @staticmethod
    async def get_seller_stats(seller_id: str) -> Dict[str, Any]:
        """Obtenir des statistiques pour un seller"""
        try:
            client = get_supabase_client()
            
            stats = {
                'seller_id': seller_id,
                'total': 0,
                'active': 0,
                'expired': 0,
                'expiring_soon': 0
            }
            
            # Compter toutes les pages du seller
            total_result = client.table('facebook_pages') \
                .select('*', count='exact') \
                .eq('seller_id', seller_id) \
                .execute()
            stats['total'] = getattr(total_result, 'count', 0) or 0
            
            # Compter les pages actives
            active_result = client.table('facebook_pages') \
                .select('*', count='exact') \
                .eq('seller_id', seller_id) \
                .eq('is_active', True) \
                .execute()
            stats['active'] = getattr(active_result, 'count', 0) or 0
            
            # Compter les pages expirées
            now_iso = datetime.utcnow().isoformat()
            expired_result = client.table('facebook_pages') \
                .select('*', count='exact') \
                .lt('token_expires_at', now_iso) \
                .eq('seller_id', seller_id) \
                .eq('is_active', True) \
                .execute()
            stats['expired'] = getattr(expired_result, 'count', 0) or 0
            
            # Compter les pages expirant bientôt (7 jours)
            threshold_date = (datetime.utcnow() + timedelta(days=7)).isoformat()
            expiring_result = client.table('facebook_pages') \
                .select('*', count='exact') \
                .lt('token_expires_at', threshold_date) \
                .gt('token_expires_at', now_iso) \
                .eq('seller_id', seller_id) \
                .eq('is_active', True) \
                .execute()
            stats['expiring_soon'] = getattr(expiring_result, 'count', 0) or 0
            
            return stats
        except Exception as e:
            logger.error(f"Erreur statistiques seller: {e}")
            return {
                'seller_id': seller_id,
                'total': 0,
                'active': 0,
                'expired': 0,
                'expiring_soon': 0
            }

    @staticmethod
    async def delete_page_for_seller(page_id: str, seller_id: str) -> bool:
        """Supprimer une page pour un seller spécifique"""
        try:
            client = get_supabase_client()
            
            result = client.table('facebook_pages') \
                .delete() \
                .eq('page_id', page_id) \
                .eq('seller_id', seller_id) \
                .execute()
            
            if result.data and len(result.data) > 0:
                logger.info(f"Page supprimée pour le seller {seller_id}: {page_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Erreur suppression page seller: {e}")
            raise

    @staticmethod
    async def deactivate_page_for_seller(page_id: str, seller_id: str) -> bool:
        """Désactiver une page pour un seller spécifique"""
        try:
            client = get_supabase_client()
            
            result = client.table('facebook_pages') \
                .update({
                    'is_active': False,
                    'updated_at': datetime.utcnow().isoformat()
                }) \
                .eq('page_id', page_id) \
                .eq('seller_id', seller_id) \
                .execute()
            
            if result.data and len(result.data) > 0:
                logger.info(f"Page désactivée pour le seller {seller_id}: {page_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Erreur désactivation page seller: {e}")
            raise

    @staticmethod
    async def process_facebook_data(facebook_data: Dict[str, Any]) -> Dict[str, Any]:
        """Traiter et sauvegarder les données reçues depuis Facebook"""
        try:
            token = facebook_data.get("token")
            selected_page = facebook_data.get("selected_page")
            user_id = facebook_data.get("user_id")
            user_name = facebook_data.get("user_name")
            token_expires_in = facebook_data.get("token_expires_in")
            
            if not token:
                return {"error": "Token utilisateur manquant"}
            
            if not selected_page:
                return {"error": "Aucune page sélectionnée"}
            
            if not user_id or not user_name:
                return {"error": "Informations utilisateur (user_id, user_name) requises"}

            # Extraire les données de la page
            page_id = selected_page.get("id") or selected_page.get("page_id")
            page_name = selected_page.get("name") or selected_page.get("page_name")
            page_token = selected_page.get("access_token") or selected_page.get("page_token")
            category = selected_page.get("category", "")
            tasks = selected_page.get("tasks", [])
            refresh_token = selected_page.get("refresh_token")

            if not page_id or not page_name or not page_token:
                return {"error": "Données de page incomplètes"}

            # Calculer la date d'expiration si fournie
            token_expires_at = None
            if token_expires_in:
                token_expires_at = datetime.utcnow() + timedelta(seconds=token_expires_in)

            # Créer l'objet pour la base de données
            page_data = FacebookPageCreate(
                page_id=page_id,
                page_name=page_name,
                page_token=page_token,
                access_token=token,
                seller_id=user_id,
                seller_name=user_name,
                category=category,
                tasks=tasks,
                token_expires_at=token_expires_at,
                refresh_token=refresh_token
            )

            # Sauvegarder la page
            result = await PageCRUD.create_page(page_data)
            
            if result:
                return {
                    "status": "success", 
                    "message": "Page sauvegardée avec succès", 
                    "data": result
                }
            else:
                return {"error": "Échec de l'enregistrement dans la base de données"}

        except Exception as e:
            logger.error(f"Erreur traitement données Facebook: {e}", exc_info=True)
            return {"error": str(e)}