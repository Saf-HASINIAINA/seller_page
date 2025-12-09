// library flutter_application_1.models.facebook_data;
class FacebookData {
  final String token;
  final String userId;
  final String userName;
  final String pageId;
  final String pageName;
  final String pageAccessToken;
  final String? category;
  final List<String> tasks;

  FacebookData({
    required this.token,
    required this.userId,
    required this.userName,
    required this.pageId,
    required this.pageName,
    required this.pageAccessToken,
    this.category,
    required this.tasks,
  });

  factory FacebookData.fromHtmlResponse(Map<String, dynamic> data) {
    final selectedPage = data['selected_page'] as Map<String, dynamic>;
    
    return FacebookData(
      token: data['token']?.toString() ?? '',
      userId: data['user_id']?.toString() ?? '',
      userName: data['user_name']?.toString() ?? '',
      pageId: selectedPage['id']?.toString() ?? '',
      pageName: selectedPage['name']?.toString() ?? '',
      pageAccessToken: selectedPage['access_token']?.toString() ?? '',
      category: selectedPage['category']?.toString(),
      tasks: selectedPage['tasks'] is List
          ? List<String>.from(selectedPage['tasks'])
          : <String>[],
    );
  }

  Map<String, dynamic> toFastApiFormat() {
    return {
      'page_token': token,
      'user_id': userId,
      'user_name': userName,
      'selected_page': {
        'page_id': pageId,
        'page_name': pageName,
        'access_token': pageAccessToken,
        'category': category,
        'tasks': tasks,
      },
      'pages': [],
      'token_expires_in': 5184000,
    };
  }

  Map<String, dynamic> toSupabaseFormat() {
    return {
      'page_id': pageId,
      'page_name': pageName,
      'page_token': pageAccessToken,
      'access_token': token,
      'seller_id': userId,
      'seller_name': userName,
      'category': category,
      'tasks': tasks,
      'is_active': true,
      'refresh_count': 0,
      'created_at': DateTime.now().toIso8601String(),
      'updated_at': DateTime.now().toIso8601String(),
    };
  }
}