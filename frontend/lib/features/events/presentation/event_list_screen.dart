import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// F1 — EventListScreen. Scaffolded in feat-001; behavior lands in feat-201.
class EventListScreen extends ConsumerWidget {
  const EventListScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      appBar: AppBar(title: const Text('ArtQ')),
      body: const Center(child: Text('Event List (feat-201)')),
    );
  }
}
