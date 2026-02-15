import 'dart:convert';
import 'dart:typed_data';
import 'package:http/http.dart' as http;
import 'package:cross_file/cross_file.dart';
import 'package:http_parser/http_parser.dart';

class CalculusOcrService {
  static const String baseUrl = 'http://192.168.18.117:5000'; // Your Flask backend

  static Future<Map<String, dynamic>> solveFromImage(XFile imageFile, String? token) async {
    try {
      var uri = Uri.parse('$baseUrl/calculus/solve');

      // Read image bytes
      Uint8List imageBytes = await imageFile.readAsBytes();

      // Determine MIME type (default to PNG)
      String mimeType = imageFile.mimeType ?? 'image/png';
      var mimeParts = mimeType.split('/');

      // Create multipart request
      var request = http.MultipartRequest('POST', uri);
      request.files.add(
        http.MultipartFile.fromBytes(
          'image',           // must match Flask: request.files['image']
          imageBytes,
          filename: imageFile.name,
          contentType: MediaType(mimeParts[0], mimeParts[1]),
        ),
      );

      // Add token if available
      if (token != null) {
        request.headers['Authorization'] = 'Bearer $token';
      }

      // Send request
      var response = await request.send();
      var responseData = await response.stream.bytesToString();

      if (response.statusCode == 200) {
        return json.decode(responseData);
      } else {
        throw Exception('Failed to solve problem: ${response.statusCode} - $responseData');
      }
    } catch (e) {
      throw Exception('Error uploading image: $e');
    }
  }
}
