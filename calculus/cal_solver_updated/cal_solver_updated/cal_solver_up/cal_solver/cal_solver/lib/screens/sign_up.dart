import 'package:flutter/material.dart';
import 'package:cal_solver/services/auth_services.dart';
import 'package:provider/provider.dart';
import 'package:cal_solver/providers/theme_provider.dart';

class SignupScreen extends StatefulWidget {
  const SignupScreen({super.key});

  @override
  State<SignupScreen> createState() => _SignupScreenState();
}

class _SignupScreenState extends State<SignupScreen> {
  final _formKey = GlobalKey<FormState>();
  final _authService = AuthService();

  // Controllers
  final _fullNameController = TextEditingController();
  final _emailController = TextEditingController();
  final _usernameController = TextEditingController();
  final _passwordController = TextEditingController();
  final _confirmController = TextEditingController();

  bool _isPasswordVisible = false;
  bool _isConfirmVisible = false;
  String errorMessage = '';
  bool isLoading = false;

  Future<void> _signup() async {
    setState(() {
      isLoading = true;
      errorMessage = '';
    });

    final result = await _authService.signup(
      _fullNameController.text.trim(),
      _usernameController.text.trim(),
      _emailController.text.trim(),
      _passwordController.text.trim(),
    );

    setState(() => isLoading = false);

    if (result['status'] == 201) {
      Navigator.pushReplacementNamed(context, '/login');
    } else {
      setState(() {
        errorMessage = result['body']['message'] ?? 'Signup failed';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final themeProvider = Provider.of<ThemeProvider>(context);

    return Scaffold(
      resizeToAvoidBottomInset: true,
      backgroundColor: themeProvider.isDarkMode
          ? const Color(0xFF0F172A)
          : Colors.white,
      body: Container(
        height: double.infinity,
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [Color(0xFF0F172A), Color(0xFF6366F1), Color(0xFF8B5CF6)],
          ),
        ),
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 30.0),
          child: Form(
            key: _formKey,
            child: Column(
              children: [
                const SizedBox(height: 80),
                Text(
                  'JOIN US',
                  style: TextStyle(
                    color: themeProvider.isDarkMode ? Colors.white : Colors.black87,
                    fontSize: 36,
                    fontWeight: FontWeight.bold,
                    letterSpacing: 2,
                  ),
                ),
                const SizedBox(height: 30),

                // Full Name
                customTextField(
                  label: 'FULL NAME',
                  icon: Icons.person_outline,
                  controller: _fullNameController,
                  validator: (v) => v!.isEmpty ? "Enter your name" : null,
                ),
                const SizedBox(height: 15),

                // Email
                customTextField(
                  label: 'EMAIL',
                  icon: Icons.mail_outline,
                  controller: _emailController,
                  validator: (v) {
                    final emailValid = RegExp(
                            r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]+$")
                        .hasMatch(v!);
                    return emailValid ? null : "Enter a valid email";
                  },
                ),
                const SizedBox(height: 15),

                // Username
                customTextField(
                  label: 'USERNAME',
                  icon: Icons.alternate_email,
                  controller: _usernameController,
                  validator: (v) => v!.length < 3 ? "Username too short" : null,
                ),
                const SizedBox(height: 15),

                // Password
                customTextField(
                  label: 'PASSWORD',
                  icon: _isPasswordVisible
                      ? Icons.visibility
                      : Icons.visibility_off,
                  controller: _passwordController,
                  isPassword: !_isPasswordVisible,
                  onIconPressed: () {
                    setState(() => _isPasswordVisible = !_isPasswordVisible);
                  },
                  validator: (v) =>
                      v!.length < 6 ? "Minimum 6 characters" : null,
                ),
                const SizedBox(height: 15),

                // Confirm Password
                customTextField(
                  label: 'CONFIRM PASSWORD',
                  icon: _isConfirmVisible
                      ? Icons.visibility
                      : Icons.visibility_off,
                  controller: _confirmController,
                  isPassword: !_isConfirmVisible,
                  onIconPressed: () {
                    setState(() => _isConfirmVisible = !_isConfirmVisible);
                  },
                  validator: (v) =>
                      v != _passwordController.text ? "Passwords do not match" : null,
                ),

                if (errorMessage.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 10),
                    child: Text(
                      errorMessage,
                      style: const TextStyle(color: Colors.orangeAccent),
                    ),
                  ),

                const SizedBox(height: 40),

                // Signup Button
                Container(
                  width: double.infinity,
                  height: 55,
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(30),
                    gradient: const LinearGradient(
                                          colors: [Color.fromARGB(255, 71, 74, 255), Color.fromARGB(255, 126, 71, 255)],

                    ),
                  ),
                  child: ElevatedButton(
                    onPressed: isLoading
                        ? null
                        : () {
                            if (_formKey.currentState!.validate()) {
                              _signup();
                            }
                          },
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
                            'SIGN UP',
                            style: TextStyle(
                              fontSize: 18,
                              fontWeight: FontWeight.bold,
                              color: Colors.white,
                            ),
                          ),
                  ),
                ),

                const SizedBox(height: 20),

                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Text(
                      "Already have an account? ",
                      style: TextStyle(color: themeProvider.isDarkMode ? Colors.white70 : Colors.grey.shade600),
                    ),
                    TextButton(
                      onPressed: () =>
                          Navigator.pushReplacementNamed(context, '/login'),
                      child: const Text(
                        "Log in",
                        style: TextStyle(
                          color: Color.fromARGB(255, 255, 255, 255),
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 50),
              ],
            ),
          ),
        ),
      ),
    );
  }

  // UI stays EXACTLY same
  Widget customTextField({
    required String label,
    required IconData icon,
    bool isPassword = false,
    TextEditingController? controller,
    String? Function(String?)? validator,
    VoidCallback? onIconPressed,
  }) {
    final themeProvider = Provider.of<ThemeProvider>(context);
    return TextFormField(
      controller: controller,
      obscureText: isPassword,
      validator: validator,
      style: TextStyle(color: themeProvider.isDarkMode ? Colors.white : Colors.black87),
      decoration: InputDecoration(
        filled: true,
        fillColor: themeProvider.isDarkMode ? Colors.white.withOpacity(0.1) : Colors.grey.shade100,
        hintText: label,
        hintStyle: TextStyle(
          color: themeProvider.isDarkMode ? Colors.white54 : Colors.grey.shade500,
          fontSize: 14,
        ),
        contentPadding:
            const EdgeInsets.symmetric(horizontal: 20, vertical: 18),
        suffixIcon: IconButton(
          icon: Icon(
            icon,
            color: themeProvider.isDarkMode ? Colors.white54 : Colors.grey.shade500,
            size: 20,
          ),
          onPressed: onIconPressed,
        ),
        errorStyle: const TextStyle(color: Colors.orangeAccent),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(20),
          borderSide: BorderSide(
            color: themeProvider.isDarkMode ? Colors.white30 : Colors.grey.shade300,
          ),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(20),
          borderSide: BorderSide(
            color: themeProvider.isDarkMode ? Colors.white30 : Colors.grey.shade300,
          ),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(20),
          borderSide: const BorderSide(color: Color(0xFF6366F1)),
        ),
      ),
    );
  }
}
