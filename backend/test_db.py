# test_supabase.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from app.database import init_supabase_client, test_connection
from app.crud import PageCRUD
from app.models import FacebookPageCreate

async def test_all():
    print("1. Initialisation du client Supabase...")
    init_supabase_client()
    
    print("2. Test de connexion...")
    if test_connection():
        print("✓ Connexion établie")
    else:
        print("✗ Échec de connexion")
        return
    
    print("3. Test CRUD...")
    
    # Test création
    test_data = FacebookPageCreate(
        page_id="test_123",
        page_name="Page de Test",
        page_token="test_token_123",
        access_token="user_token_123",
        category="Test",
        tasks=["MANAGE", "CREATE_CONTENT"]
    )
    
    result = await PageCRUD.create_page(test_data)
    print(f"Création: {'✓' if result else '✗'}")
    
    # Test récupération
    page = await PageCRUD.get_page("test_123")
    print(f"Récupération: {'✓' if page else '✗'}")
    
    # Test liste
    pages = await PageCRUD.get_all_pages(limit=5)
    print(f"Liste: {len(pages)} pages trouvées")
    
    # Test recherche
    search = await PageCRUD.search_pages("Test", limit=5)
    print(f"Recherche: {len(search)} résultats")
    
    # Test suppression
    deleted = await PageCRUD.delete_page("test_123")
    print(f"Suppression: {'✓' if deleted else '✗'}")
    
    print("\n✅ Tous les tests sont terminés")

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_all())