import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class AuthService {
  // ⚠️ IMPORTANT:
  // Android Emulator -> use http://10.0.2.2:5000
  // Physical Device  -> use your PC IP (e.g. http://192.168.1.100:5000)
  final String baseUrl = 'http://192.168.18.117:5000';

  // ---------- HELPER: SAFE JSON DECODE ----------
  Map<String, dynamic> _safeJsonDecode(String body) {
    try {
      return jsonDecode(body);
    } catch (_) {
      return {'message': body};
    }
  }
 // logout
  Future<void> logout() async {
    final prefs = await SharedPreferences.getInstance();

    // Remove auth-related data
    await prefs.remove('token');
    await prefs.remove('user');
    await prefs.remove('email');

    // OR if you want to be 100% safe
    // await prefs.clear();
  }


  // ---------- SIGNUP ----------
  Future<Map<String, dynamic>> signup(
    String fullName,
    String username,
    String email,
    String password,
  ) async {
    final response = await http.post(
      Uri.parse('$baseUrl/auth/signup'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'full_name': fullName,
        'username': username,
        'email': email,
        'password': password,
      }),
    );

    return {
      'status': response.statusCode,
      'body': _safeJsonDecode(response.body),
    };
  }

  // ---------- LOGIN ----------
  Future<Map<String, dynamic>> login(
    String username,
    String password,
  ) async {
    final response = await http.post(
      Uri.parse('$baseUrl/auth/login'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'username': username,
        'password': password,
      }),
    );

    final responseBody = _safeJsonDecode(response.body);

    // Save token and user info
    if (response.statusCode == 200 && responseBody['token'] != null) {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('token', responseBody['token']);

      if (responseBody['user_id'] != null) {
        await prefs.setInt('user_id', responseBody['user_id']);
      }
      if (responseBody['username'] != null) {
        await prefs.setString('username', responseBody['username']);
      }
      if (responseBody['full_name'] != null) {
        await prefs.setString('full_name', responseBody['full_name']);
      }
      if (responseBody['profile_picture'] != null) {
        await prefs.setString('profile_picture', responseBody['profile_picture']);
      }
    }

    return {
      'status': response.statusCode,
      'body': responseBody,
    };
  }

  // ---------- FORGOT PASSWORD ----------
  Future<Map<String, dynamic>> forgotPassword(String email) async {
    final response = await http.post(
      Uri.parse('$baseUrl/auth/forgot-password'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'email': email}),
    );

    return {
      'status': response.statusCode,
      'body': _safeJsonDecode(response.body),
    };
  }

  // ---------- RESET PASSWORD ----------

  // ---------- PROFILE PICTURE ----------

  Future<Map<String, dynamic>> uploadProfilePicture(String base64Image) async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString('token');

    if (token == null) {
      return {
        'status': 401,
        'body': {'message': 'Not authenticated'},
      };
    }

    try {
      final response = await http.post(
        Uri.parse('$baseUrl/auth/profile-picture'),
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $token',
        },
        body: jsonEncode({'profile_picture': base64Image}),
      );

      final responseBody = _safeJsonDecode(response.body);

      if (response.statusCode == 200 &&
          responseBody['profile_picture'] != null) {
        await prefs.setString(
            'profile_picture', responseBody['profile_picture']);
      }

      return {
        'status': response.statusCode,
        'body': responseBody,
      };
    } catch (e) {
      return {
        'status': 500,
        'body': {'message': 'Network error: $e'},
      };
    }
  }

  // ---------- GET PROFILE ----------
  Future<Map<String, dynamic>> getProfile() async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString('token');

    if (token == null) {
      return {
        'status': 401,
        'body': {'message': 'Not authenticated'},
      };
    }

    final response = await http.get(
      Uri.parse('$baseUrl/auth/profile'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $token',
      },
    );

    final responseBody = _safeJsonDecode(response.body);

    if (response.statusCode == 200) {
      if (responseBody['full_name'] != null) {
        await prefs.setString('full_name', responseBody['full_name']);
      }
      if (responseBody['username'] != null) {
        await prefs.setString('username', responseBody['username']);
      }
      if (responseBody['email'] != null) {
        await prefs.setString('email', responseBody['email']);
      }
      if (responseBody['profile_picture'] != null) {
        await prefs.setString(
            'profile_picture', responseBody['profile_picture']);
      } else {
        await prefs.remove('profile_picture');
      }
    }

    return {
      'status': response.statusCode,
      'body': responseBody,
    };
  }

  // ---------- DELETE PROFILE PICTURE ----------
  Future<Map<String, dynamic>> deleteProfilePicture() async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString('token');

    if (token == null) {
      return {
        'status': 401,
        'body': {'message': 'Not authenticated'},
      };
    }

    final response = await http.delete(
      Uri.parse('$baseUrl/auth/profile-picture'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $token',
      },
    );

    if (response.statusCode == 200) {
      await prefs.remove('profile_picture');
    }

    return {
      'status': response.statusCode,
      'body': _safeJsonDecode(response.body),
    };
  }

  // ---------- HISTORY ----------

  Future<Map<String, dynamic>> getHistory() async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString('token');

    if (token == null) {
      return {
        'status': 401,
        'body': {'message': 'Not authenticated'},
      };
    }

    final response = await http.get(
      Uri.parse('$baseUrl/history/get'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $token',
      },
    );

    return {
      'status': response.statusCode,
      'body': _safeJsonDecode(response.body),
    };
  }

  Future<Map<String, dynamic>> saveHistory(
    String? latex,
    String? cleanedQuestion,
    String? questionType,
    String? solution,
    String? steps,
    List<dynamic>? stepsList,
  ) async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString('token');

    if (token == null) {
      return {
        'status': 401,
        'body': {'message': 'Not authenticated'},
      };
    }

    final response = await http.post(
      Uri.parse('$baseUrl/history/save'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $token',
      },
      body: jsonEncode({
        'latex': latex,
        'cleaned_question': cleanedQuestion,
        'question_type': questionType,
        'solution': solution,
        'steps': steps,
        'steps_list': stepsList,
      }),
    );

    return {
      'status': response.statusCode,
      'body': _safeJsonDecode(response.body),
    };
  }

  Future<Map<String, dynamic>> deleteHistory(int historyId) async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString('token');

    if (token == null) {
      return {
        'status': 401,
        'body': {'message': 'Not authenticated'},
      };
    }

    final response = await http.delete(
      Uri.parse('$baseUrl/history/delete/$historyId'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $token',
      },
    );

    return {
      'status': response.statusCode,
      'body': _safeJsonDecode(response.body),
    };
  }

  Future<Map<String, dynamic>> clearHistory() async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString('token');

    if (token == null) {
      return {
        'status': 401,
        'body': {'message': 'Not authenticated'},
      };
    }

    final response = await http.delete(
      Uri.parse('$baseUrl/history/clear'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $token',
      },
    );

    return {
      'status': response.statusCode,
      'body': _safeJsonDecode(response.body),
    };
  }
}
