import 'package:flutter/material.dart';
import 'package:cal_solver/services/auth_services.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:provider/provider.dart';
import 'package:cal_solver/providers/theme_provider.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _authService = AuthService();

  // Controllers (LOGIC ONLY)
  final _usernameController = TextEditingController();
  final _passwordController = TextEditingController();


  String errorMessage = '';
  bool isLoading = false;

  Future<void> _login() async {
    setState(() {
      isLoading = true;
      errorMessage = '';
    });

    final result = await _authService.login(
      _usernameController.text.trim(),
      _passwordController.text.trim(),
    );

    setState(() => isLoading = false);

    if (result['status'] == 200) {
  final body = result['body'];

  final prefs = await SharedPreferences.getInstance();
  await prefs.setString('token', body['token']);
  await prefs.setInt('user_id', body['user_id']);
  await prefs.setString('username', body['username']);
  await prefs.setString('full_name', body['full_name']);

  Navigator.pushReplacementNamed(context, '/profile');
}
 else {
      setState(() {
        errorMessage = result['body']['message'] ?? 'Invalid credentials';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final themeProvider = Provider.of<ThemeProvider>(context);

    return Scaffold(
      resizeToAvoidBottomInset: false,
      backgroundColor: themeProvider.isDarkMode
          ? const Color(0xFF0F172A)
          : Colors.white,
      body: Container(
        width: double.infinity,
        height: double.infinity,
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [Color(0xFF0F172A), Color(0xFF6366F1), Color(0xFF8B5CF6)],
          ),
        ),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 30.0),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Spacer(flex: 3),

              Text(
                'WELCOME BACK',
                textAlign: TextAlign.center,
                style: TextStyle(
                  color: themeProvider.isDarkMode ? Colors.white : Colors.black87,
                  fontSize: 32,
                  fontWeight: FontWeight.bold,
                  letterSpacing: 1.5,
                ),
              ),
              const SizedBox(height: 10),
              Text(
                'Please sign in to continue',
                style: TextStyle(
                  color: themeProvider.isDarkMode ? Colors.white70 : Colors.grey.shade600,
                  fontSize: 16,
                ),
              ),

              const SizedBox(height: 50),

              // USERNAME (UI SAME)
              customTextField(
                label: 'USERNAME',
                icon: Icons.person_outline,
                controller: _usernameController,
              ),
              const SizedBox(height: 15),

              // PASSWORD (UI SAME)
              customTextField(
                label: 'PASSWORD',
                icon: Icons.lock_outline,
                isPassword: true,
                controller: _passwordController,
              ),

              Align(
                alignment: Alignment.centerRight,
                child: TextButton(
                  onPressed: () {
                    Navigator.pushNamed(context, '/forgot');
                  },
                  child: Text(
                    "Forgot Password?",
                    style: TextStyle(
                      color: themeProvider.isDarkMode ? Colors.white54 : Colors.grey.shade500,
                      fontSize: 13,
                    ),
                  ),
                ),
              ),

              if (errorMessage.isNotEmpty)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Text(
                    errorMessage,
                    style: const TextStyle(color: Colors.orangeAccent),
                  ),
                ),

              const SizedBox(height: 20),

              // LOGIN BUTTON (UI SAME)
              Container(
                width: double.infinity,
                height: 55,
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(30),
                  gradient: const LinearGradient(
                    colors: [Color.fromARGB(255, 71, 74, 255), Color.fromARGB(255, 126, 71, 255)],
                  ),
                  boxShadow: [
                    BoxShadow(
                      color: const Color(0xFF6366F1).withOpacity(0.3),
                      blurRadius: 10,
                      offset: const Offset(0, 5),
                    ),
                  ],
                ),
                child: ElevatedButton(
                  onPressed: isLoading ? null : _login,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.transparent,
                    shadowColor: Colors.transparent,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(30),
                    ),
                  ),
                  child: isLoading
                      ? const CircularProgressIndicator(color: Colors.white)
                      : const Text(
                          'LOG IN',
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.bold,
                            color: Colors.white,
                          ),
                        ),
                ),
              ),

              const SizedBox(height: 25),

              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    "Don't have an account? ",
                    style: TextStyle(color: themeProvider.isDarkMode ? Colors.white70 : Colors.grey.shade600),
                  ),
                  TextButton(
                    onPressed: () {
                      Navigator.pushNamed(context, '/signup');
                    },
                    child: const Text(
                      "Sign Up",
                      style: TextStyle(
                        color: Color.fromARGB(255, 255, 255, 255),
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                ],
              ),

              const Spacer(flex: 2),
            ],
          ),
        ),
      ),
    );
  }

  Widget customTextField({
    required String label,
    required IconData icon,
    TextEditingController? controller,
    bool isPassword = false,
  }) {
    final themeProvider = Provider.of<ThemeProvider>(context);
    return Container(
      decoration: BoxDecoration(
        color: themeProvider.isDarkMode ? Colors.white.withOpacity(0.1) : Colors.grey.shade100,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: themeProvider.isDarkMode ? Colors.white30 : Colors.grey.shade300,
        ),
      ),
      child: TextField(
        controller: controller,
        obscureText: isPassword,
        style: TextStyle(
          color: themeProvider.isDarkMode ? Colors.white : Colors.black87,
        ),
        decoration: InputDecoration(
          contentPadding:
              const EdgeInsets.symmetric(horizontal: 20, vertical: 18),
          border: InputBorder.none,
          hintText: label,
          hintStyle: TextStyle(
            color: themeProvider.isDarkMode ? Colors.white54 : Colors.grey.shade500,
            fontSize: 14,
          ),
          prefixIcon: Icon(
            icon,
            color: themeProvider.isDarkMode ? Colors.white54 : Colors.grey.shade500,
          ),
        ),
      ),
    );
  }
}
