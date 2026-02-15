import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:provider/provider.dart';
import 'package:cal_solver/providers/theme_provider.dart';
import 'package:cal_solver/screens/home.dart';
import 'package:cal_solver/screens/history.dart';
import 'package:cal_solver/screens/settings_screen.dart';
import 'package:cal_solver/services/auth_services.dart';
import 'package:image_picker/image_picker.dart';
import 'package:flutter/foundation.dart'; // kIsWeb
import 'dart:convert';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  String fullName = '';
Uint8List? _profileImageBytes;
  String? _profilePictureBase64; // Base64 from backend
  bool _isLoading = true;
  bool _isUploading = false;
  final AuthService _authService = AuthService();

  @override
  void initState() {
    super.initState();
    _loadUser();
  } 
  //logout 
  Future<void> _logout() async {
  final confirm = await showDialog<bool>(
    context: context,
    builder: (context) => AlertDialog(
      backgroundColor: const Color(0xFF1E293B),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      title: const Text(
        'Logout',
        style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
      ),
      content: const Text(
        'Are you sure you want to logout?',
        style: TextStyle(color: Colors.white70),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context, false),
          child: const Text('Cancel', style: TextStyle(color: Colors.white70)),
        ),
        ElevatedButton(
          style: ElevatedButton.styleFrom(
            backgroundColor: Colors.redAccent,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(10),
            ),
          ),
          onPressed: () => Navigator.pop(context, true),
          child: const Text('Logout'),
        ),
      ],
    ),
  );

  if (confirm != true) return;

  final prefs = await SharedPreferences.getInstance();
  await prefs.clear(); // clears token, name, image, etc.

  if (!mounted) return;

  Navigator.pushNamedAndRemoveUntil(
    context,
    '/login',
    (route) => false,
  );
}


  Future<void> _loadUser() async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString('token');
    
    if (token == null) {
      Navigator.pushReplacementNamed(context, '/login');
      return;
    }

    setState(() {
      fullName = prefs.getString('full_name') ?? 'User';
      _isLoading = true;
    });

    // Load profile from backend
    try {
      final response = await _authService.getProfile();
      
      if (response['status'] == 200 && response['body'] != null) {
        final profile = response['body'];
        setState(() {
          fullName = profile['full_name'] ?? prefs.getString('full_name') ?? 'User';
          _profilePictureBase64 = profile['profile_picture'];
          _isLoading = false;
        });
        
        // Update SharedPreferences
        await prefs.setString('full_name', fullName);
        if (_profilePictureBase64 != null) {
          await prefs.setString('profile_picture', _profilePictureBase64!);
        }
      } else {
        setState(() {
          _isLoading = false;
        });
      }
    } catch (e) {
      print('Error loading profile: $e');
      setState(() {
        _isLoading = false;
      });
    }
  }


  Future<void> _pickImage(ImageSource source) async {
  final picker = ImagePicker();
  final XFile? pickedFile = await picker.pickImage(
    source: source,
    imageQuality: 85,
    maxWidth: 512,
    maxHeight: 512,
  );

  if (pickedFile == null) return;

  final bytes = await pickedFile.readAsBytes();

  setState(() {
    _profileImageBytes = bytes;
  });

  await _uploadProfilePicture(bytes);
}


 Future<void> _uploadProfilePicture(Uint8List bytes) async {
  setState(() => _isUploading = true);

  try {
    final base64Image = base64Encode(bytes);
    final base64String = 'data:image/png;base64,$base64Image';

    final response =
        await _authService.uploadProfilePicture(base64String);

    if (response['status'] == 200) {
      setState(() {
        _profilePictureBase64 = base64String;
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
  } finally {
    setState(() => _isUploading = false);
  }
}


 ImageProvider? _getProfileImageProvider() {
  if (_profileImageBytes != null) {
    return MemoryImage(_profileImageBytes!);
  }

  if (_profilePictureBase64 != null &&
      _profilePictureBase64!.isNotEmpty) {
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
      backgroundColor: const Color(0xFF1E293B),
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (context) => Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              'Choose Image Source',
              style: TextStyle(
                color: Colors.white,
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
                    _pickImage(ImageSource.camera);
                  },
                ),
                _buildImageOption(
                  Icons.photo_library,
                  'Gallery',
                  () {
                    Navigator.pop(context);
                    _pickImage(ImageSource.gallery);
                  },
                ),
              ],
            ),
            const SizedBox(height: 10),
            if (_profilePictureBase64 != null)
              TextButton(
                onPressed: () async {
                  Navigator.pop(context);
                  await _deleteProfilePicture();
                },
                child: const Text(
                  'Remove Picture',
                  style: TextStyle(color: Colors.redAccent),
                ),
              ),
          ],
        ),
      ),
    );
  }

  Future<void> _deleteProfilePicture() async {
    try {
      final response = await _authService.deleteProfilePicture();
      
      if (response['status'] == 200) {
        setState(() {
          _profilePictureBase64 = null;
        });
        
        final prefs = await SharedPreferences.getInstance();
        await prefs.remove('profile_picture');
        
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Profile picture removed'),
              backgroundColor: Colors.green,
              duration: Duration(seconds: 2),
            ),
          );
        }
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Error removing picture: $e'),
            backgroundColor: Colors.red,
          ),
        );
      }
    }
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

  @override
  Widget build(BuildContext context) {
    final themeProvider = Provider.of<ThemeProvider>(context);

    return Scaffold(
      backgroundColor: themeProvider.isDarkMode
          ? const Color(0xFF0F172A)
          : Colors.white,

      // Bottom Navigation Bar
      bottomNavigationBar: Container(
        height: 80,
        margin: const EdgeInsets.all(20),
        decoration: BoxDecoration(
          color: themeProvider.isDarkMode
              ? const Color(0xFF1E293B).withOpacity(0.9)
              : Colors.grey.shade100,
          borderRadius: BorderRadius.circular(30),
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          children: [
            _buildNavItem(Icons.person, "Profile", true, () {}),
            _buildNavItem(Icons.home_outlined, "Home", false, () {
              Navigator.pushReplacement(
                context,
                MaterialPageRoute(builder: (_) => const HomeScreen()),
              );
            }),
            _buildNavItem(Icons.history_outlined, "History", false, () {
              Navigator.pushReplacement(
                context,
                MaterialPageRoute(builder: (_) => const HistoryScreen()),
              );
            }),
          ],
        ),
      ),

      body: _isLoading
          ? const Center(child: CircularProgressIndicator(color: Color(0xFF6366F1)))
          : SingleChildScrollView(
              child: Column(
                children: [
                  // HEADER CARD
                        const SizedBox(height: 20), // 👈 pushes purple card down

                  Container(
                    margin: const EdgeInsets.all(20),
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
                    child: Padding(
                      padding: const EdgeInsets.all(24),
                      child: Column(
                        children: [
                          // Profile Picture Section
                          Stack(
                            alignment: Alignment.center,
                            children: [
                              Container(
                                width: 100,
                                height: 100,
                                decoration: BoxDecoration(
                                  shape: BoxShape.circle,
                                  border: Border.all(color: Colors.white, width: 3),
                                  boxShadow: [
                                    BoxShadow(
                                      color: Colors.black.withOpacity(0.2),
                                      blurRadius: 10,
                                      offset: const Offset(0, 5),
                                    ),
                                  ],
                                ),
                                child: CircleAvatar(
                                  radius: 46,
                                  backgroundImage: _getProfileImageProvider(),
                                  backgroundColor: Colors.white24,
                                  child: _getProfileImageProvider() == null
                                      ? const Icon(
                                          Icons.person,
                                          size: 46,
                                          color: Colors.white70,
                                        )
                                      : null,
                                ),
                              ),
                              if (_isUploading)
                                Container(
                                  width: 100,
                                  height: 100,
                                  decoration: BoxDecoration(
                                    shape: BoxShape.circle,
                                    color: Colors.black.withOpacity(0.5),
                                  ),
                                  child: const CircularProgressIndicator(
                                    color: Colors.white,
                                    strokeWidth: 3,
                                  ),
                                ),
                              Positioned(
                                bottom: 0,
                                right: 0,
                                child: GestureDetector(
                                  onTap: _isUploading ? null : _showImagePickerOptions,
                                  child: Container(
                                    padding: const EdgeInsets.all(8),
                                    decoration: BoxDecoration(
                                      color: _isUploading
                                          ? Colors.grey
                                          : const Color(0xFF6366F1),
                                      shape: BoxShape.circle,
                                      border: Border.all(color: Colors.white, width: 2),
                                      boxShadow: [
                                        BoxShadow(
                                          color: Colors.black.withOpacity(0.2),
                                          blurRadius: 8,
                                          offset: const Offset(0, 4),
                                        ),
                                      ],
                                    ),
                                    child: _isUploading
                                        ? const SizedBox(
                                            width: 16,
                                            height: 16,
                                            child: CircularProgressIndicator(
                                              strokeWidth: 2,
                                              valueColor: AlwaysStoppedAnimation<Color>(
                                                Colors.white,
                                              ),
                                            ),
                                          )
                                        : const Icon(Icons.edit, size: 16, color: Colors.white),
                                  ),
                                ),
                              ),
                            ],
                          ),

                          const SizedBox(height: 20),

                          // User Info
                          Text(
                            fullName,
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 24,
                              fontWeight: FontWeight.bold,
                            ),
                            textAlign: TextAlign.center,
                          ),

                          const SizedBox(height: 8),

                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                            decoration: BoxDecoration(
                              color: Colors.white.withOpacity(0.2),
                              borderRadius: BorderRadius.circular(20),
                            ),
                            child: const Text(
                              "AI Calculus Solver User",
                              style: TextStyle(
                                color: Colors.white,
                                fontSize: 14,
                                fontWeight: FontWeight.w500,
                              ),
                            ),
                          ),

                          const SizedBox(height: 16),

                          const Text(
                            "Welcome to your profile! Manage your account and view your progress.",
                            style: TextStyle(
                              color: Colors.white70,
                              fontSize: 14,
                            ),
                            textAlign: TextAlign.center,
                          ),
                        ],
                      ),
                    ),
                  ),

                  // ACCOUNT MANAGEMENT SECTION
                  _buildSectionCard(
                    "Account Management",
                    [
                      _buildMenuItem(
                        Icons.settings,
                        "Settings",
                        "App preferences & account settings",
                        const Color(0xFF8B5CF6),
                        () => Navigator.push(
                          context,
                          MaterialPageRoute(builder: (_) => const SettingsScreen()),
                        ),
                      ),
                    ],
                  ),

                 
                  // SUPPORT SECTION
                  

                  const SizedBox(height: 20),
                  // LOGOUT SECTION
Container(
  margin: const EdgeInsets.symmetric(horizontal: 20, vertical: 10),
  decoration: BoxDecoration(
    color: themeProvider.isDarkMode
        ? const Color(0xFF1E293B)
        : Colors.white,
    borderRadius: BorderRadius.circular(16),
    boxShadow: [
      BoxShadow(
        color: Colors.redAccent.withOpacity(0.15),
        blurRadius: 10,
        offset: const Offset(0, 4),
      ),
    ],
    border: Border.all(
      color: Colors.redAccent.withOpacity(0.3),
    ),
  ),
  child: ListTile(
    onTap: _logout,
    leading: Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: Colors.redAccent.withOpacity(0.1),
        borderRadius: BorderRadius.circular(12),
      ),
      child: const Icon(Icons.logout, color: Color.fromARGB(255, 162, 255, 2)),
    ),
    title: const Text(
      "Logout",
      style: TextStyle(
        color: Color.fromARGB(255, 255, 255, 255),
        fontSize: 16,
        fontWeight: FontWeight.w600,
      ),
    ),
    subtitle: const Text(
      "Sign out from your account",
      style: TextStyle(color: Color.fromARGB(255, 255, 255, 255)),
    ),
    trailing: const Icon(
      Icons.arrow_forward_ios,
      color: Color.fromARGB(255, 255, 255, 255),
      size: 16,
    ),
  ),
),

                ],
              ),
            ),
    );
  }

  Widget _buildNavItem(IconData icon, String label, bool isActive, VoidCallback onTap) {
    final themeProvider = Provider.of<ThemeProvider>(context);
    return GestureDetector(
      onTap: onTap,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon,
              color: isActive
                  ? Colors.indigoAccent
                  : (themeProvider.isDarkMode ? Colors.white54 : Colors.grey)),
          Text(
            label,
            style: TextStyle(
              color: isActive
                  ? Colors.indigoAccent
                  : (themeProvider.isDarkMode ? Colors.white54 : Colors.grey),
              fontSize: 10,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSectionCard(String title, List<Widget> items) {
    final themeProvider = Provider.of<ThemeProvider>(context);
    return Container(
      margin: const EdgeInsets.symmetric(horizontal: 20, vertical: 10),
      decoration: BoxDecoration(
        color: themeProvider.isDarkMode ? const Color(0xFF1E293B) : Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.1),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
        border: Border.all(
          color: themeProvider.isDarkMode ? Colors.white10 : Colors.grey.shade200,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.all(20),
            child: Text(
              title,
              style: TextStyle(
                color: themeProvider.isDarkMode ? Colors.white : Colors.black87,
                fontSize: 18,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
          ...items,
        ],
      ),
    );
  }

  Widget _buildMenuItem(IconData icon, String title, String subtitle, Color iconColor, VoidCallback onTap) {
    final themeProvider = Provider.of<ThemeProvider>(context);
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
        decoration: BoxDecoration(
          border: Border(
            bottom: BorderSide(
              color: themeProvider.isDarkMode ? Colors.white10 : Colors.grey.shade200,
              width: 1,
            ),
          ),
        ),
        child: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: iconColor.withOpacity(0.1),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(icon, color: iconColor, size: 24),
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: TextStyle(
                      color: themeProvider.isDarkMode ? Colors.white : Colors.black87,
                      fontSize: 16,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    subtitle,
                    style: TextStyle(
                      color: themeProvider.isDarkMode ? Colors.white60 : Colors.grey.shade600,
                      fontSize: 14,
                    ),
                  ),
                ],
              ),
            ),
            Icon(
              Icons.arrow_forward_ios,
              color: themeProvider.isDarkMode ? Colors.white24 : Colors.grey.shade400,
              size: 16,
            ),
          ],
        ),
      ),
    );
  }
}

