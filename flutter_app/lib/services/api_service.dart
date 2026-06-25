import 'dart:convert';
import 'package:http/http.dart' as http;
import '../models/sensor_reading.dart';
import '../models/patient.dart';

class ApiService {
  final String baseUrl;

  ApiService({required this.baseUrl});

  // Auth: Login
  async Future<Map<String, dynamic>> login(String username, String password) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/api/auth/login'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'username': username, 'password': password}),
      );
      return jsonDecode(response.body);
    } catch (e) {
      return {'message': 'Connection error to backend: $e'};
    }
  }

  // Auth: Register
  Future<Map<String, dynamic>> register(String username, String email, String password) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/api/auth/register'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'username': username, 'email': email, 'password': password}),
      );
      return jsonDecode(response.body);
    } catch (e) {
      return {'message': 'Connection error to backend: $e'};
    }
  }

  // Fetch Latest Sensor Reading
  Future<SensorReading?> fetchLatestSensorReading(int userId) async {
    try {
      final response = await http.get(Uri.parse('$baseUrl/api/telemetry/latest/$userId'));
      if (response.statusCode == 200) {
        return SensorReading.fromJson(jsonDecode(response.body));
      }
    } catch (e) {
      print("Error fetching latest telemetry: $e");
    }
    return null;
  }

  // Submit screening packet for diagnosis
  Future<Map<String, dynamic>?> evaluateScreening({
    required int userId,
    required PatientQuestionnaire survey,
    required double mq135,
    required double mq3,
    required double mq7,
    required double ph,
    required double ec,
  }) async {
    try {
      final body = {
        'user_id': userId,
        'mq135_ppm': mq135,
        'mq3_ppm': mq3,
        'mq7_ppm': mq7,
        'saliva_ph': ph,
        'saliva_ec': ec,
        ...survey.toJson(),
      };

      final response = await http.post(
        Uri.parse('$baseUrl/api/predict'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode(body),
      );

      if (response.statusCode == 200) {
        return jsonDecode(response.body);
      }
    } catch (e) {
      print("Error evaluating risk screening: $e");
    }
    return null;
  }

  // Fetch historical logs list
  Future<List<dynamic>> fetchHistoryLogs(int userId) async {
    try {
      final response = await http.get(Uri.parse('$baseUrl/api/history/$userId'));
      if (response.statusCode == 200) {
        return jsonDecode(response.body);
      }
    } catch (e) {
      print("Error fetching screening history: $e");
    }
    return [];
  }
}
