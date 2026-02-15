import 'package:flutter/material.dart';

class SolutionScreen extends StatelessWidget {
  final Map<String, dynamic> result;

  const SolutionScreen({super.key, required this.result});

  @override
  Widget build(BuildContext context) {
    final latex = result['latex'] as String? ?? 'N/A';
    final questionType = result['question_type'] as String? ?? 'N/A';
    final solution = result['solution'] as String? ?? 'N/A';
    final steps = result['steps'] as String? ?? 'N/A';

    return Scaffold(
      backgroundColor: const Color(0xff0f0f18),
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        title: const Text(
          '✨ Solution',
          style: TextStyle(
            color: Colors.white,
            fontSize: 24,
            fontWeight: FontWeight.bold,
          ),
        ),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios, color: Colors.white),
          onPressed: () => Navigator.of(context).pop(),
        ),
      ),
      body: Container(
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [
              Color(0xff0f0f18),
              Color(0xff1a1a2e),
            ],
          ),
        ),
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Success Header
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(24),
                  decoration: BoxDecoration(
                    gradient: const LinearGradient(
                      colors: [Color(0xff7b5cff), Color(0xff9b7cff)],
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                    ),
                    borderRadius: BorderRadius.circular(24),
                    boxShadow: [
                      BoxShadow(
                        color: const Color(0xff7b5cff).withOpacity(0.3),
                        blurRadius: 20,
                        offset: const Offset(0, 10),
                      ),
                    ],
                  ),
                  child: const Column(
                    children: [
                      Icon(
                        Icons.check_circle_outline,
                        color: Colors.white,
                        size: 48,
                      ),
                      SizedBox(height: 12),
                      Text(
                        "Solution Found!",
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 28,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      SizedBox(height: 8),
                      Text(
                        "Here's your step-by-step solution",
                        style: TextStyle(
                          color: Colors.white70,
                          fontSize: 16,
                        ),
                      ),
                    ],
                  ),
                ),

                const SizedBox(height: 30),

                // Solution Details Cards
                _buildSolutionCard(
                  icon: Icons.category,
                  title: "Question Type",
                  content: questionType,
                  color: const Color(0xff4ecdc4),
                ),

                const SizedBox(height: 20),

                _buildSolutionCard(
                  icon: Icons.text_fields,
                  title: "Human Readable Format",
                  content: result['question_readable'] ?? result['cleaned_question'] ?? 'N/A',
                  color: const Color(0xff45b7d1),
                ),

                const SizedBox(height: 20),

                _buildSolutionCard(
                  icon: Icons.functions,
                  title: "LaTeX Format",
                  content: latex,
                  color: const Color(0xfff39c12),
                ),

                const SizedBox(height: 20),

                _buildSolutionCard(
                  icon: Icons.lightbulb,
                  title: "Solution",
                  content: solution,
                  color: const Color(0xff96ceb4),
                ),

                const SizedBox(height: 20),

                _buildSolutionCard(
                  icon: Icons.list_alt,
                  title: "Step-by-Step Process",
                  content: steps,
                  color: const Color(0xffffeaa7),
                  isMultiLine: true,
                ),

                const SizedBox(height: 40),

                // Action Buttons
                Row(
                  children: [
                    Expanded(
                      child: ElevatedButton.icon(
                        onPressed: () => Navigator.of(context).pop(),
                        icon: const Icon(Icons.home),
                        label: const Text("Back to Home"),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: const Color(0xff7b5cff),
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(vertical: 16),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(16),
                          ),
                          elevation: 8,
                          shadowColor: const Color(0xff7b5cff).withOpacity(0.3),
                        ),
                      ),
                    ),
                    const SizedBox(width: 16),
                    Container(
                      decoration: BoxDecoration(
                        gradient: const LinearGradient(
                          colors: [Color(0xff4ecdc4), Color(0xff44a08d)],
                        ),
                        borderRadius: BorderRadius.circular(16),
                        boxShadow: [
                          BoxShadow(
                            color: const Color(0xff4ecdc4).withOpacity(0.3),
                            blurRadius: 8,
                            offset: const Offset(0, 4),
                          ),
                        ],
                      ),
                      child: IconButton(
                        onPressed: () {
                          // TODO: Implement share functionality
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(
                              content: Text("Share functionality coming soon!"),
                              backgroundColor: Color(0xff4ecdc4),
                            ),
                          );
                        },
                        icon: const Icon(Icons.share, color: Colors.white),
                        iconSize: 24,
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildSolutionCard({
    required IconData icon,
    required String title,
    required String content,
    required Color color,
    bool isMultiLine = false,
  }) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: const Color(0xFF1E293B).withOpacity(0.8),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: color.withOpacity(0.3),
          width: 1,
        ),
        boxShadow: [
          BoxShadow(
            color: color.withOpacity(0.1),
            blurRadius: 15,
            offset: const Offset(0, 8),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: color.withOpacity(0.2),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Icon(
                  icon,
                  color: color,
                  size: 24,
                ),
              ),
              const SizedBox(width: 12),
              Text(
                title,
                style: TextStyle(
                  color: color,
                  fontSize: 18,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          Text(
            content,
            style: TextStyle(
              color: Colors.white,
              fontSize: isMultiLine ? 14 : 16,
              height: 1.6,
              fontWeight: isMultiLine ? FontWeight.normal : FontWeight.w500,
            ),
          ),
        ],
      ),
    );
  }
}