import 'package:flutter/material.dart';

void main() {
  runApp(const AixphonicApp());
}

class AixphonicApp extends StatelessWidget {
  const AixphonicApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Aixphonic AI Company OS',
      theme: ThemeData.dark(),
      home: const Scaffold(
        body: Center(
          child: Text('Aixphonic AI Company OS — Founder Mobile Console'),
        ),
      ),
    );
  }
}
