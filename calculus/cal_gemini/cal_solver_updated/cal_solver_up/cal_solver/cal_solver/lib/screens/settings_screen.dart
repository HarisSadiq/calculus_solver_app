import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:cal_solver/providers/theme_provider.dart';
import 'package:cal_solver/services/notification_service.dart';

import 'package:image_picker/image_picker.dart';
import 'dart:convert';
import 'dart:typed_data';
import 'package:cal_solver/services/auth_services.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  String fullName = '';
  String username = '';
  String? _profilePictureBase64;
  Uint8List? _profileImageBytes;
  bool _isUploading = false;
  final AuthService _authService = AuthService();


  @override
  void initState() {
    super.initState();
    _loadUser();
  }

  Future<void> _logout() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.clear();
    Navigator.pushReplacementNamed(context, '/login');
  }

  Future<void> _loadUser() async {
    final prefs = await SharedPreferences.getInstance();

    final token = prefs.getString('token');
    if (token == null) {
      Navigator.pushReplacementNamed(context, '/login');
      return;
    }

    // Load basic user info from SharedPreferences
    setState(() {
      fullName = prefs.getString('full_name') ?? 'User';
      username = prefs.getString('username') ?? '';
      _profilePictureBase64 = prefs.getString('profile_picture');
    });

    // Try to load fresh profile data from backend
    try {
      final response = await _authService.getProfile();

      if (response['status'] == 200 && response['body'] != null) {
        final profile = response['body'];
        setState(() {
          fullName = profile['full_name'] ?? prefs.getString('full_name') ?? 'User';
          _profilePictureBase64 = profile['profile_picture'];
        });

        // Update SharedPreferences
        await prefs.setString('full_name', fullName);
        if (_profilePictureBase64 != null) {
          await prefs.setString('profile_picture', _profilePictureBase64!);
        }
      }
    } catch (e) {
      print('Error loading profile in settings: $e');
      // Continue with cached data if backend fails
    }
  }

  Future<void> _pickProfileImage(ImageSource source) async {
    final picker = ImagePicker();
    final pickedFile = await picker.pickImage(
      source: source,
      imageQuality: 85,
      maxWidth: 512,
      maxHeight: 512,
    );

    if (pickedFile != null) {
      final bytes = await pickedFile.readAsBytes();
      await _uploadProfilePicture(bytes);
    }
  }

  Future<void> _uploadProfilePicture(Uint8List bytes) async {
    setState(() => _isUploading = true);

    try {
      final base64Image = base64Encode(bytes);
      final base64String = 'data:image/png;base64,$base64Image';

      final response = await _authService.uploadProfilePicture(base64String);

      if (response['status'] == 200) {
        setState(() {
          _profilePictureBase64 = base64String;
          _profileImageBytes = bytes;
        });

        final prefs = await SharedPreferences.getInstance();
        await prefs.setString('profile_picture', base64String);

        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Profile picture updated successfully!'),
              backgroundColor: Colors.green,
            ),
          );
        }
      }
    } catch (e) {
      debugPrint('Upload error: $e');
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Failed to update profile picture'),
            backgroundColor: Colors.red,
          ),
        );
      }
    } finally {
      setState(() => _isUploading = false);
    }
  }

  ImageProvider? _getProfileImageProvider() {
    if (_profileImageBytes != null) {
      return MemoryImage(_profileImageBytes!);
    }

    if (_profilePictureBase64 != null && _profilePictureBase64!.isNotEmpty) {
      try {
        final base64Data = _profilePictureBase64!.split(',').last;
        return MemoryImage(base64Decode(base64Data));
      } catch (e) {
        debugPrint('Base64 decode error: $e');
      }
    }

    return null;
  }

  void _showImagePickerOptions() {
    showModalBottomSheet(
      context: context,
      backgroundColor: Provider.of<ThemeProvider>(context, listen: false).isDarkMode
          ? const Color(0xFF1E293B)
          : Colors.white,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (context) => Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              'Choose Profile Picture',
              style: TextStyle(
                color: Provider.of<ThemeProvider>(context, listen: false).isDarkMode
                    ? Colors.white
                    : Colors.black,
                fontSize: 18,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 20),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceEvenly,
              children: [
                _buildImageOption(
                  Icons.camera_alt,
                  'Camera',
                  () {
                    Navigator.pop(context);
                    _pickProfileImage(ImageSource.camera);
                  },
                ),
                _buildImageOption(
                  Icons.photo_library,
                  'Gallery',
                  () {
                    Navigator.pop(context);
                    _pickProfileImage(ImageSource.gallery);
                  },
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildImageOption(IconData icon, String label, VoidCallback onTap) {
    return GestureDetector(
      onTap: onTap,
      child: Column(
        children: [
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: const Color(0xFF6366F1),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(icon, color: Colors.white, size: 24),
          ),
          const SizedBox(height: 8),
          Text(
            label,
            style: const TextStyle(color: Colors.white, fontSize: 14),
          ),
        ],
      ),
    );
  }

 

  Future<void> _changePassword() async {
    Navigator.pushNamed(context, '/change_password');
  }

  @override
  Widget build(BuildContext context) {
    final themeProvider = Provider.of<ThemeProvider>(context);

    return Scaffold(
      backgroundColor: themeProvider.isDarkMode
          ? const Color(0xFF0F172A)
          : Colors.white,

      body: SingleChildScrollView(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // BACK BUTTON
              Row(
                children: [
                  IconButton(
                    onPressed: () => Navigator.pop(context),
                    icon: const Icon(
                      Icons.arrow_back,
                      color: Color(0xFF6366F1),
                      size: 28,
                    ),
                  ),
                  const SizedBox(width: 8),
                  Text(
                    "Back to Profile",
                    style: TextStyle(
                      color: themeProvider.isDarkMode ? Colors.white : Colors.black87,
                      fontSize: 16,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ],
              ),

              const SizedBox(height: 20),
              // HEADER CARD
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(24),
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [Color(0xFF6366F1), Color(0xFF8B5CF6)],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  borderRadius: BorderRadius.circular(24),
                  boxShadow: [
                    BoxShadow(
                      color: const Color(0xFF6366F1).withOpacity(0.3),
                      blurRadius: 20,
                      offset: const Offset(0, 10),
                    ),
                  ],
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Container(
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: Colors.white.withOpacity(0.2),
                            borderRadius: BorderRadius.circular(16),
                          ),
                          child: const Icon(
                            Icons.settings,
                            color: Colors.white,
                            size: 28,
                          ),
                        ),
                        const SizedBox(width: 16),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                "Settings",
                                style: const TextStyle(
                                  color: Colors.white,
                                  fontSize: 24,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                              Text(
                                "Manage your account & preferences",
                                style: TextStyle(
                                  color: Colors.white.withOpacity(0.8),
                                  fontSize: 14,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 20),
                    Row(
                      children: [
                        Stack(
                          children: [
                            CircleAvatar(
                              radius: 35,
                              backgroundColor: Colors.white.withOpacity(0.2),
                              child: CircleAvatar(
                                radius: 32,
                                backgroundImage: _getProfileImageProvider(),
                                backgroundColor: Colors.white24,
                                child: _getProfileImageProvider() == null
                                    ? const Icon(
                                        Icons.person,
                                        size: 32,
                                        color: Colors.white70,
                                      )
                                    : null,
                              ),
                            ),
                            if (_isUploading)
                              Container(
                                width: 70,
                                height: 70,
                                decoration: BoxDecoration(
                                  shape: BoxShape.circle,
                                  color: Colors.black.withOpacity(0.5),
                                ),
                                child: const CircularProgressIndicator(
                                  color: Colors.white,
                                  strokeWidth: 2,
                                ),
                              ),
                          ],
                        ),
                        const SizedBox(width: 16),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                fullName,
                                style: const TextStyle(
                                  color: Colors.white,
                                  fontSize: 20,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                              if (username.isNotEmpty)
                                Text(
                                  "@$username",
                                  style: TextStyle(
                                    color: Colors.white.withOpacity(0.8),
                                    fontSize: 14,
                                  ),
                                ),
                              Text(
                                "AI Calculus Solver User",
                                style: TextStyle(
                                  color: Colors.white.withOpacity(0.6),
                                  fontSize: 12,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 30),

              // ACCOUNT SETTINGS SECTION
              _buildSectionHeader("Account Settings", Icons.account_circle),
              const SizedBox(height: 16),

              _buildSettingsCard([
                _buildSettingsItem(
                  icon: Icons.photo_camera,
                  title: "Change Profile Picture",
                  subtitle: "Update your profile image",
                  onTap: _showImagePickerOptions,
                  color: const Color(0xFF10B981),
                ),
                _buildDivider(),
                _buildSettingsItem(
                  icon: Icons.lock,
                  title: "Change Password",
                  subtitle: "Update your account password",
                  onTap:_changePassword,
                  color: const Color(0xFFF59E0B),
                ),
              ]),

              const SizedBox(height: 30),

              // APP SETTINGS SECTION
              _buildSectionHeader("App Preferences", Icons.app_settings_alt),
              const SizedBox(height: 16),

              _buildSettingsCard([
                _buildSwitchItem(
                  icon: Icons.notifications,
                  title: "Notifications",
                  subtitle: "Receive app notifications",
                  value: themeProvider.notificationsEnabled,
                  onChanged: (value) async {
                    await themeProvider.toggleNotifications();
                    if (value) {
                      await NotificationService.showTestNotification();
                    }
                  },
                  color: const Color(0xFF6366F1),
                ),
                _buildDivider(),
                _buildSwitchItem(
                  icon: Icons.dark_mode,
                  title: "Dark Mode",
                  subtitle: "Toggle dark/light theme",
                  value: themeProvider.isDarkMode,
                  onChanged: (value) async {
                    await themeProvider.toggleDarkMode();
                  },
                  color: const Color(0xFF8B5CF6),
                ),
              ]),

              const SizedBox(height: 30),

              // LOGOUT SECTION
              _buildSettingsCard([
                _buildSettingsItem(
                  icon: Icons.logout,
                  title: "Logout",
                  subtitle: "Sign out of your account",
                  onTap: _logout,
                  color: const Color(0xFFEF4444),
                  showArrow: false,
                ),
              ]),

              const SizedBox(height: 40),
            ],
          ),
        ),
      ),
    );
  }


  Widget _buildSectionHeader(String title, IconData icon) {
    final themeProvider = Provider.of<ThemeProvider>(context);
    return Row(
      children: [
        Container(
          padding: const EdgeInsets.all(8),
          decoration: BoxDecoration(
            color: const Color(0xFF6366F1).withOpacity(0.1),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Icon(
            icon,
            color: const Color(0xFF6366F1),
            size: 20,
          ),
        ),
        const SizedBox(width: 12),
        Text(
          title,
          style: TextStyle(
            color: themeProvider.isDarkMode ? Colors.white : Colors.black,
            fontSize: 18,
            fontWeight: FontWeight.bold,
          ),
        ),
      ],
    );
  }

  Widget _buildSettingsCard(List<Widget> children) {
    final themeProvider = Provider.of<ThemeProvider>(context);
    return Container(
      decoration: BoxDecoration(
        color: themeProvider.isDarkMode
            ? const Color(0xFF1E293B)
            : Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: themeProvider.isDarkMode
              ? Colors.white.withOpacity(0.1)
              : Colors.grey.withOpacity(0.2),
        ),
        boxShadow: [
          BoxShadow(
            color: themeProvider.isDarkMode
                ? Colors.black.withOpacity(0.2)
                : Colors.grey.withOpacity(0.1),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        children: children,
      ),
    );
  }

  Widget _buildSettingsItem({
    required IconData icon,
    required String title,
    required String subtitle,
    required VoidCallback onTap,
    required Color color,
    bool showArrow = true,
  }) {
    final themeProvider = Provider.of<ThemeProvider>(context);
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(16),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: color.withOpacity(0.1),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(
                icon,
                color: color,
                size: 24,
              ),
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: TextStyle(
                      color: themeProvider.isDarkMode ? Colors.white : Colors.black,
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    subtitle,
                    style: TextStyle(
                      color: themeProvider.isDarkMode ? Colors.white70 : Colors.black54,
                      fontSize: 14,
                    ),
                  ),
                ],
              ),
            ),
            if (showArrow)
              Icon(
                Icons.arrow_forward_ios,
                color: themeProvider.isDarkMode ? Colors.white30 : Colors.grey,
                size: 16,
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildSwitchItem({
    required IconData icon,
    required String title,
    required String subtitle,
    required bool value,
    required ValueChanged<bool> onChanged,
    required Color color,
  }) {
    final themeProvider = Provider.of<ThemeProvider>(context);
    return Padding(
      padding: const EdgeInsets.all(20),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: color.withOpacity(0.1),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(
              icon,
              color: color,
              size: 24,
            ),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: TextStyle(
                    color: themeProvider.isDarkMode ? Colors.white : Colors.black,
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  subtitle,
                  style: TextStyle(
                    color: themeProvider.isDarkMode ? Colors.white70 : Colors.black54,
                    fontSize: 14,
                  ),
                ),
              ],
            ),
          ),
          Switch(
            value: value,
            onChanged: onChanged,
            activeThumbColor: color,
          ),
        ],
      ),
    );
  }

  Widget _buildDivider() {
    final themeProvider = Provider.of<ThemeProvider>(context);
    return Divider(
      color: themeProvider.isDarkMode ? Colors.white10 : Colors.grey.withOpacity(0.2),
      height: 1,
      indent: 20,
      endIndent: 20,
    );
  }
}