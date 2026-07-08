import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// F5 — AIAssistantScreen. Scaffolded in feat-001; behavior lands in feat-205.
///
/// [eventId] is optional context passed from EventDetailScreen's "Ask AI" entry.
class AIAssistantScreen extends ConsumerWidget {
  const AIAssistantScreen({super.key, this.eventId});

  final String? eventId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      appBar: AppBar(title: const Text('AI 도슨트')),
      body: Center(
        child: Text(
          eventId == null
              ? 'AI Assistant (feat-205)'
              : 'AI Assistant · event $eventId (feat-205)',
        ),
      ),
    );
  }
}
