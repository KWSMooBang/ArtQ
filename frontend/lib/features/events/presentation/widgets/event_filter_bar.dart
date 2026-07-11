import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../domain/event_enums.dart';
import '../events_providers.dart';

/// Preset regions offered in the filter (backend does a partial `region` match
/// on the venue). `null` (전체) clears the region constraint.
const _regions = <String>[
  '서울', '경기', '인천', '부산', '대구', '대전', '광주', '울산', '강원', '제주',
];

/// Status options surfaced in F1 (SCREENS.md lists ongoing / upcoming /
/// ending soon; "ended" is not offered as a filter).
const _statusOptions = <EventStatus>[
  EventStatus.ongoing,
  EventStatus.upcoming,
  EventStatus.endingSoon,
];

/// Top-of-list filter controls: category tabs, region dropdown, status chips.
class EventFilterBar extends ConsumerWidget {
  const EventFilterBar({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final filter = ref.watch(eventFilterProvider);
    final notifier = ref.read(eventFilterProvider.notifier);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Category tabs (All / Exhibition / Performance)
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.symmetric(horizontal: 12),
          child: Row(
            children: [
              _CategoryChip(
                label: '전체',
                selected: filter.type == null,
                onSelected: () => notifier.setType(null),
              ),
              for (final type in EventType.values)
                _CategoryChip(
                  label: type.label,
                  selected: filter.type == type,
                  onSelected: () => notifier.setType(type),
                ),
            ],
          ),
        ),
        // Region + status
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
          child: Row(
            children: [
              _RegionDropdown(
                value: filter.region,
                onChanged: notifier.setRegion,
              ),
              const SizedBox(width: 12),
              Expanded(
                child: SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: Row(
                    children: [
                      for (final status in _statusOptions)
                        Padding(
                          padding: const EdgeInsets.only(right: 6),
                          child: FilterChip(
                            label: Text(status.label),
                            selected: filter.status == status,
                            onSelected: (sel) =>
                                notifier.setStatus(sel ? status : null),
                          ),
                        ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _CategoryChip extends StatelessWidget {
  const _CategoryChip({
    required this.label,
    required this.selected,
    required this.onSelected,
  });

  final String label;
  final bool selected;
  final VoidCallback onSelected;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(right: 8),
      child: ChoiceChip(
        label: Text(label),
        selected: selected,
        onSelected: (_) => onSelected(),
      ),
    );
  }
}

class _RegionDropdown extends StatelessWidget {
  const _RegionDropdown({required this.value, required this.onChanged});

  final String? value;
  final ValueChanged<String?> onChanged;

  @override
  Widget build(BuildContext context) {
    return DropdownButton<String?>(
      value: value,
      hint: const Text('지역'),
      underline: const SizedBox.shrink(),
      items: [
        const DropdownMenuItem<String?>(value: null, child: Text('전체 지역')),
        for (final region in _regions)
          DropdownMenuItem<String?>(value: region, child: Text(region)),
      ],
      onChanged: onChanged,
    );
  }
}
