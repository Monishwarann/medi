import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import 'screens/login_screen.dart';
import 'screens/dashboard_screen.dart';
import 'screens/questionnaire_screen.dart';
import 'screens/history_screen.dart';

void main() {
  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => UserStateProvider()),
      ],
      child: const OncoScreenApp(),
    ),
  );
}

class OncoScreenApp extends StatelessWidget {
  const OncoScreenApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Onco-Screen IoT',
      debugShowCheckedModeBanner: false,
      themeMode: ThemeMode.dark, // Defaulting to premium dark mode
      darkTheme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF0B0F19),
        primaryColor: const Color(0xFF3B82F6),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF3B82F6),
          secondary: Color(0xFF8B5CF6),
          surface: Color(0xFF131926),
          background: Color(0xFF0B0F19),
          error: Color(0xFFEF4444),
        ),
        textTheme: GoogleFonts.outfitTextTheme(ThemeData.dark().textTheme).copyWith(
          titleLarge: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 22),
          bodyMedium: GoogleFonts.outfit(color: const Color(0xFF9CA3AF)),
        ),
        cardTheme: CardTheme(
          color: const Color(0xFF1E293B).withOpacity(0.65),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: const BorderSide(color: Colors.white10, width: 1),
          ),
          elevation: 8,
        ),
      ),
      initialRoute: '/',
      routes: {
        '/': (context) => const LoginScreen(),
        '/dashboard': (context) => const DashboardScreen(),
        '/questionnaire': (context) => const QuestionnaireScreen(),
        '/history': (context) => const HistoryScreen(),
      },
    );
  }
}

// User state manager
class UserStateProvider with ChangeNotifier {
  int? _userId;
  String? _username;
  String? _email;
  
  // Flask Endpoint Host Configurations
  // Defaults to localhost for emulator testing. Update as needed.
  String _baseUrl = "http://10.0.2.2:5000"; 

  int? get userId => _userId;
  String? get username => _username;
  String? get email => _email;
  String get baseUrl => _baseUrl;

  void setUser(int id, String name, String mail) {
    _userId = id;
    _username = name;
    _email = mail;
    notifyListeners();
  }

  void setBaseUrl(String url) {
    _baseUrl = url;
    notifyListeners();
  }

  void clearUser() {
    _userId = null;
    _username = null;
    _email = null;
    notifyListeners();
  }
}
