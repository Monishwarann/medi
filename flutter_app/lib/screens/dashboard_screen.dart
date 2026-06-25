import 'dart:async';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../main.dart';
import '../models/sensor_reading.dart';
import '../services/api_service.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  SensorReading? _latestReading;
  Timer? _pollingTimer;
  bool _isPolling = false;

  @override
  void initState() {
    super.initState();
    _startPolling();
  }

  @override
  void dispose() {
    _pollingTimer?.cancel();
    super.dispose();
  }

  void _startPolling() {
    final provider = Provider.of<UserStateProvider>(context, listen: false);
    final api = ApiService(baseUrl: provider.baseUrl);
    
    _pollingTimer = Timer.periodic(const Duration(seconds: 5), (timer) async {
      if (_isPolling) return;
      _isPolling = true;
      
      final reading = await api.fetchLatestSensorReading(provider.userId ?? 1);
      if (mounted && reading != null) {
        setState(() {
          _latestReading = reading;
        });
      }
      _isPolling = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    final provider = Provider.of<UserStateProvider>(context);
    
    return Scaffold(
      appBar: AppBar(
        title: const Text('ONCO-SCREEN Dashboard'),
        actions: [
          IconButton(
            icon: const Icon(Icons.history_outlined),
            onPressed: () => Navigator.pushNamed(context, '/history'),
          ),
          IconButton(
            icon: const Icon(Icons.logout_outlined),
            onPressed: () {
              provider.clearUser();
              Navigator.pushReplacementNamed(context, '/');
            },
          ),
        ],
      ),
      body: SingleChildScrollView(
        child: Padding(
          padding: const EdgeInsets.all(16.0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // User Greeting
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16.0),
                  child: Row(
                    children: [
                      const CircleAvatar(
                        backgroundColor: Color(0xFF3B82F6),
                        child: Icon(Icons.person, color: Colors.white),
                      ),
                      const SizedBox(width: 16),
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('Welcome, ${provider.username ?? "Patient"}', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 18)),
                          const Text('Device status: Connected (WiFi)', style: TextStyle(color: Colors.greenAccent, fontSize: 13)),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 20),

              // Sensor Grid Title
              const Text('Live Biomarker Stream', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
              const SizedBox(height: 10),

              // Sensor Grid
              GridView.count(
                crossAxisCount: 2,
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                mainAxisSpacing: 12,
                crossAxisSpacing: 12,
                childAspectRatio: 1.3,
                children: [
                  _buildSensorCard(
                    title: 'MQ135 VOC',
                    value: _latestReading != null ? '${_latestReading!.mq135Ppm.toStringAsFixed(1)}' : '35.0',
                    unit: 'PPM',
                    icon: Icons.air,
                    color: Colors.blueAccent,
                  ),
                  _buildSensorCard(
                    title: 'MQ3 Alcohol',
                    value: _latestReading != null ? '${_latestReading!.mq3Ppm.toStringAsFixed(1)}' : '12.0',
                    unit: 'PPM',
                    icon: Icons.local_bar_outlined,
                    color: Colors.pinkAccent,
                  ),
                  _buildSensorCard(
                    title: 'MQ7 CO',
                    value: _latestReading != null ? '${_latestReading!.mq7Ppm.toStringAsFixed(1)}' : '5.0',
                    unit: 'PPM',
                    icon: Icons.cloud_queue_outlined,
                    color: Colors.amberAccent,
                  ),
                  _buildSensorCard(
                    title: 'Saliva pH',
                    value: _latestReading != null ? '${_latestReading!.salivaPh.toStringAsFixed(2)}' : '7.00',
                    unit: 'pH',
                    icon: Icons.water_drop_outlined,
                    color: Colors.tealAccent,
                  ),
                  _buildSensorCard(
                    title: 'Saliva EC',
                    value: _latestReading != null ? '${_latestReading!.salivaEc.toStringAsFixed(2)}' : '2.80',
                    unit: 'mS/cm',
                    icon: Icons.electric_bolt_outlined,
                    color: Colors.purpleAccent,
                  ),
                  _buildSensorCard(
                    title: 'Ref Temp',
                    value: '36.6',
                    unit: '°C',
                    icon: Icons.thermostat_outlined,
                    color: Colors.redAccent,
                  ),
                ],
              ),
              const SizedBox(height: 24),

              // Actions Card
              ElevatedButton.icon(
                onPressed: () => Navigator.pushNamed(context, '/questionnaire'),
                icon: const Icon(Icons.analytics_outlined),
                label: const Text('Start Diagnostic Risk Scan'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF8B5CF6),
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                ),
              ),
              const SizedBox(height: 12),
              OutlinedButton.icon(
                onPressed: () => Navigator.pushNamed(context, '/history'),
                icon: const Icon(Icons.library_books_outlined),
                label: const Text('View Historical Screening PDF Reports'),
                style: OutlinedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  side: const BorderSide(color: Colors.white24),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildSensorCard({
    required String title,
    required String value,
    required String unit,
    required IconData icon,
    required Color color,
  }) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(title, style: const TextStyle(fontWeight: FontWeight.w500, fontSize: 13, color: Colors.grey)),
                Icon(icon, color: color, size: 20),
              ],
            ),
            Row(
              crossAxisAlignment: CrossAxisAlignment.baseline,
              textBaseline: TextBaseline.alphabetic,
              children: [
                Text(
                  value,
                  style: const TextStyle(
                    fontFamily: 'Courier',
                    fontWeight: FontWeight.bold,
                    fontSize: 22,
                  ),
                ),
                const SizedBox(width: 4),
                Text(unit, style: const TextStyle(fontSize: 12, color: Colors.grey)),
              ],
            )
          ],
        ),
      ),
    );
  }
}
