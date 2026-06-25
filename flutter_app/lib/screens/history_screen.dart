import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../main.dart';
import '../services/api_service.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  List<dynamic> _logs = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadHistory();
  }

  Future<void> _loadHistory() async {
    final provider = Provider.of<UserStateProvider>(context, listen: false);
    final api = ApiService(baseUrl: provider.baseUrl);
    
    final logs = await api.fetchHistoryLogs(provider.userId ?? 1);
    
    if (mounted) {
      setState(() {
        _logs = logs;
        _isLoading = false;
      });
    }
  }

  void _downloadReportPdf(int logId) {
    final provider = Provider.of<UserStateProvider>(context, listen: false);
    final urlString = '${provider.baseUrl}/api/generate-pdf/$logId';
    
    // In a physical Flutter deployment, you would import 'url_launcher/url_launcher.dart'
    // and call: launchUrl(Uri.parse(urlString), mode: LaunchMode.externalApplication);
    //
    // For educational code display, we print it and show a dialog:
    print("Launching PDF Report URL: $urlString");
    
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Export Report'),
        content: Text('Open the following link in your browser to download the clinical PDF report:\n\n$urlString'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Dismiss'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Screening History Log')),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : _logs.isEmpty
              ? const Center(
                  child: Text('No historical screening reports found.', style: TextStyle(color: Colors.grey)),
                )
              : ListView.builder(
                  padding: const EdgeInsets.all(16),
                  itemCount: _logs.length,
                  itemBuilder: (context, index) {
                    final log = _logs[index];
                    final date = DateTime.parse(log['timestamp']).toLocal();
                    final dateStr = "${date.year}-${date.month.toString().padLeft(2, '0')}-${date.day.toString().padLeft(2, '0')} ${date.hour.toString().padLeft(2, '0')}:${date.minute.toString().padLeft(2, '0')}";
                    final score = log['pcri_score'];
                    final riskLevel = log['risk_level'];
                    final confidence = log['ai_confidence'];

                    Color riskColor = Colors.greenAccent;
                    if (riskLevel == 'Moderate') riskColor = Colors.amberAccent;
                    if (riskLevel == 'High') riskColor = Colors.redAccent;

                    return Card(
                      margin: const EdgeInsets.only(bottom: 12),
                      child: ListTile(
                        leading: Container(
                          width: 46,
                          height: 46,
                          decoration: BoxDecoration(
                            shape: BoxShape.circle,
                            border: Border.all(color: riskColor, width: 2),
                          ),
                          alignment: Alignment.center,
                          child: Text('$score', style: const TextStyle(fontWeight: FontWeight.bold, fontFamily: 'Courier')),
                        ),
                        title: Row(
                          children: [
                            Text(riskLevel, style: TextStyle(color: riskColor, fontWeight: FontWeight.bold)),
                            const SizedBox(width: 8),
                            Text('($confidence% Match)', style: const TextStyle(fontSize: 11, color: Colors.grey)),
                          ],
                        ),
                        subtitle: Text(dateStr, style: const TextStyle(fontSize: 12)),
                        trailing: IconButton(
                          icon: const Icon(Icons.picture_as_pdf_outlined, color: Colors.redAccent),
                          onPressed: () => _downloadReportPdf(log['id']),
                        ),
                      ),
                    );
                  },
                ),
    );
  }
}
