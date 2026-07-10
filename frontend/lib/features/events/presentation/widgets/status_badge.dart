import 'package:flutter/material.dart';

import '../../domain/event_enums.dart';

/// Small colored pill showing an event's [EventStatus].
class StatusBadge extends StatelessWidget {
  const StatusBadge({super.key, required this.status});

  final EventStatus status;

  ({Color bg, Color fg}) _colors(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return switch (status) {
      EventStatus.ongoing => (bg: const Color(0xFFE3F1E6), fg: const Color(0xFF1B7A3D)),
      EventStatus.upcoming => (bg: scheme.secondaryContainer, fg: scheme.onSecondaryContainer),
      EventStatus.endingSoon => (bg: const Color(0xFFFCE4E4), fg: const Color(0xFFB3261E)),
      EventStatus.ended => (bg: scheme.surfaceContainerHighest, fg: scheme.onSurfaceVariant),
    };
  }

  @override
  Widget build(BuildContext context) {
    final c = _colors(context);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: c.bg,
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        status.label,
        style: Theme.of(context).textTheme.labelSmall?.copyWith(
              color: c.fg,
              fontWeight: FontWeight.w600,
            ),
      ),
    );
  }
}
