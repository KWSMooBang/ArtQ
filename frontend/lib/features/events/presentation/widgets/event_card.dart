import 'package:flutter/material.dart';

import '../../data/event_dtos.dart';
import '../../domain/event_enums.dart';
import 'status_badge.dart';

/// Shared event card (F1 list, and reused by F3 bottom list / F4 curation
/// detail later). Shows thumbnail, title, venue, date range, and a status badge.
class EventCard extends StatelessWidget {
  const EventCard({super.key, required this.event, this.onTap});

  final EventListItemDto event;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _Thumbnail(url: event.thumbnail, type: event.type),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        StatusBadge(status: event.status),
                        const SizedBox(width: 6),
                        Text(
                          event.type.label,
                          style: theme.textTheme.labelSmall
                              ?.copyWith(color: theme.colorScheme.outline),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(
                      event.title,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: theme.textTheme.titleMedium
                          ?.copyWith(fontWeight: FontWeight.w600),
                    ),
                    const SizedBox(height: 4),
                    if (event.venue != null)
                      Text(
                        _venueLine(event.venue!),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: theme.textTheme.bodySmall
                            ?.copyWith(color: theme.colorScheme.onSurfaceVariant),
                      ),
                    const SizedBox(height: 2),
                    Text(
                      _dateRange(event.startDate, event.endDate),
                      style: theme.textTheme.bodySmall
                          ?.copyWith(color: theme.colorScheme.onSurfaceVariant),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  String _venueLine(VenueSummaryDto venue) {
    if (venue.region != null && venue.region!.isNotEmpty) {
      return '${venue.name} · ${venue.region}';
    }
    return venue.name;
  }

  static String _dateRange(DateTime? start, DateTime? end) {
    String fmt(DateTime d) =>
        '${d.year}.${d.month.toString().padLeft(2, '0')}.${d.day.toString().padLeft(2, '0')}';
    if (start == null && end == null) return '기간 미정';
    if (start != null && end != null) return '${fmt(start)} ~ ${fmt(end)}';
    return fmt((start ?? end)!);
  }
}

class _Thumbnail extends StatelessWidget {
  const _Thumbnail({required this.url, required this.type});

  final String? url;
  final EventType type;

  @override
  Widget build(BuildContext context) {
    const size = 88.0;
    return ClipRRect(
      borderRadius: BorderRadius.circular(10),
      child: SizedBox(
        width: size,
        height: size,
        child: (url == null || url!.isEmpty)
            ? _placeholder(context)
            : Image.network(
                url!,
                fit: BoxFit.cover,
                loadingBuilder: (context, child, progress) =>
                    progress == null ? child : _placeholder(context),
                errorBuilder: (context, _, __) => _placeholder(context),
              ),
      ),
    );
  }

  Widget _placeholder(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      color: scheme.surfaceContainerHighest,
      alignment: Alignment.center,
      child: Icon(
        type == EventType.performance
            ? Icons.theater_comedy_outlined
            : Icons.image_outlined,
        color: scheme.outline,
      ),
    );
  }
}
