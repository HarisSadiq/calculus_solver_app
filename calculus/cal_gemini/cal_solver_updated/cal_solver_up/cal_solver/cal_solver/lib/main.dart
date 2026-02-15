import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:cal_solver/providers/theme_provider.dart';
import 'package:cal_solver/services/notification_service.dart';
import 'package:cal_solver/screens/sign_up.dart';
import 'package:cal_solver/screens/login.dart';
import 'package:cal_solver/screens/forgot.dart';
import 'package:cal_solver/screens/profile_screen.dart';
import 'package:cal_solver/screens/home.dart';
import 'package:cal_solver/screens/history.dart';
import 'package:cal_solver/screens/settings_screen.dart';
import 'package:cal_solver/screens/splash.dart';
import 'package:cal_solver/screens/change_pass.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await NotificationService.initialize();
  runApp(const MainApp());
}

class MainApp extends StatelessWidget {
  const MainApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider(
      create: (context) => ThemeProvider(),
      child: Consumer<ThemeProvider>(
        builder: (context, themeProvider, child) {
          return MaterialApp(
            debugShowCheckedModeBanner: false,
            theme: themeProvider.currentTheme,
            initialRoute: '/',
            routes: {
              '/': (context) => const SplashScreen(),
              '/signup': (context) => SignupScreen(),
              '/login': (context) => LoginScreen(),
              '/forgot': (context) => const ForgotPasswordScreen(),
              '/profile': (context) => const ProfileScreen(),
              '/home': (context) => const HomeScreen(),
              '/history': (context) => const HistoryScreen(),
              '/settings': (context) => const SettingsScreen(),
              '/change_password': (context) => const ChangePass(),
            },
          );
        },
      ),
    );
  }
}