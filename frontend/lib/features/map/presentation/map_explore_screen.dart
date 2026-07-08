import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// F3 — MapExploreScreen. Scaffolded in feat-001; behavior lands in feat-203.
class MapExploreScreen extends ConsumerWidget {
  const MapExploreScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      appBar: AppBar(title: const Text('지도')),
      body: const Center(child: Text('Map Explore (feat-203)')),
    );
  }
}
