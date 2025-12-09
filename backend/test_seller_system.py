# test_seller_system.py
import asyncio
import sys
import os

# Ajouter le dossier parent au path pour les imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.crud import PageCRUD
from app.models import FacebookPageCreate
from datetime import datetime, timedelta

async def test_seller_system():
    print("=== Test Système Seller (basé sur Facebook) ===")
    
    # Test 1: Créer des pages pour différents sellers
    print("\n1. Création de pages pour différents sellers:")
    
    sellers = [
        {"id": "100001234567890", "name": "John Doe"},
        {"id": "100005678901234", "name": "Jane Smith"},
        {"id": "100009012345678", "name": "Robert Johnson"}
    ]
    
    for i, seller in enumerate(sellers, 1):
        try:
            page_data = FacebookPageCreate(
                page_id=f"page_{seller['id']}_{i}",
                page_name=f"Boutique de {seller['name']}",
                page_token=f"page_token_seller_{i}",
                access_token=f"user_token_seller_{i}",
                seller_id=seller['id'],
                seller_name=seller['name'],
                category="Commerce",
                tasks=["MANAGE", "CREATE_CONTENT"],
                token_expires_at=datetime.utcnow() + timedelta(days=30)
            )
            
            result = await PageCRUD.create_page(page_data)
            if result:
                print(f"  ✓ {seller['name']}: Page créée - {result['page_name']}")
                print(f"    Seller ID: {result['seller_id']}")
            else:
                print(f"  ✗ {seller['name']}: Échec de création")
        except Exception as e:
            print(f"  ✗ {seller['name']}: Erreur - {str(e)}")
    
    # Test 2: Récupérer les pages par seller
    print("\n2. Récupération des pages par seller:")
    
    for seller in sellers:
        try:
            pages = await PageCRUD.get_seller_pages(seller['id'])
            print(f"  {seller['name']}: {len(pages)} pages")
            for page in pages[:2]:  # Afficher les 2 premières
                print(f"    - {page['page_name']} (Token status: {page.get('token_status', 'N/A')})")
        except Exception as e:
            print(f"  ✗ {seller['name']}: Erreur récupération - {str(e)}")
    
    # Test 3: Statistiques par seller
    print("\n3. Statistiques par seller:")
    
    for seller in sellers:
        try:
            stats = await PageCRUD.get_seller_stats(seller['id'])
            print(f"  {seller['name']}:")
            print(f"    Total pages: {stats['total']}")
            print(f"    Actives: {stats['active']}")
            print(f"    Expirées: {stats['expired']}")
            print(f"    Expirent bientôt: {stats['expiring_soon']}")
        except Exception as e:
            print(f"  ✗ {seller['name']}: Erreur statistiques - {str(e)}")
    
    # Test 4: Rafraîchissement de token
    print("\n4. Test de rafraîchissement de token:")
    
    seller = sellers[0]
    page_id = f"page_{seller['id']}_1"
    
    try:
        refreshed = await PageCRUD.refresh_page_token_for_seller(
            page_id=page_id,
            seller_id=seller['id'],
            new_page_token="new_refreshed_token_123",
            expires_in=60*24*60*60  # 60 jours
        )
        
        if refreshed:
            print(f"  ✓ Token rafraîchi pour {refreshed['page_name']}")
            print(f"    Seller: {refreshed['seller_name']}")
            print(f"    Nombre de rafraîchissements: {refreshed.get('refresh_count', 0)}")
        else:
            print("  ✗ Échec du rafraîchissement")
    except Exception as e:
        print(f"  ✗ Erreur rafraîchissement: {str(e)}")
    
    print("\n=== Test terminé ===")

if __name__ == "__main__":
    asyncio.run(test_seller_system())