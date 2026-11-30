import '../services/auth_token_store.dart';
import 'dev_user_config.dart';

class ApiConfig {
  // For macOS/desktop development, use your machine's IP address
  // Replace this with your actual machine IP (e.g., 192.168.x.x or 10.0.x.x)
  // You can find it by running: ipconfig getifaddr en0 (on macOS)
  //
  // You can also set it at build/run time without editing this file:
  //   flutter run   --dart-define=SERVER_IP=192.168.1.5 --dart-define=SERVER_PORT=8000
  //   flutter build apk --dart-define=SERVER_IP=192.168.1.5
  // If nothing is passed, the defaults below are used.
  static const String serverIp =
      String.fromEnvironment('SERVER_IP', defaultValue: "192.168.100.9");
  static const String serverPort =
      String.fromEnvironment('SERVER_PORT', defaultValue: "8000");

  static String get serverHost => "$serverIp:$serverPort";
  static const String baseUrl = "http://$serverIp:$serverPort/api";
  static const String imageBaseUrl = "http://$serverIp:$serverPort";

  static String getBaseUrl() {
    return baseUrl;
  }

  /// Authenticated requests: Bearer JWT only.
  /// Pre-login (resolve/login/signup): optional X-Org-Code, never api_key.
  static Map<String, String> getHeaders({bool json = false, bool includeOrgCode = false}) {
    final headers = <String, String>{};
    final token = AuthTokenStore.token;
    if (token != null && token.isNotEmpty) {
      headers['Authorization'] = 'Bearer $token';
    }
    if (includeOrgCode && DevUserConfig.orgCode.trim().isNotEmpty) {
      headers['X-Org-Code'] = DevUserConfig.orgCode.trim();
    }
    if (json) {
      headers['Content-Type'] = 'application/json';
    }
    return headers;
  }

  static String getWsBaseUrl() {
    final api = getBaseUrl();
    if (api.startsWith('https://')) {
      return api.replaceFirst('https://', 'wss://').replaceFirst('/api', '');
    }
    return api.replaceFirst('http://', 'ws://').replaceFirst('/api', '');
  }
}
