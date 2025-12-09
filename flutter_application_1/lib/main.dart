// lib/main.dart - Version FINALE avec intégration FastAPI et Supabase
import 'dart:convert';
import 'dart:async';
import 'package:flutter/material.dart';
import 'package:supabase_flutter/supabase_flutter.dart';
import 'package:webview_flutter/webview_flutter.dart';
import 'package:http/http.dart' as http;

// Configuration Supabase
const supabaseUrl = 'https://gmfliopomwtcwtgovaqn.supabase.co';
const supabaseAnonKey =
    'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImdtZmxpb3BvbXd0Y3d0Z292YXFuIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjUwNDQ0NDUsImV4cCI6MjA4MDYyMDQ0NX0.LCFUVQ_bhok2RhBU41hQ0qYL7JlAhooAuEOsOIUSUp0';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Initialiser Supabase
  try {
    await Supabase.initialize(url: supabaseUrl, anonKey: supabaseAnonKey);
    debugPrint('✅ Supabase initialisé avec succès');
  } catch (e) {
    debugPrint('❌ Erreur Supabase: $e');
  }

  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'Facebook Live Commerce',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.blue),
        useMaterial3: true,
      ),
      home: const FacebookLoginPage(),
    );
  }
}

// Service FastAPI
class FastApiService {
  final String baseUrl;
  final String apiKey;

  FastApiService({required this.baseUrl, required this.apiKey});

  // Endpoint pour la route seller
  Future<Map<String, dynamic>> saveSellerPage(Map<String, dynamic> data) async {
    final url = Uri.parse('$baseUrl/api/seller/pages/save');

    try {
      final response = await http
          .post(
            url,
            headers: {
              'Content-Type': 'application/json',
              'Authorization': 'Bearer $apiKey',
            },
            body: jsonEncode(data),
          )
          .timeout(const Duration(seconds: 10));

      if (response.statusCode == 200 || response.statusCode == 201) {
        return {'success': true, 'data': jsonDecode(response.body)};
      } else {
        debugPrint('❌ Erreur API: ${response.statusCode} - ${response.body}');
        return {
          'success': false,
          'error': 'API Error ${response.statusCode}',
          'details': response.body,
        };
      }
    } catch (e) {
      debugPrint('❌ Erreur réseau: $e');
      return {'success': false, 'error': 'Network error: $e'};
    }
  }

  // Endpoint pour tester la connexion
  Future<Map<String, dynamic>> testConnection() async {
    final url = Uri.parse('$baseUrl/health');

    try {
      final response = await http
          .get(
            url,
            headers: {
              'Authorization': 'Bearer $apiKey',
            },
          )
          .timeout(const Duration(seconds: 5));

      if (response.statusCode == 200) {
        return {'success': true, 'data': jsonDecode(response.body)};
      } else {
        return {
          'success': false,
          'error': 'Health check failed: ${response.statusCode}',
        };
      }
    } catch (e) {
      return {'success': false, 'error': 'Connection failed: $e'};
    }
  }
}

class FacebookLoginPage extends StatefulWidget {
  const FacebookLoginPage({super.key});

  @override
  State<FacebookLoginPage> createState() => _FacebookLoginPageState();
}

class _FacebookLoginPageState extends State<FacebookLoginPage> {
  late WebViewController controller;
  final List<Map<String, dynamic>> savedPages = [];
  bool isLoading = false;
  String status = 'Prêt';
  int savedPagesCount = 0;
  Timer? _refreshTimer;

  // Référence à Supabase
  final supabase = Supabase.instance.client;

  // Service FastAPI - À CONFIGURER AVEC VOS VRAIES VALEURS
  final FastApiService fastApiService = FastApiService(
    // Pour émulateur Android :
    // baseUrl: 'http://10.0.2.2:8000',
    // Pour iOS/web :
    baseUrl: 'http://localhost:8000',
    
    // UTILISEZ VOTRE TOKEN API depuis app/config.py
    // API_TOKENS: "9f28a1e8c4b14d28a9cc2d92f1dd87f7,72cfa81b66c54f108a9d7d21be9ac33d"
    apiKey: '9f28a1e8c4b14d28a9cc2d92f1dd87f7', // Premier token
    // Ou apiKey: '72cfa81b66c54f108a9d7d21be9ac33d', // Second token
  );

  @override
  void initState() {
    super.initState();

    // Initialiser WebViewController
    controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..addJavaScriptChannel(
        'FlutterChannel',
        onMessageReceived: (JavaScriptMessage msg) {
          _handleFacebookData(msg.message);
        },
      )
      ..setNavigationDelegate(
        NavigationDelegate(
          onPageStarted: (String url) {
            setState(() {
              status = 'Chargement de Facebook...';
            });
          },
          onPageFinished: (String url) {
            setState(() {
              status = 'Connectez-vous à Facebook';
            });

            // Injecter du CSS personnalisé si nécessaire
            controller.runJavaScript("""
              // Vérifier si le SDK Facebook est chargé
              if (typeof FB !== 'undefined') {
                console.log('✅ SDK Facebook détecté');
              }
            """);
          },
          onWebResourceError: (WebResourceError error) {
            setState(() {
              status = 'Erreur de chargement: ${error.description}';
            });
          },
        ),
      )
      ..loadRequest(
        Uri.parse(
          "https://tubular-taffy-9db4eb.netlify.app/facebook_login.html",
        ),
      );

    // Tester la connexion FastAPI au démarrage
    _testApiConnection();

    // Charger les pages déjà sauvegardées
    _loadSavedPages();

    // Démarrer le timer de rafraîchissement automatique (toutes les 30 secondes)
    _startAutoRefresh();
  }

  @override
  void dispose() {
    _refreshTimer?.cancel();
    super.dispose();
  }

  void _startAutoRefresh() {
    _refreshTimer = Timer.periodic(const Duration(seconds: 30), (timer) {
      _loadSavedPages();
    });
  }

  // Tester la connexion à l'API FastAPI
  Future<void> _testApiConnection() async {
    setState(() {
      status = 'Test de connexion à l\'API...';
    });

    final result = await fastApiService.testConnection();

    if (result['success'] == true) {
      debugPrint('✅ Connexion API établie: ${result['data']}');
      setState(() {
        status = 'Prêt - API connectée';
      });
    } else {
      debugPrint('⚠️ API non disponible: ${result['error']}');
      setState(() {
        status = '⚠️ Mode dégradé (API hors ligne)';
      });
    }
  }

  // Charger les pages déjà en base avec regroupement par seller
  Future<void> _loadSavedPages() async {
    try {
      final response = await supabase
          .from('facebook_pages')
          .select('*')
          .order('created_at', ascending: false);

      setState(() {
        savedPages.clear();
        savedPages.addAll(List<Map<String, dynamic>>.from(response));
        savedPagesCount = savedPages.length;
      });

      // Afficher les statistiques
      final sellers = <String, int>{};
      for (var page in savedPages) {
        final sellerName = page['seller_name']?.toString() ?? 'Inconnu';
        sellers[sellerName] = (sellers[sellerName] ?? 0) + 1;
      }

      debugPrint('📊 ${savedPages.length} page(s) enregistrée(s)');
      sellers.forEach((seller, count) {
        debugPrint('   - $seller: $count page(s)');
      });
    } catch (e) {
      debugPrint('❌ Erreur chargement Supabase: $e');
      if (mounted) {
        setState(() {
          status = 'Erreur de chargement: $e';
        });
      }
    }
  }

  void _handleFacebookData(String data) {
    debugPrint('📥 Données reçues depuis Facebook: ${data.length} caractères');
    _processFacebookData(data);
  }

  Future<void> _processFacebookData(String data) async {
    if (data.isEmpty) {
      setState(() {
        status = 'Données vides reçues';
      });
      return;
    }

    setState(() {
      isLoading = true;
      status = 'Traitement des données Facebook...';
    });

    try {
      final Map<String, dynamic> facebookData = jsonDecode(data);

      // 1. Récupérer les infos du propriétaire (seller)
      final String? userId = facebookData['user_id']?.toString();
      final String? userName = facebookData['user_name']?.toString();

      if (userId == null || userName == null) {
        throw Exception(
          'Informations du propriétaire manquantes (user_id, user_name)',
        );
      }

      debugPrint('👤 Propriétaire détecté: $userName (ID: $userId)');

      // 2. Récupérer la page sélectionnée
      final selectedPage = facebookData['selected_page'];
      if (selectedPage == null) {
        throw Exception('Aucune page sélectionnée');
      }

      final pageId = selectedPage['id']?.toString();
      final pageName = selectedPage['name']?.toString();
      final pageAccessToken = selectedPage['access_token']?.toString();

      if (pageId == null || pageName == null || pageAccessToken == null) {
        throw Exception('Données de page incomplètes');
      }

      debugPrint('📄 Page sélectionnée: $pageName (ID: $pageId)');

      // 3. Préparer les données pour l'API FastAPI
      // Format correspondant à FacebookPageData dans app/models.py
      final pageData = {
        'token': facebookData['token']?.toString() ?? '',
        'user_id': userId,
        'user_name': userName,
        'selected_page': {
          'id': pageId,
          'name': pageName,
          'access_token': pageAccessToken,
          'category': selectedPage['category']?.toString() ?? '',
          'tasks': selectedPage['tasks'] is List
              ? List<String>.from(selectedPage['tasks'])
              : <String>[],
        },
        'pages': [], // Liste vide requise par l'API
        'token_expires_in': 5184000, // 60 jours
      };

      debugPrint('📤 Données formatées pour FastAPI:');
      debugPrint('  - Seller: $userName ($userId)');
      debugPrint('  - Page: $pageName ($pageId)');

      // 4. Envoyer à l'API FastAPI avec l'endpoint /api/seller/pages/save
      final apiResult = await fastApiService.saveSellerPage(pageData);

      if (apiResult['success'] == true) {
        debugPrint('✅ Page envoyée avec succès à FastAPI');

        // Afficher le résultat de l'API
        final responseData = apiResult['data'];
        if (responseData != null) {
          final apiMessage = responseData['message'] ?? 'Page sauvegardée';
          final pageId = responseData['data']?['page_id'] ?? 'N/A';
          final operation = responseData['data']?['operation'] ?? 'enregistrée';

          setState(() {
            status = '✅ $apiMessage (Page $pageId $operation)';
          });
        } else {
          setState(() {
            status = '✅ Page "$pageName" enregistrée pour $userName';
          });
        }

        _showSuccessSnackbar('Page enregistrée avec succès !');

        // Recharger la liste des pages depuis Supabase
        await _loadSavedPages();
      } else {
        // Si l'API échoue, fallback vers Supabase direct
        debugPrint('⚠️ API FastAPI échouée, fallback vers Supabase');
        await _fallbackToSupabase(facebookData, userId, userName);
      }
    } catch (e) {
      debugPrint('❌ Erreur traitement: $e');

      // Fallback ultime vers Supabase
      try {
        final Map<String, dynamic> facebookData = jsonDecode(data);
        final selectedPage = facebookData['selected_page'];
        final userId = facebookData['user_id']?.toString();
        final userName = facebookData['user_name']?.toString();

        if (selectedPage != null && userId != null && userName != null) {
          await _fallbackToSupabase(facebookData, userId, userName);
        }
      } catch (fallbackError) {
        debugPrint('❌ Fallback aussi échoué: $fallbackError');
      }

      if (mounted) {
        setState(() {
          status = '❌ Erreur: ${e.toString()}';
        });
      }
    } finally {
      if (mounted) {
        setState(() {
          isLoading = false;
        });
      }
    }
  }

  // Méthode de fallback vers Supabase
  Future<void> _fallbackToSupabase(
    Map<String, dynamic> facebookData,
    String userId,
    String userName,
  ) async {
    try {
      final selectedPage = facebookData['selected_page'];

      if (selectedPage != null) {
        await _saveToSupabase(
          [selectedPage],
          {
            'token': facebookData['token']?.toString() ?? '',
            'user_id': userId,
            'user_name': userName,
            'timestamp': DateTime.now().toIso8601String(),
          },
        );

        debugPrint('Page sauvegardée dans Supabase (fallback)');
        if (mounted) {
          setState(() {
            status = 'Page sauvegardée (mode fallback)';
          });
        }
        _showSuccessSnackbar('Page sauvegardée (backup Supabase)');

        // Recharger la liste
        await _loadSavedPages();
      }
    } catch (e) {
      debugPrint('Erreur fallback Supabase: $e');
    }
  }

  // Fonction pour sauvegarder dans Supabase
  Future<int> _saveToSupabase(
    List<dynamic> pagesList,
    Map<String, dynamic> userInfo,
  ) async {
    int savedCount = 0;
    final errors = <String>[];

    for (var page in pagesList) {
      try {
        final Map<String, dynamic> pageData = page as Map<String, dynamic>;

        // Vérifier les données requises
        final pageId = pageData['id']?.toString();
        final pageName = pageData['name']?.toString();
        final pageToken = pageData['access_token']?.toString();

        if (pageId == null || pageName == null || pageToken == null) {
          errors.add('Données page incomplètes: $pageData');
          continue;
        }

        // Vérifier si la page existe déjà pour ce seller
        final existingPage = await supabase
            .from('facebook_pages')
            .select('id, page_name, seller_name')
            .eq('page_id', pageId)
            .eq('seller_id', userInfo['user_id'].toString())
            .maybeSingle();

        final now = DateTime.now().toIso8601String();
        final category = pageData['category']?.toString() ?? '';
        final tasks = pageData['tasks'] is List
            ? pageData['tasks'] as List<dynamic>
            : [];

        if (existingPage == null) {
          // Insérer une nouvelle page
          await supabase.from('facebook_pages').insert({
            'page_id': pageId,
            'page_name': pageName,
            'page_token': pageToken,
            'access_token': userInfo['token']?.toString() ?? '',
            'seller_id': userInfo['user_id'].toString(),
            'seller_name': userInfo['user_name'].toString(),
            'category': category,
            'tasks': tasks,
            'created_at': now,
            'updated_at': now,
            'is_active': true,
            'refresh_count': 0,
          });

          debugPrint(
            '🆕 Nouvelle page créée: $pageName pour ${userInfo['user_name']}',
          );
        } else {
          // Mettre à jour la page existante pour ce seller
          await supabase
              .from('facebook_pages')
              .update({
                'page_name': pageName,
                'page_token': pageToken,
                'access_token': userInfo['token']?.toString() ?? '',
                'seller_name': userInfo['user_name'].toString(),
                'category': category,
                'tasks': tasks,
                'updated_at': now,
                'is_active': true,
              })
              .eq('page_id', pageId)
              .eq('seller_id', userInfo['user_id'].toString());

          debugPrint(
            '📝 Page mise à jour: $pageName pour ${userInfo['user_name']}',
          );
        }

        savedCount++;
      } catch (e) {
        errors.add('Page ${page['name']}: $e');
        debugPrint('❌ Erreur enregistrement page: $e');
      }
    }

    // Afficher les erreurs s'il y en a
    if (errors.isNotEmpty) {
      debugPrint('⚠️ Erreurs lors de l\'enregistrement:');
      for (var error in errors) {
        debugPrint('   - $error');
      }
    }

    return savedCount;
  }

  // Fonction pour supprimer une page (nécessite seller_id)
  Future<void> _deletePage(
    String pageId,
    String sellerId,
    String pageName,
  ) async {
    try {
      final result = await supabase
          .from('facebook_pages')
          .delete()
          .eq('page_id', pageId)
          .eq('seller_id', sellerId);

      if (result != null) {
        await _loadSavedPages();
        if (mounted) {
          setState(() {
            status = 'Page "$pageName" supprimée';
          });
        }

        _showSuccessSnackbar('Page "$pageName" supprimée avec succès');
      }
    } catch (e) {
      debugPrint('❌ Erreur suppression page: $e');
      if (mounted) {
        setState(() {
          status = 'Erreur suppression: $e';
        });
      }

      _showErrorSnackbar('Erreur lors de la suppression: $e');
    }
  }

  // Fonction pour rafraîchir manuellement
  Future<void> _refreshData() async {
    setState(() {
      isLoading = true;
      status = 'Rafraîchissement des données...';
    });

    await _loadSavedPages();

    setState(() {
      isLoading = false;
      status = 'Données rafraîchies ✅';
    });

    _showSuccessSnackbar('Données mises à jour');
  }

  // Fonctions d'affichage des notifications
  void _showSuccessSnackbar(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: Colors.green,
        duration: const Duration(seconds: 2),
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  void _showErrorSnackbar(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: Colors.red,
        duration: const Duration(seconds: 3),
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  // Widget pour afficher une page sauvegardée
  Widget _buildSavedPageCard(Map<String, dynamic> page) {
    final pageName = page['page_name']?.toString() ?? 'Sans nom';
    final pageId = page['page_id']?.toString() ?? 'N/A';
    final sellerName = page['seller_name']?.toString() ?? 'Inconnu';
    final sellerId = page['seller_id']?.toString() ?? '';
    final category = page['category']?.toString() ?? 'Non spécifiée';
    final isActive = page['is_active'] == true;
    final createdAt = page['created_at']?.toString();

    return Card(
      margin: const EdgeInsets.only(bottom: 8),
      elevation: 2,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(
          color: isActive ? Colors.green.shade200 : Colors.grey.shade300,
          width: 1,
        ),
      ),
      child: InkWell(
        onTap: () {
          // Afficher les détails de la page
          _showPageDetails(page);
        },
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  CircleAvatar(
                    backgroundColor: isActive ? Colors.green : Colors.grey,
                    radius: 20,
                    child: const Icon(
                      Icons.pages,
                      size: 18,
                      color: Colors.white,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          pageName,
                          style: const TextStyle(
                            fontWeight: FontWeight.w600,
                            fontSize: 16,
                          ),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                        const SizedBox(height: 2),
                        Text(
                          'ID: $pageId',
                          style: TextStyle(
                            fontSize: 12,
                            color: Colors.grey.shade600,
                          ),
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.delete, color: Colors.red, size: 20),
                    onPressed: () => _showDeleteConfirmation(
                      pageId,
                      sellerId,
                      pageName,
                      sellerName,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Divider(height: 1, color: Colors.grey.shade300),
              const SizedBox(height: 8),
              Row(
                children: [
                  Icon(Icons.person, size: 14, color: Colors.blue.shade600),
                  const SizedBox(width: 6),
                  Text(
                    sellerName,
                    style: TextStyle(
                      fontSize: 12,
                      color: Colors.blue.shade800,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                  const SizedBox(width: 16),
                  Icon(Icons.category, size: 14, color: Colors.orange.shade600),
                  const SizedBox(width: 6),
                  Text(
                    category,
                    style: TextStyle(
                      fontSize: 12,
                      color: Colors.orange.shade800,
                    ),
                  ),
                  const Spacer(),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 2,
                    ),
                    decoration: BoxDecoration(
                      color: isActive
                          ? Colors.green.shade50
                          : Colors.grey.shade200,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: isActive
                            ? Colors.green.shade300
                            : Colors.grey.shade400,
                        width: 1,
                      ),
                    ),
                    child: Text(
                      isActive ? 'ACTIVE' : 'INACTIVE',
                      style: TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.bold,
                        color: isActive
                            ? Colors.green.shade800
                            : Colors.grey.shade700,
                      ),
                    ),
                  ),
                ],
              ),
              if (createdAt != null) ...[
                const SizedBox(height: 4),
                Text(
                  'Créé: ${createdAt.substring(0, 10)}',
                  style: TextStyle(fontSize: 10, color: Colors.grey.shade500),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  // Afficher les détails d'une page
  void _showPageDetails(Map<String, dynamic> page) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(page['page_name']?.toString() ?? 'Détails de la page'),
        content: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              _buildDetailItem('ID Page', page['page_id']?.toString()),
              _buildDetailItem('Nom', page['page_name']?.toString()),
              _buildDetailItem('Propriétaire', page['seller_name']?.toString()),
              _buildDetailItem(
                'ID Propriétaire',
                page['seller_id']?.toString(),
              ),
              _buildDetailItem('Catégorie', page['category']?.toString()),
              _buildDetailItem(
                'Statut',
                page['is_active'] == true ? 'Active' : 'Inactive',
              ),
              _buildDetailItem('Créée le', page['created_at']?.toString()),
              _buildDetailItem(
                'Dernière mise à jour',
                page['updated_at']?.toString(),
              ),
              if (page['tasks'] is List &&
                  (page['tasks'] as List).isNotEmpty) ...[
                const SizedBox(height: 8),
                const Text(
                  'Permissions:',
                  style: TextStyle(fontWeight: FontWeight.bold),
                ),
                Wrap(
                  spacing: 4,
                  children: (page['tasks'] as List)
                      .map<Widget>(
                        (task) => Chip(
                          label: Text(task.toString()),
                          backgroundColor: Colors.blue.shade50,
                          labelStyle: const TextStyle(fontSize: 10),
                        ),
                      )
                      .toList(),
                ),
              ],
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Fermer'),
          ),
        ],
      ),
    );
  }

  Widget _buildDetailItem(String label, String? value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 120,
            child: Text(
              '$label:',
              style: const TextStyle(fontWeight: FontWeight.w500),
            ),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              value ?? 'Non spécifié',
              style: TextStyle(color: Colors.grey.shade700),
            ),
          ),
        ],
      ),
    );
  }

  // Confirmation de suppression
  void _showDeleteConfirmation(
    String pageId,
    String sellerId,
    String pageName,
    String sellerName,
  ) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Confirmer la suppression'),
        content: Text(
          'Voulez-vous vraiment supprimer la page "$pageName" du vendeur "$sellerName"?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Annuler'),
          ),
          TextButton(
            onPressed: () {
              Navigator.pop(context);
              _deletePage(pageId, sellerId, pageName);
            },
            style: TextButton.styleFrom(foregroundColor: Colors.red),
            child: const Text('Supprimer'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Facebook Live Commerce"),
        backgroundColor: Colors.blue.shade700,
        elevation: 2,
        actions: [
          // Badge avec le nombre de pages sauvegardées
          Container(
            margin: const EdgeInsets.only(right: 8),
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(20),
            ),
            child: Row(
              children: [
                const Icon(Icons.pages, size: 16, color: Colors.blue),
                const SizedBox(width: 4),
                Text(
                  '$savedPagesCount',
                  style: const TextStyle(
                    color: Colors.blue,
                    fontWeight: FontWeight.bold,
                    fontSize: 14,
                  ),
                ),
              ],
            ),
          ),
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: _refreshData,
            tooltip: 'Actualiser',
          ),
        ],
      ),
      body: Column(
        children: [
          // Section WebView
          Expanded(
            flex: 2,
            child: Stack(
              children: [
                WebViewWidget(controller: controller),
                if (isLoading)
                  Container(
                    color: Colors.black.withValues(alpha: 128),
                    child: Center(
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          const CircularProgressIndicator(
                            color: Colors.blue,
                            strokeWidth: 3,
                          ),
                          const SizedBox(height: 20),
                          Text(
                            status,
                            style: const TextStyle(
                              color: Colors.white,
                              fontWeight: FontWeight.bold,
                              fontSize: 16,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
          ),

          // Section informations et pages sauvegardées
          Expanded(
            flex: 1,
            child: Container(
              decoration: BoxDecoration(
                color: Colors.grey.shade50,
                borderRadius: const BorderRadius.only(
                  topLeft: Radius.circular(20),
                  topRight: Radius.circular(20),
                ),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withValues(alpha: 26),
                    blurRadius: 10,
                    offset: const Offset(0, -5),
                  ),
                ],
              ),
              child: Column(
                children: [
                  // En-tête avec statut
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: const BorderRadius.only(
                        topLeft: Radius.circular(20),
                        topRight: Radius.circular(20),
                      ),
                      border: Border(
                        bottom: BorderSide(color: Colors.grey.shade300),
                      ),
                    ),
                    child: Row(
                      children: [
                        Icon(
                          status.contains('❌')
                              ? Icons.error
                              : status.contains('✅')
                                  ? Icons.check_circle
                                  : Icons.info,
                          color: status.contains('❌')
                              ? Colors.red
                              : status.contains('✅')
                                  ? Colors.green
                                  : Colors.blue,
                          size: 24,
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Text(
                            status,
                            style: TextStyle(
                              fontWeight: FontWeight.w500,
                              fontSize: 14,
                              color: status.contains('❌')
                                  ? Colors.red
                                  : status.contains('✅')
                                      ? Colors.green
                                      : Colors.blue,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),

                  // Liste des pages sauvegardées
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              const Text(
                                "📊 Pages enregistrées",
                                style: TextStyle(
                                  fontWeight: FontWeight.bold,
                                  fontSize: 16,
                                ),
                              ),
                              Chip(
                                label: Text('$savedPagesCount page(s)'),
                                backgroundColor: Colors.blue.shade100,
                                labelStyle: const TextStyle(
                                  color: Colors.blue,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),

                          // Liste des pages ou message vide
                          if (savedPages.isEmpty)
                            Expanded(
                              child: Center(
                                child: Column(
                                  mainAxisAlignment: MainAxisAlignment.center,
                                  children: [
                                    Icon(
                                      Icons.pages_outlined,
                                      size: 60,
                                      color: Colors.grey.shade400,
                                    ),
                                    const SizedBox(height: 16),
                                    Text(
                                      "Aucune page enregistrée",
                                      style: TextStyle(
                                        color: Colors.grey.shade600,
                                        fontSize: 16,
                                      ),
                                    ),
                                    const SizedBox(height: 8),
                                    Text(
                                      "Connectez-vous à Facebook pour ajouter vos pages",
                                      textAlign: TextAlign.center,
                                      style: TextStyle(
                                        color: Colors.grey.shade500,
                                        fontSize: 14,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            )
                          else
                            Expanded(
                              child: RefreshIndicator(
                                onRefresh: _loadSavedPages,
                                child: ListView.builder(
                                  itemCount: savedPages.length,
                                  itemBuilder: (context, index) {
                                    return _buildSavedPageCard(
                                      savedPages[index],
                                    );
                                  },
                                ),
                              ),
                            ),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}