import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// F4 — CurationDetailScreen. Scaffolded in feat-001; behavior lands in feat-204.
class CurationDetailScreen extends ConsumerWidget {
  const CurationDetailScreen({super.key, required this.curationId});

  final String curationId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      appBar: AppBar(title: const Text('큐레이션 상세')),
      body: Center(child: Text('Curation Detail: $curationId (feat-204)')),
    );
  }
}
