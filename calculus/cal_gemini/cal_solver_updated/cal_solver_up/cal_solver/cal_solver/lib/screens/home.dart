import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';
import 'package:cal_solver/providers/theme_provider.dart';
import 'package:cal_solver/screens/profile_screen.dart';
import 'package:cal_solver/screens/history.dart';
import 'package:cal_solver/services/ocr.dart'; // Updated import
import 'package:shared_preferences/shared_preferences.dart';
import 'package:cal_solver/screens/solution.dart';
import 'package:url_launcher/url_launcher.dart';


class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _currentStreak = 0;
  int _longestStreak = 0;
  DateTime? _lastActivityDate;

  @override
  void initState() {
    super.initState();
    _checkAuth();
    _loadStreakData();
  }

  Future<void> _checkAuth() async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString('token');
    if (token == null) {
      Navigator.pushReplacementNamed(context, '/login');
    }
  }

  Future<void> _loadStreakData() async {
    final prefs = await SharedPreferences.getInstance();
    setState(() {
      _currentStreak = prefs.getInt('current_streak') ?? 0;
      _longestStreak = prefs.getInt('longest_streak') ?? 0;
      final lastActivityString = prefs.getString('last_activity_date');
      if (lastActivityString != null) {
        _lastActivityDate = DateTime.parse(lastActivityString);
      }
    });

    // Check if streak should reset (only if gap > 1 day)
    _checkStreakReset();
  }

  Future<void> _checkStreakReset() async {
    if (_lastActivityDate == null) return;

    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);
    final lastActivityDay = DateTime(
      _lastActivityDate!.year,
      _lastActivityDate!.month,
      _lastActivityDate!.day,
    );

    final difference = today.difference(lastActivityDay).inDays;

    // Only reset if gap is MORE than 1 day (not same day or consecutive day)
    if (difference > 1) {
      setState(() {
        _currentStreak = 0;
      });
      final prefs = await SharedPreferences.getInstance();
      await prefs.setInt('current_streak', 0);
    }
  }

  Future<void> _updateStreak() async {
    final prefs = await SharedPreferences.getInstance();
    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);

    if (_lastActivityDate == null) {
      // First activity ever - start streak at 1
      setState(() {
        _currentStreak = 1;
        _longestStreak = 1;
        _lastActivityDate = now;
      });
      await prefs.setInt('current_streak', 1);
      await prefs.setInt('longest_streak', 1);
      await prefs.setString('last_activity_date', now.toIso8601String());
      return;
    }

    final lastActivityDay = DateTime(
      _lastActivityDate!.year,
      _lastActivityDate!.month,
      _lastActivityDate!.day,
    );
    final difference = today.difference(lastActivityDay).inDays;

    if (difference == 0) {
      // Same day - don't increment streak, just update timestamp
      setState(() {
        _lastActivityDate = now;
      });
      await prefs.setString('last_activity_date', now.toIso8601String());
    } else if (difference == 1) {
      // Consecutive day - increment streak
      setState(() {
        _currentStreak++;
        if (_currentStreak > _longestStreak) {
          _longestStreak = _currentStreak;
        }
        _lastActivityDate = now;
      });
      await prefs.setInt('current_streak', _currentStreak);
      await prefs.setInt('longest_streak', _longestStreak);
      await prefs.setString('last_activity_date', now.toIso8601String());
    } else {
      // Gap > 1 day - reset streak to 1
      setState(() {
        _currentStreak = 1;
        if (_currentStreak > _longestStreak) {
          _longestStreak = 1;
        }
        _lastActivityDate = now;
      });
      await prefs.setInt('current_streak', 1);
      await prefs.setInt('longest_streak', _longestStreak);
      await prefs.setString('last_activity_date', now.toIso8601String());
    }
  }

  // IMAGE PICKER INSTANCE
  final ImagePicker _picker = ImagePicker();

  // 🔹 IMAGE PICK FUNCTION (LOGIC ONLY)
  Future<void> _pickImage(BuildContext context, ImageSource source) async {
    try {
      final XFile? image = await _picker.pickImage(
        source: source,
        imageQuality: 85,
      );

      if (image == null) return;

      // 🔄 SHOW LOADING DIALOG
      showDialog(
        context: context,
        barrierDismissible: false,
        builder: (_) => const Center(
          child: CircularProgressIndicator(),
        ),
      );

      // 🔥 GET TOKEN
      final prefs = await SharedPreferences.getInstance();
      final token = prefs.getString('token');

      final result = await CalculusOcrService.solveFromImage(image, token);

      Navigator.of(context).pop(); // REMOVE LOADING

      if (result['solution'] != null) {
        await _updateStreak(); // ✅ update streak after success

        // Navigate to solution screen
        Navigator.push(
          context,
          MaterialPageRoute(
            builder: (_) => SolutionScreen(result: result),
          ),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(result?['error'] ?? "Failed to solve problem"),
            backgroundColor: Colors.red,
          ),
        );
      }
    } catch (e) {
      Navigator.of(context).pop(); // REMOVE LOADING IF ERROR
      print("Error in _pickImage: $e");
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text("Error processing image. Make sure it is a calculus question."),
          backgroundColor: Colors.redAccent,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final themeProvider = Provider.of<ThemeProvider>(context);

    return Scaffold(
      backgroundColor: themeProvider.isDarkMode
          ? const Color(0xff0f0f18)
          : Colors.white,

      // ----------------- BOTTOM NAVIGATION -----------------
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
            _buildNavItem(Icons.person, "Profile", false, () {
              Navigator.pushReplacement(
                context,
                MaterialPageRoute(builder: (_) => const ProfileScreen()),
              );
            }),
            _buildNavItem(Icons.home_outlined, "Home", true, () {}),
            _buildNavItem(Icons.history_outlined, "History", false, () {
              Navigator.pushReplacement(
                context,
                MaterialPageRoute(builder: (_) => const HistoryScreen()),
              );
            }),
          ],
        ),
      ),

      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // STREAK CARD
              Container(
                margin: const EdgeInsets.only(bottom: 16),
                padding: const EdgeInsets.all(20),
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [Color(0xFFFF6B35), Color(0xFFF7931E)],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  borderRadius: BorderRadius.circular(20),
                  boxShadow: [
                    BoxShadow(
                      color: const Color(0xFFFF6B35).withOpacity(0.3),
                      blurRadius: 15,
                      offset: const Offset(0, 8),
                    ),
                  ],
                ),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: Colors.white.withOpacity(0.2),
                        borderRadius: BorderRadius.circular(16),
                      ),
                      child: const Icon(
                        Icons.local_fire_department,
                        color: Colors.white,
                        size: 32,
                      ),
                    ),
                    const SizedBox(width: 16),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            "Current Streak",
                            style: TextStyle(
                              color: Colors.white,
                              fontSize: 14,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                          Text(
                            "$_currentStreak ${_currentStreak == 1 ? 'day' : 'days'}",
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 24,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                          if (_longestStreak > 0)
                            Text(
                              "Best: $_longestStreak ${_longestStreak == 1 ? 'day' : 'days'}",
                              style: TextStyle(
                                color: Colors.white.withOpacity(0.8),
                                fontSize: 12,
                              ),
                            ),
                        ],
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                      decoration: BoxDecoration(
                        color: Colors.white.withOpacity(0.2),
                        borderRadius: BorderRadius.circular(20),
                      ),
                      child: Row(
                        children: [
                          const Icon(
                            Icons.calendar_today,
                            color: Colors.white,
                            size: 16,
                          ),
                          const SizedBox(width: 4),
                          Text(
                            _currentStreak > 0 ? "Keep it up!" : "Start today!",
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 12,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),

              Container(
                padding: const EdgeInsets.all(18),
                decoration: BoxDecoration(
                  color: const Color(0xff7b5cff),
                  borderRadius: BorderRadius.circular(22),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      "✨ AI-driven calculus lab",
                      style: TextStyle(
                        color: Colors.white,
                        fontSize: 20,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    const SizedBox(height: 8),
                    const Text(
                      "Scan, visualize, and listen to detailed explanations with contextual tips tailored to your current goal.",
                      style: TextStyle(
                        color: Colors.white70,
                        height: 1.4,
                      ),
                    ),
                    const SizedBox(height: 18),
                    Row(
                      children: [
                        ElevatedButton.icon(
                          style: ElevatedButton.styleFrom(
                            backgroundColor: Colors.white,
                            foregroundColor: Colors.black,
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(30),
                            ),
                          ),
                          icon: const Icon(Icons.qr_code_scanner),
                          onPressed: () {
                            _pickImage(context, ImageSource.camera);
                          },
                          label: const Text("Take photo"),
                        ),
                        const SizedBox(width: 10),
                        OutlinedButton.icon(
                          style: OutlinedButton.styleFrom(
                            foregroundColor: Colors.white,
                            side: const BorderSide(color: Colors.white),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(30),
                            ),
                          ),
                          icon: const Icon(Icons.upload),
                          onPressed: () {
                            _pickImage(context, ImageSource.gallery);
                          },
                          label: const Text("Upload photo"),
                        ),
                      ],
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 20),

              // PLAYLIST CARDS
              _buildPlaylistCard(
                title: "Integration Playlist",
                subtitle: "Learn integration techniques step by step",
                icon: Icons.integration_instructions,
                gradientColors: [const Color(0xFF6366F1), const Color(0xFF8B5CF6)],
                playlistUrl: "https://www.youtube.com/playlist?list=PLZHQObOWTQDM3V2mWY4PBv2s0SW0__6m",
              ),

              const SizedBox(height: 16),

              _buildPlaylistCard(
                title: "Derivative Playlist",
                subtitle: "Master derivative concepts and applications",
                icon: Icons.calculate,
                gradientColors: [const Color(0xFF10B981), const Color(0xFF059669)],
                playlistUrl: "https://www.youtube.com/playlist?list=PLZHQObOWTQDM3V2mWY4PBv2s0SW0__6m",
              ),

              const SizedBox(height: 16),

              _buildPlaylistCard(
                title: "Limit Playlist",
                subtitle: "Understand limits and continuity",
                icon: Icons.trending_up,
                gradientColors: [const Color(0xFFF59E0B), const Color(0xFFD97706)],
                playlistUrl: "https://www.youtube.com/playlist?list=PLZHQObOWTQDM3V2mWY4PBv2s0SW0__6m",
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildNavItem(
      IconData icon, String label, bool isActive, VoidCallback onTap) {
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

  Widget _buildPlaylistCard({
    required String title,
    required String subtitle,
    required IconData icon,
    required List<Color> gradientColors,
    required String playlistUrl,
  }) {
    Provider.of<ThemeProvider>(context);

    return GestureDetector(
      onTap: () async {
        // Open YouTube playlist in browser/webview
        try {
          if (await canLaunchUrl(Uri.parse(playlistUrl))) {
            await launchUrl(Uri.parse(playlistUrl), mode: LaunchMode.externalApplication);
          } else {
            ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(content: Text('Could not open playlist')),
            );
          }
        } catch (e) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Could not open playlist')),
          );
        }
      },
      child: Container(
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(
          gradient: LinearGradient(
            colors: gradientColors,
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
          ),
          borderRadius: BorderRadius.circular(20),
          boxShadow: [
            BoxShadow(
              color: gradientColors[0].withOpacity(0.3),
              blurRadius: 15,
              offset: const Offset(0, 8),
            ),
          ],
        ),
        child: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.white.withOpacity(0.2),
                borderRadius: BorderRadius.circular(16),
              ),
              child: Icon(
                icon,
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
                    title,
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    subtitle,
                    style: TextStyle(
                      color: Colors.white.withOpacity(0.8),
                      fontSize: 14,
                      height: 1.3,
                    ),
                  ),
                ],
              ),
            ),
            const Icon(
              Icons.play_arrow,
              color: Colors.white,
              size: 24,
            ),
          ],
        ),
      ),
    );
  }
}