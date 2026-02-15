import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:image_picker/image_picker.dart';
import 'package:flutter/foundation.dart'; // kIsWeb
import 'package:shared_preferences/shared_preferences.dart'; // Add this import

class OcrService {
  final String baseUrl = 'http://192.168.18.117:5000';

  Future<Map<String, dynamic>?> extractAndSolve(XFile image) async {
    try {
      var request = http.MultipartRequest(
        'POST',
        Uri.parse('$baseUrl/ocr/predict'),
      );

      // Add Authorization header if user is logged in
      final prefs = await SharedPreferences.getInstance();
      final token = prefs.getString('token');
      if (token != null) {
        request.headers['Authorization'] = 'Bearer $token';
        print('[OCR Service] Token added to request');
      } else {
        print('[OCR Service] No token found - history will not be saved');
      }

      if (kIsWeb) {
        // 🌐 Flutter Web
        final bytes = await image.readAsBytes();
        request.files.add(
          http.MultipartFile.fromBytes(
            'image',
            bytes,
            filename: image.name,
          ),
        );
      } else {
        // 📱 Mobile / Desktop
        request.files.add(
          await http.MultipartFile.fromPath(
            'image',
            image.path,
          ),
        );
      }

      final response = await request.send();

      if (response.statusCode == 200) {
        final resBody = await response.stream.bytesToString();
        final decoded = jsonDecode(resBody);
        return decoded; // Returns the full response: latex, cleaned_question, question_type, solution, steps
      } else {
        print("OCR failed: ${response.statusCode}");
        return null;
      }
    } catch (e) {
      print("OCR ERROR: $e");
      return null;
    }
  }
}