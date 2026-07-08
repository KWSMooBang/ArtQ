import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// F2 — EventDetailScreen. Scaffolded in feat-001; behavior lands in feat-202.
class EventDetailScreen extends ConsumerWidget {
  const EventDetailScreen({super.key, required this.eventId});

  final String eventId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      appBar: AppBar(title: const Text('Event Detail')),
      body: Center(child: Text('Event Detail: $eventId (feat-202)')),
    );
  }
}
