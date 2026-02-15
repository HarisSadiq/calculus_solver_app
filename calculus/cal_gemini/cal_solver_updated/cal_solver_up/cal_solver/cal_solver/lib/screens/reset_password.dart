// import 'package:flutter/material.dart';
// import 'package:provider/provider.dart';
// import 'package:cal_solver/providers/theme_provider.dart';
// import 'package:cal_solver/services/auth_services.dart';

// class ResetPasswordScreen extends StatefulWidget {
//   final String? token;

//   const ResetPasswordScreen({super.key, this.token});

//   @override
//   State<ResetPasswordScreen> createState() => _ResetPasswordScreenState();
// }

// class _ResetPasswordScreenState extends State<ResetPasswordScreen> {
//   final TextEditingController _passwordController = TextEditingController();
//   final TextEditingController _confirmPasswordController = TextEditingController();
//   bool _isLoading = false;
//   bool _obscurePassword = true;
//   bool _obscureConfirmPassword = true;

//   final AuthService _authService = AuthService();

//   @override
//   void initState() {
//     super.initState();
//     // Check if token is provided in URL parameters
//     WidgetsBinding.instance.addPostFrameCallback((_) {
//       final uri = Uri.parse(ModalRoute.of(context)!.settings.name ?? '');
//       final tokenFromUri = uri.queryParameters['token'];
//       if (tokenFromUri != null && widget.token == null) {
//         // Handle token from URL
//         _handleTokenFromUrl(tokenFromUri);
//       }
//     });
//   }

//   void _handleTokenFromUrl(String token) {
//     // You can store the token or handle it as needed
//     print('Token from URL: $token');
//   }

//   Future<void> _resetPassword() async {
//     final password = _passwordController.text.trim();
//     final confirmPassword = _confirmPasswordController.text.trim();

//     if (password.isEmpty) {
//       ScaffoldMessenger.of(context).showSnackBar(
//         const SnackBar(content: Text('Please enter a new password')),
//       );
//       return;
//     }

//     if (password.length < 6) {
//       ScaffoldMessenger.of(context).showSnackBar(
//         const SnackBar(content: Text('Password must be at least 6 characters')),
//       );
//       return;
//     }

//     if (password != confirmPassword) {
//       ScaffoldMessenger.of(context).showSnackBar(
//         const SnackBar(content: Text('Passwords do not match')),
//       );
//       return;
//     }

//     final token = widget.token;
//     if (token == null || token.isEmpty) {
//       ScaffoldMessenger.of(context).showSnackBar(
//         const SnackBar(content: Text('Invalid or missing reset token')),
//       );
//       return;
//     }

//     setState(() => _isLoading = true);

//     try {
//       final response = await _authService.forgotPassword(token, password);

//       if (response['status'] == 200) {
//         ScaffoldMessenger.of(context).showSnackBar(
//           const SnackBar(
//             content: Text('Password reset successfully! Please login with your new password.'),
//             backgroundColor: Colors.green,
//           ),
//         );

//         // Navigate to login screen
//         Navigator.pushReplacementNamed(context, '/login');
//       } else {
//         ScaffoldMessenger.of(context).showSnackBar(
//           SnackBar(
//             content: Text(response['body']['message'] ?? 'Failed to reset password'),
//             backgroundColor: Colors.red,
//           ),
//         );
//       }
//     } catch (e) {
//       ScaffoldMessenger.of(context).showSnackBar(
//         SnackBar(
//           content: Text('Error: $e'),
//           backgroundColor: Colors.red,
//         ),
//       );
//     } finally {
//       setState(() => _isLoading = false);
//     }
//   }

//   @override
//   Widget build(BuildContext context) {
//     final themeProvider = Provider.of<ThemeProvider>(context);

//     return Scaffold(
//       backgroundColor: themeProvider.isDarkMode
//           ? const Color(0xFF0F172A)
//           : Colors.white,
//       appBar: AppBar(
//         backgroundColor: Colors.transparent,
//         elevation: 0,
//         leading: IconButton(
//           icon: Icon(
//             Icons.arrow_back,
//             color: themeProvider.isDarkMode ? Colors.white : Colors.black,
//           ),
//           onPressed: () => Navigator.pop(context),
//         ),
//         title: Text(
//           'Reset Password',
//           style: TextStyle(
//             color: themeProvider.isDarkMode ? Colors.white : Colors.black,
//             fontWeight: FontWeight.bold,
//           ),
//         ),
//       ),
//       body: SafeArea(
//         child: SingleChildScrollView(
//           padding: const EdgeInsets.all(24),
//           child: Column(
//             crossAxisAlignment: CrossAxisAlignment.start,
//             children: [
//               // Header
//               Container(
//                 padding: const EdgeInsets.all(24),
//                 decoration: BoxDecoration(
//                   gradient: const LinearGradient(
//                     colors: [Color(0xFF6366F1), Color(0xFF8B5CF6)],
//                     begin: Alignment.topLeft,
//                     end: Alignment.bottomRight,
//                   ),
//                   borderRadius: BorderRadius.circular(20),
//                   boxShadow: [
//                     BoxShadow(
//                       color: const Color(0xFF6366F1).withOpacity(0.3),
//                       blurRadius: 20,
//                       offset: const Offset(0, 10),
//                     ),
//                   ],
//                 ),
//                 child: Column(
//                   children: [
//                     const Icon(
//                       Icons.lock_reset,
//                       color: Colors.white,
//                       size: 48,
//                     ),
//                     const SizedBox(height: 16),
//                     const Text(
//                       'Create New Password',
//                       style: TextStyle(
//                         color: Colors.white,
//                         fontSize: 24,
//                         fontWeight: FontWeight.bold,
//                       ),
//                       textAlign: TextAlign.center,
//                     ),
//                     const SizedBox(height: 8),
//                     Text(
//                       'Enter your new password below. Make sure it\'s secure and easy to remember.',
//                       style: TextStyle(
//                         color: Colors.white.withOpacity(0.8),
//                         fontSize: 14,
//                       ),
//                       textAlign: TextAlign.center,
//                     ),
//                   ],
//                 ),
//               ),

//               const SizedBox(height: 32),

//               // Password Fields
//               Text(
//                 'New Password',
//                 style: TextStyle(
//                   color: themeProvider.isDarkMode ? Colors.white : Colors.black,
//                   fontSize: 16,
//                   fontWeight: FontWeight.w600,
//                 ),
//               ),
//               const SizedBox(height: 8),
//               TextField(
//                 controller: _passwordController,
//                 obscureText: _obscurePassword,
//                 style: TextStyle(
//                   color: themeProvider.isDarkMode ? Colors.white : Colors.black,
//                 ),
//                 decoration: InputDecoration(
//                   hintText: 'Enter new password',
//                   hintStyle: TextStyle(
//                     color: themeProvider.isDarkMode ? Colors.white38 : Colors.grey.shade500,
//                   ),
//                   prefixIcon: Icon(
//                     Icons.lock_outline,
//                     color: themeProvider.isDarkMode ? Colors.white38 : Colors.grey.shade500,
//                   ),
//                   suffixIcon: IconButton(
//                     icon: Icon(
//                       _obscurePassword ? Icons.visibility_off : Icons.visibility,
//                       color: themeProvider.isDarkMode ? Colors.white38 : Colors.grey.shade500,
//                     ),
//                     onPressed: () {
//                       setState(() => _obscurePassword = !_obscurePassword);
//                     },
//                   ),
//                   enabledBorder: OutlineInputBorder(
//                     borderSide: BorderSide(
//                       color: themeProvider.isDarkMode ? Colors.white24 : Colors.grey.shade300,
//                     ),
//                     borderRadius: BorderRadius.circular(12),
//                   ),
//                   focusedBorder: OutlineInputBorder(
//                     borderSide: const BorderSide(
//                       color: Color(0xFF6366F1),
//                     ),
//                     borderRadius: BorderRadius.circular(12),
//                   ),
//                   filled: true,
//                   fillColor: themeProvider.isDarkMode ? Colors.white.withOpacity(0.05) : Colors.grey.shade50,
//                 ),
//               ),

//               const SizedBox(height: 24),

//               Text(
//                 'Confirm Password',
//                 style: TextStyle(
//                   color: themeProvider.isDarkMode ? Colors.white : Colors.black,
//                   fontSize: 16,
//                   fontWeight: FontWeight.w600,
//                 ),
//               ),
//               const SizedBox(height: 8),
//               TextField(
//                 controller: _confirmPasswordController,
//                 obscureText: _obscureConfirmPassword,
//                 style: TextStyle(
//                   color: themeProvider.isDarkMode ? Colors.white : Colors.black,
//                 ),
//                 decoration: InputDecoration(
//                   hintText: 'Confirm new password',
//                   hintStyle: TextStyle(
//                     color: themeProvider.isDarkMode ? Colors.white38 : Colors.grey.shade500,
//                   ),
//                   prefixIcon: Icon(
//                     Icons.lock_outline,
//                     color: themeProvider.isDarkMode ? Colors.white38 : Colors.grey.shade500,
//                   ),
//                   suffixIcon: IconButton(
//                     icon: Icon(
//                       _obscureConfirmPassword ? Icons.visibility_off : Icons.visibility,
//                       color: themeProvider.isDarkMode ? Colors.white38 : Colors.grey.shade500,
//                     ),
//                     onPressed: () {
//                       setState(() => _obscureConfirmPassword = !_obscureConfirmPassword);
//                     },
//                   ),
//                   enabledBorder: OutlineInputBorder(
//                     borderSide: BorderSide(
//                       color: themeProvider.isDarkMode ? Colors.white24 : Colors.grey.shade300,
//                     ),
//                     borderRadius: BorderRadius.circular(12),
//                   ),
//                   focusedBorder: OutlineInputBorder(
//                     borderSide: const BorderSide(
//                       color: Color(0xFF6366F1),
//                     ),
//                     borderRadius: BorderRadius.circular(12),
//                   ),
//                   filled: true,
//                   fillColor: themeProvider.isDarkMode ? Colors.white.withOpacity(0.05) : Colors.grey.shade50,
//                 ),
//                 onSubmitted: (_) => _resetPassword(),
//               ),

//               const SizedBox(height: 32),

//               // Reset Button
//               SizedBox(
//                 width: double.infinity,
//                 height: 56,
//                 child: ElevatedButton(
//                   onPressed: _isLoading ? null : _resetPassword,
//                   style: ElevatedButton.styleFrom(
//                     backgroundColor: const Color(0xFF6366F1),
//                     foregroundColor: Colors.white,
//                     shape: RoundedRectangleBorder(
//                       borderRadius: BorderRadius.circular(16),
//                     ),
//                     elevation: 4,
//                   ),
//                   child: _isLoading
//                       ? const CircularProgressIndicator(color: Colors.white)
//                       : const Text(
//                           'Reset Password',
//                           style: TextStyle(
//                             fontSize: 16,
//                             fontWeight: FontWeight.bold,
//                           ),
//                         ),
//                 ),
//               ),

//               const SizedBox(height: 24),

//               // Password Requirements
//               Container(
//                 padding: const EdgeInsets.all(16),
//                 decoration: BoxDecoration(
//                   color: themeProvider.isDarkMode ? Colors.white.withOpacity(0.05) : Colors.grey.shade50,
//                   borderRadius: BorderRadius.circular(12),
//                   border: Border.all(
//                     color: themeProvider.isDarkMode ? Colors.white.withOpacity(0.1) : Colors.grey.shade200,
//                   ),
//                 ),
//                 child: Column(
//                   crossAxisAlignment: CrossAxisAlignment.start,
//                   children: [
//                     Text(
//                       'Password Requirements:',
//                       style: TextStyle(
//                         color: themeProvider.isDarkMode ? Colors.white : Colors.black,
//                         fontWeight: FontWeight.w600,
//                       ),
//                     ),
//                     const SizedBox(height: 8),
//                     _buildRequirement('At least 6 characters long', true),
//                     _buildRequirement('Contains letters and numbers', false),
//                     _buildRequirement('Easy to remember', false),
//                   ],
//                 ),
//               ),
//             ],
//           ),
//         ),
//       ),
//     );
//   }

//   Widget _buildRequirement(String text, bool isMet) {
//     final themeProvider = Provider.of<ThemeProvider>(context);
//     return Row(
//       children: [
//         Icon(
//           isMet ? Icons.check_circle : Icons.circle,
//           size: 16,
//           color: isMet ? Colors.green : (themeProvider.isDarkMode ? Colors.white38 : Colors.grey.shade400),
//         ),
//         const SizedBox(width: 8),
//         Text(
//           text,
//           style: TextStyle(
//             color: themeProvider.isDarkMode ? Colors.white70 : Colors.grey.shade600,
//             fontSize: 14,
//           ),
//         ),
//       ],
//     );
//   }

//   @override
//   void dispose() {
//     _passwordController.dispose();
//     _confirmPasswordController.dispose();
//     super.dispose();
//   }
// }