import 'package:flutter/material.dart';
import 'package:flutter_math_fork/flutter_math.dart';

class SolutionScreen extends StatelessWidget {
  final Map<String, dynamic> result;

  const SolutionScreen({super.key, required this.result});

  @override
  Widget build(BuildContext context) {
    final solutionData = (result['solution'] as Map?)?.cast<String, dynamic>() ?? {};

    final questionType = (solutionData['question_type'] as String?) ?? 'N/A';

    // NEW keys from backend
    final questionLatex = (solutionData['question_latex'] as String?) ?? '';
    final finalLatex = (solutionData['latex'] as String?) ?? '';

    // Fallbacks
    final questionHuman = (solutionData['question_human'] as String?) ?? '';
    final overallSolution = (solutionData['overall_solution'] as String?) ?? '';

    final stepsListRaw = solutionData['steps_list'];
    final List<String> stepsList = (stepsListRaw is List)
        ? stepsListRaw.map((e) => e.toString()).toList()
        : <String>[];

    final stepsText = (solutionData['steps'] as String?) ?? '';

    return Scaffold(
      backgroundColor: const Color(0xff0f0f18),
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        title: const Text('✨ Solution',
          style: TextStyle(color: Colors.white, fontSize: 24, fontWeight: FontWeight.bold),
        ),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios, color: Colors.white),
          onPressed: () => Navigator.of(context).pop(),
        ),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _buildSolutionCard(
                icon: Icons.category,
                title: "Question Type",
                contentWidget: Text(
                  questionType.toUpperCase(),
                  style: const TextStyle(color: Colors.white, fontSize: 16, height: 1.6, fontWeight: FontWeight.w600),
                ),
                color: const Color(0xff4ecdc4),
              ),

              const SizedBox(height: 16),

              _buildSolutionCard(
                icon: Icons.text_fields,
                title: "Question",
                contentWidget: (questionLatex.isNotEmpty)
                    ? Math.tex(
                        questionLatex,
                        textStyle: const TextStyle(color: Colors.white, fontSize: 18),
                      )
                    : Text(
                        questionHuman.isNotEmpty ? questionHuman : "N/A",
                        style: const TextStyle(color: Colors.white, fontSize: 16, height: 1.6),
                      ),
                color: const Color(0xff45b7d1),
              ),

              const SizedBox(height: 16),

              _buildSolutionCard(
                icon: Icons.list_alt,
                title: "Step-by-Step",
                contentWidget: (stepsList.isNotEmpty)
                    ? Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: List.generate(stepsList.length, (i) {
                          final s = stepsList[i].trim();
                          return Padding(
                            padding: const EdgeInsets.only(bottom: 10),
                            child: Text(
                              "${i + 1}. $s",
                              style: const TextStyle(color: Colors.white, fontSize: 14, height: 1.6),
                            ),
                          );
                        }),
                      )
                    : Text(
                        stepsText.isNotEmpty ? stepsText : "N/A",
                        style: const TextStyle(color: Colors.white, fontSize: 14, height: 1.6),
                      ),
                color: const Color(0xffffeaa7),
              ),

              const SizedBox(height: 16),

              _buildSolutionCard(
                icon: Icons.lightbulb,
                title: "Final Answer",
                contentWidget: (finalLatex.isNotEmpty)
                    ? Math.tex(
                        finalLatex,
                        textStyle: const TextStyle(color: Colors.white, fontSize: 20, fontWeight: FontWeight.w600),
                      )
                    : Text(
                        overallSolution.isNotEmpty ? overallSolution : "N/A",
                        style: const TextStyle(color: Colors.white, fontSize: 16, height: 1.6, fontWeight: FontWeight.w600),
                      ),
                color: const Color(0xff96ceb4),
              ),
            ],
          ),
        ),
      ),
    );
  }

  // UPDATED: take a widget instead of plain string so we can render Math.tex
  Widget _buildSolutionCard({
    required IconData icon,
    required String title,
    required Widget contentWidget,
    required Color color,
  }) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: const Color(0xFF1E293B).withOpacity(0.8),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withOpacity(0.3), width: 1),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(color: color.withOpacity(0.2), borderRadius: BorderRadius.circular(12)),
                child: Icon(icon, color: color, size: 24),
              ),
              const SizedBox(width: 12),
              Text(title, style: TextStyle(color: color, fontSize: 18, fontWeight: FontWeight.bold)),
            ],
          ),
          const SizedBox(height: 16),
          contentWidget,
        ],
      ),
    );
  }
}