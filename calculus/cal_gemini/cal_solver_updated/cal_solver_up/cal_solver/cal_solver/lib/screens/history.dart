import 'package:flutter/material.dart';
import 'package:cal_solver/screens/home.dart';
import 'package:cal_solver/screens/profile_screen.dart';
import 'package:provider/provider.dart';
import 'package:cal_solver/providers/theme_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  late Future<List<dynamic>> _historyFuture;
  final String baseUrl = 'http://192.168.18.117:5000';
  final Set<int> _expandedItems = {};

  @override
  void initState() {
    super.initState();
    _checkAuth();
    _historyFuture = _loadHistory();
  }

  Future<void> _checkAuth() async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString('token');
    if (token == null) {
      Navigator.pushReplacementNamed(context, '/login');
    }
  }

  Future<List<dynamic>> _loadHistory() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final token = prefs.getString('token');
      
      if (token == null) {
        return [];
      }

      final response = await http.get(
        Uri.parse('$baseUrl/history/get'),
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $token',
        },
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        final historyList = data['history'] as List<dynamic>;
        
        // Map API response to UI format
        return historyList.map((item) {
          // Format timestamp
          String formattedDate = '';
          if (item['created_at'] != null) {
            try {
              final dateTime = DateTime.parse(item['created_at']);
              formattedDate = '${dateTime.day}/${dateTime.month}/${dateTime.year}';
            } catch (e) {
              formattedDate = item['created_at'].toString();
            }
          }

          return {
            'latex_problem': item['latex'] ?? item['cleaned_question'] ?? 'Unknown Problem',
            'cleaned_question': item['cleaned_question'],
            'problem_type': item['question_type'] ?? 'Math',
            'solution': item['solution'] ?? 'No solution',
            'steps': item['steps'],
            'steps_list': item['steps_list'] ?? [],
            'timestamp': formattedDate,
            'id': item['id'],
          };
        }).toList();
      } else if (response.statusCode == 401) {
        // Token expired or invalid
        final prefs = await SharedPreferences.getInstance();
        await prefs.remove('token');
        if (mounted) {
          Navigator.pushReplacementNamed(context, '/login');
        }
        return [];
      } else {
        // Handle other errors
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('Error loading history: ${response.statusCode}'),
              backgroundColor: Colors.red,
            ),
          );
        }
        return [];
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Error: ${e.toString()}'),
            backgroundColor: Colors.red,
          ),
        );
      }
      return [];
    }
  }

  Future<void> _refreshHistory() async {
    setState(() {
      _historyFuture = _loadHistory();
    });
  }

  Future<void> _deleteHistoryItem(int historyId) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final token = prefs.getString('token');
      
      if (token == null) {
        return;
      }

      final response = await http.delete(
        Uri.parse('$baseUrl/history/delete/$historyId'),
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $token',
        },
      );

      if (response.statusCode == 200) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('History item deleted'),
              backgroundColor: Colors.green,
            ),
          );
          _refreshHistory();
        }
      } else {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('Error deleting: ${response.statusCode}'),
              backgroundColor: Colors.red,
            ),
          );
        }
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Error: ${e.toString()}'),
            backgroundColor: Colors.red,
          ),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final themeProvider = Provider.of<ThemeProvider>(context);

    return Scaffold(
      backgroundColor: themeProvider.isDarkMode
          ? const Color(0xff0f0f18)
          : Colors.white,
      appBar: AppBar(
        backgroundColor: themeProvider.isDarkMode
            ? const Color(0xff0f0f18)
            : Colors.white,
        elevation: 0,
        title: Text(
          "Your Solved History",
          style: TextStyle(
            color: themeProvider.isDarkMode ? Colors.white : Colors.black,
            fontSize: 24,
            fontWeight: FontWeight.bold,
          ),
        ),
        actions: [
          IconButton(
            icon: Icon(
              Icons.refresh,
              color: themeProvider.isDarkMode ? Colors.white : Colors.black,
            ),
            onPressed: _refreshHistory,
            tooltip: 'Refresh',
          ),
        ],
      ),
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
            _buildNavItem(Icons.home_outlined, "Home", false, () {
              Navigator.pushReplacement(
                context,
                MaterialPageRoute(builder: (_) => const HomeScreen()),
              );
            }),
            _buildNavItem(Icons.history_outlined, "History", true, () {}),
          ],
        ),
      ),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: FutureBuilder<List<dynamic>>(
                future: _historyFuture,
                builder: (context, snapshot) {
                  if (snapshot.connectionState == ConnectionState.waiting) {
                    return const Center(child: CircularProgressIndicator(color: Colors.purpleAccent));
                  } else if (snapshot.hasError) {
                    return Center(
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          const Icon(Icons.error_outline, color: Colors.red, size: 48),
                          const SizedBox(height: 16),
                          Text(
                            "Error: ${snapshot.error}",
                            style: const TextStyle(color: Colors.white),
                            textAlign: TextAlign.center,
                          ),
                          const SizedBox(height: 16),
                          ElevatedButton(
                            onPressed: _refreshHistory,
                            child: const Text('Retry'),
                          ),
                        ],
                      ),
                    );
                  } else if (!snapshot.hasData || snapshot.data!.isEmpty) {
                    return Center(
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          const Icon(Icons.history, color: Colors.white54, size: 64),
                          const SizedBox(height: 16),
                          const Text(
                            "No history found.",
                            style: TextStyle(color: Colors.white54, fontSize: 16),
                          ),
                          const SizedBox(height: 8),
                          const Text(
                            "Solve some problems to see them here!",
                            style: TextStyle(color: Colors.white38, fontSize: 14),
                          ),
                        ],
                      ),
                    );
                  }

                  final historyItems = snapshot.data!;
                  return RefreshIndicator(
                    onRefresh: _refreshHistory,
                    color: Colors.purpleAccent,
                    child: ListView.builder(
                      itemCount: historyItems.length,
                      itemBuilder: (context, index) {
                        final item = historyItems[index];
                        return Dismissible(
                          key: Key(item['id'].toString()),
                          direction: DismissDirection.endToStart,
                          background: Container(
                            alignment: Alignment.centerRight,
                            padding: const EdgeInsets.only(right: 20),
                            decoration: BoxDecoration(
                              color: Colors.red,
                              borderRadius: BorderRadius.circular(20),
                            ),
                            child: const Icon(Icons.delete, color: Colors.white),
                          ),
                          onDismissed: (direction) {
                            _deleteHistoryItem(item['id']);
                          },
                          child: GestureDetector(
                            onTap: () {
                              setState(() {
                                if (_expandedItems.contains(item['id'])) {
                                  _expandedItems.remove(item['id']);
                                } else {
                                  _expandedItems.add(item['id']);
                                }
                              });
                            },
                            child: AnimatedContainer(
                              duration: const Duration(milliseconds: 300),
                              margin: const EdgeInsets.only(bottom: 14),
                              padding: const EdgeInsets.all(16),
                              decoration: BoxDecoration(
                                color: const Color(0xff1b1b2b),
                                borderRadius: BorderRadius.circular(20),
                                boxShadow: _expandedItems.contains(item['id'])
                                    ? [
                                        BoxShadow(
                                          color: Colors.purpleAccent.withOpacity(0.3),
                                          blurRadius: 10,
                                          offset: const Offset(0, 5),
                                        )
                                      ]
                                    : null,
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Row(
                                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                    children: [
                                      Expanded(
                                        child: Column(
                                          crossAxisAlignment: CrossAxisAlignment.start,
                                          children: [
                                            // Human Readable Format
                                            Text(
                                              item["question_readable"] ?? item["cleaned_question"] ?? "Unknown Problem",
                                              style: const TextStyle(
                                                color: Colors.white,
                                                fontSize: 16,
                                                fontWeight: FontWeight.bold,
                                              ),
                                            ),
                                            const SizedBox(height: 4),
                                            // LaTeX Format
                                            Container(
                                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                              decoration: BoxDecoration(
                                                color: const Color(0xff2a2a3a),
                                                borderRadius: BorderRadius.circular(8),
                                                border: Border.all(
                                                  color: Colors.orange.withOpacity(0.3),
                                                  width: 1,
                                                ),
                                              ),
                                              child: Text(
                                                item['latex'] ?? item['latex_problem'] ?? 'No LaTeX available',
                                                style: const TextStyle(
                                                  color: Colors.orangeAccent,
                                                  fontSize: 12,
                                                  fontFamily: 'monospace',
                                                ),
                                              ),
                                            ),
                                          ],
                                        ),
                                      ),
                                      Row(
                                        children: [
                                          Icon(
                                            _expandedItems.contains(item['id'])
                                                ? Icons.expand_less
                                                : Icons.expand_more,
                                            color: Colors.white54,
                                            size: 20,
                                          ),
                                          const SizedBox(width: 8),
                                          IconButton(
                                            icon: const Icon(Icons.delete_outline, color: Colors.red, size: 20),
                                            onPressed: () => _deleteHistoryItem(item['id']),
                                          ),
                                        ],
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 6),
                                  Text(
                                    item["solution"] ?? "No solution",
                                    maxLines: _expandedItems.contains(item['id']) ? null : 2,
                                    overflow: _expandedItems.contains(item['id']) ? TextOverflow.visible : TextOverflow.ellipsis,
                                    style: const TextStyle(
                                      color: Colors.white70,
                                      fontSize: 15,
                                    ),
                                  ),
                                  if (_expandedItems.contains(item['id']) && (item["steps"] != null && item["steps"].toString().isNotEmpty))
                                    Padding(
                                      padding: const EdgeInsets.only(top: 16),
                                      child: Column(
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        children: [
                                          const Text(
                                            "Step-by-Step Solution:",
                                            style: TextStyle(
                                              color: Colors.purpleAccent,
                                              fontSize: 16,
                                              fontWeight: FontWeight.bold,
                                            ),
                                          ),
                                          const SizedBox(height: 8),
                                          Container(
                                            padding: const EdgeInsets.all(12),
                                            decoration: BoxDecoration(
                                              color: const Color(0xff2a2a3a),
                                              borderRadius: BorderRadius.circular(12),
                                              border: Border.all(
                                                color: Colors.purpleAccent.withOpacity(0.3),
                                                width: 1,
                                              ),
                                            ),
                                            child: Text(
                                              item["steps"] ?? "No steps available",
                                              style: const TextStyle(
                                                color: Colors.white,
                                                fontSize: 14,
                                                height: 1.6,
                                              ),
                                            ),
                                          ),
                                        ],
                                      ),
                                    ),
                                  const SizedBox(height: 10),
                                  Row(
                                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                    children: [
                                      Container(
                                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                                        decoration: BoxDecoration(
                                          color: Colors.blue.withOpacity(.2),
                                          borderRadius: BorderRadius.circular(30),
                                        ),
                                        child: Text(
                                          item["problem_type"]?.toUpperCase() ?? "MATH",
                                          style: const TextStyle(
                                            color: Colors.blueAccent,
                                            fontSize: 12,
                                          ),
                                        ),
                                      ),
                                      Text(
                                        item["timestamp"] ?? "",
                                        style: const TextStyle(color: Colors.white54, fontSize: 12),
                                      ),
                                      Container(
                                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                                        decoration: BoxDecoration(
                                          color: Colors.green.withOpacity(.2),
                                          borderRadius: BorderRadius.circular(30),
                                        ),
                                        child: const Text(
                                          "Solved",
                                          style: TextStyle(color: Colors.greenAccent, fontSize: 12),
                                        ),
                                      ),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          ),
                        );
                      },
                    ),
                  );
                },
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
}