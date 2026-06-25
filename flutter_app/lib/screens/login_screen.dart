import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../main.dart';
import '../services/api_service.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _usernameController = TextEditingController(text: 'demo');
  final _passwordController = TextEditingController(text: 'password123');
  final _ipController = TextEditingController(text: '10.0.2.2:5000'); // Default emulator localhost proxy
  
  bool _isLogin = true;
  final _emailController = TextEditingController();
  bool _isLoading = false;

  void _submit() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() => _isLoading = true);
    final provider = Provider.of<UserStateProvider>(context, listen: false);
    
    // Ensure clean scheme configuration
    String url = _ipController.text.trim();
    if (!url.startsWith('http')) {
      url = 'http://$url';
    }
    provider.setBaseUrl(url);

    final api = ApiService(baseUrl: url);
    
    if (_isLogin) {
      final res = await api.login(_usernameController.text, _passwordController.text);
      setState(() => _isLoading = false);

      if (res.containsKey('user_id')) {
        provider.setUser(res['user_id'], res['username'], res['email']);
        if (mounted) Navigator.pushReplacementNamed(context, '/dashboard');
      } else {
        _showError(res['message'] ?? 'Login failed');
      }
    } else {
      final res = await api.register(_usernameController.text, _emailController.text, _passwordController.text);
      setState(() => _isLoading = false);

      if (res.containsKey('user_id')) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Registration successful! Please login.')),
        );
        setState(() => _isLogin = true);
      } else {
        _showError(res['message'] ?? 'Registration failed');
      }
    }
  }

  void _showError(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message), backgroundColor: Colors.redAccent),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Center(
        child: SingleChildScrollView(
          child: Padding(
            padding: const EdgeInsets.all(24.0),
            child: Form(
              key: _formKey,
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Icon(Icons.shield_outlined, size: 72, color: Color(0xFF3B82F6)),
                  const SizedBox(height: 16),
                  Text(
                    'ONCO-SCREEN IoT',
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(fontSize: 26, letterSpacing: 1.5),
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'Non-Invasive Pancreatic Screening Panel',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: Colors.grey),
                  ),
                  const SizedBox(height: 32),
                  
                  // Server IP
                  TextFormField(
                    controller: _ipController,
                    decoration: InputDecoration(
                      labelText: 'Flask Server IP / Port',
                      hintText: 'e.g., 192.168.1.100:5000',
                      prefixIcon: const Icon(Icons.dns_outlined),
                      border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
                    ),
                    validator: (v) => v!.isEmpty ? 'Enter Flask Host endpoint' : null,
                  ),
                  const SizedBox(height: 16),
                  
                  // Username
                  TextFormField(
                    controller: _usernameController,
                    decoration: InputDecoration(
                      labelText: 'Username',
                      prefixIcon: const Icon(Icons.person_outline),
                      border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
                    ),
                    validator: (v) => v!.isEmpty ? 'Enter username' : null,
                  ),
                  const SizedBox(height: 16),
                  
                  // Email (Optional for signup)
                  if (!_isLogin) ...[
                    TextFormField(
                      controller: _emailController,
                      decoration: InputDecoration(
                        labelText: 'Email Address',
                        prefixIcon: const Icon(Icons.email_outlined),
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
                      ),
                      validator: (v) => v!.isEmpty ? 'Enter email' : null,
                    ),
                    const SizedBox(height: 16),
                  ],

                  // Password
                  TextFormField(
                    controller: _passwordController,
                    obscureText: true,
                    decoration: InputDecoration(
                      labelText: 'Password',
                      prefixIcon: const Icon(Icons.lock_outline),
                      border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
                    ),
                    validator: (v) => v!.isEmpty ? 'Enter password' : null,
                  ),
                  const SizedBox(height: 24),
                  
                  _isLoading
                      ? const Center(child: CircularProgressIndicator())
                      : ElevatedButton(
                          onPressed: _submit,
                          style: ElevatedButton.styleFrom(
                            backgroundColor: const Color(0xFF3B82F6),
                            padding: const EdgeInsets.symmetric(vertical: 16),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          ),
                          child: Text(_isLogin ? 'Sign In' : 'Register Account', style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                        ),
                  
                  const SizedBox(height: 16),
                  TextButton(
                    onPressed: () => setState(() => _isLogin = !_isLogin),
                    child: Text(_isLogin ? "Don't have an account? Sign Up" : "Already registered? Sign In"),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
