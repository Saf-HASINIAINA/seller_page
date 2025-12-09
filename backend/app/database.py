# app/database.py
import logging
from typing import Optional, Dict, Any, List
from supabase import create_client, Client
from app.config import settings
import traceback
import sys

# Configuration du logging pour UTF-8 (compatible emojis)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

if not logger.hasHandlers():
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)

# Client Supabase global
supabase_client: Optional[Client] = None

def init_supabase_client():
    """Initialiser le client Supabase"""
    global supabase_client
    try:
        supabase_url = getattr(settings, 'SUPABASE_URL', None)
        if not supabase_url:
            supabase_url = f"https://{settings.DB_HOST}"

        supabase_key = getattr(settings, 'SUPABASE_ANON_KEY', None)
        if not supabase_key:
            supabase_key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImdtZmxpb3BvbXd0Y3d0Z292YXFuIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjUwNDQ0NDUsImV4cCI6MjA4MDYyMDQ0NX0.LCFUVQ_bhok2RhBU41hQ0qYL7JlAhooAuEOsOIUSUp0"

        logger.info(f"Connexion à Supabase: {supabase_url}")
        supabase_client = create_client(supabase_url, supabase_key)

        # Tester la connexion
        test_connection()
        logger.info("Client Supabase initialisé avec succès")

    except Exception as e:
        logger.error(f"Erreur d'initialisation Supabase: {e}")
        logger.error(traceback.format_exc())
        raise

def get_supabase_client() -> Client:
    global supabase_client
    if supabase_client is None:
        init_supabase_client()
    return supabase_client

def test_connection():
    """Tester la connexion à Supabase"""
    try:
        client = get_supabase_client()
        result = client.table('facebook_pages').select('*', count='exact').limit(1).execute()
        count = getattr(result, 'count', 0)
        logger.info(f"Connexion Supabase établie")
        logger.info(f"Pages dans la base: {count}")
        return True
    except Exception as e:
        logger.error(f"Erreur de test de connexion Supabase: {e}")
        return False

# Fonctions CRUD
def create_page_supabase(page_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        client = get_supabase_client()
        existing = client.table('facebook_pages') \
            .select('*') \
            .eq('page_id', page_data['page_id']) \
            .execute()

        if existing.data and len(existing.data) > 0:
            return update_page_supabase(page_data['page_id'], page_data)

        result = client.table('facebook_pages').insert(page_data).execute()
        if result.data and len(result.data) > 0:
            logger.info(f"Page créée: {page_data['page_name']}")
            return result.data[0]
        return None

    except Exception as e:
        logger.error(f"Erreur création page: {e}")
        raise

def update_page_supabase(page_id: str, page_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        client = get_supabase_client()
        result = client.table('facebook_pages').update(page_data).eq('page_id', page_id).execute()
        if result.data and len(result.data) > 0:
            logger.info(f"Page mise à jour: {page_id}")
            return result.data[0]
        return None
    except Exception as e:
        logger.error(f"Erreur mise à jour page: {e}")
        raise

def get_page_supabase(page_id: str) -> Optional[Dict[str, Any]]:
    try:
        client = get_supabase_client()
        result = client.table('facebook_pages').select('*').eq('page_id', page_id).execute()
        if result.data and len(result.data) > 0:
            return result.data[0]
        return None
    except Exception as e:
        logger.error(f"Erreur récupération page: {e}")
        raise

def get_all_pages_supabase(limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
    try:
        client = get_supabase_client()
        result = client.table('facebook_pages').select('*') \
            .order('created_at', desc=True).range(offset, offset + limit - 1).execute()
        return result.data if result.data else []
    except Exception as e:
        logger.error(f"Erreur récupération pages: {e}")
        raise

def delete_page_supabase(page_id: str) -> bool:
    try:
        client = get_supabase_client()
        result = client.table('facebook_pages').delete().eq('page_id', page_id).execute()
        if result.data and len(result.data) > 0:
            logger.info(f"Page supprimée: {page_id}")
            return True
        return False
    except Exception as e:
        logger.error(f"Erreur suppression page: {e}")
        raise
