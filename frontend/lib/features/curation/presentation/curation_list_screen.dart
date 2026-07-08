import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// F4 — CurationListScreen. Scaffolded in feat-001; behavior lands in feat-204.
class CurationListScreen extends ConsumerWidget {
  const CurationListScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      appBar: AppBar(title: const Text('큐레이션')),
      body: const Center(child: Text('Curation List (feat-204)')),
    );
  }
}
