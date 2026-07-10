import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/config/env.dart';
import '../../../core/network/api_client.dart';
import '../data/event_dtos.dart';
import '../data/events_api.dart';
import '../data/events_repository.dart';
import '../domain/event_enums.dart';
import '../domain/event_filter.dart';

/// Retrofit client bound to the shared Dio, targeting the versioned prefix.
final eventsApiProvider = Provider<EventsApi>((ref) {
  return EventsApi(
    ref.watch(dioProvider),
    baseUrl: '${Env.apiBaseUrl}/api/v1',
  );
});

final eventsRepositoryProvider = Provider<EventsRepository>((ref) {
  return EventsRepository(ref.watch(eventsApiProvider));
});

/// Current filter selection. The list controller watches this and reloads from
/// page 1 whenever it changes.
final eventFilterProvider =
    NotifierProvider<EventFilterNotifier, EventFilter>(EventFilterNotifier.new);

class EventFilterNotifier extends Notifier<EventFilter> {
  @override
  EventFilter build() => const EventFilter();

  void setType(EventType? type) => state = EventFilter(
        type: type,
        region: state.region,
        status: state.status,
      );

  void setRegion(String? region) => state = EventFilter(
        type: state.type,
        region: region,
        status: state.status,
      );

  void setStatus(EventStatus? status) => state = EventFilter(
        type: state.type,
        region: state.region,
        status: status,
      );

  void reset() => state = const EventFilter();
}

/// Paginated list state: the accumulated items plus pagination bookkeeping.
class EventListState {
  const EventListState({
    required this.items,
    required this.page,
    required this.hasNext,
    this.isLoadingMore = false,
  });

  final List<EventListItemDto> items;
  final int page;
  final bool hasNext;
  final bool isLoadingMore;

  EventListState copyWith({
    List<EventListItemDto>? items,
    int? page,
    bool? hasNext,
    bool? isLoadingMore,
  }) {
    return EventListState(
      items: items ?? this.items,
      page: page ?? this.page,
      hasNext: hasNext ?? this.hasNext,
      isLoadingMore: isLoadingMore ?? this.isLoadingMore,
    );
  }
}

/// Owns the event list for F1. `build` loads page 1 for the current filter;
/// [loadMore] appends the next page for infinite scroll. Pull-to-refresh is
/// handled by the UI via `ref.refresh(eventListProvider.future)`.
final eventListProvider =
    AsyncNotifierProvider<EventListNotifier, EventListState>(
        EventListNotifier.new);

class EventListNotifier extends AsyncNotifier<EventListState> {
  static const int pageSize = 20;

  @override
  Future<EventListState> build() async {
    // Reload from the first page whenever the filter changes.
    final filter = ref.watch(eventFilterProvider);
    final repo = ref.watch(eventsRepositoryProvider);
    final resp = await repo.fetchEvents(filter: filter, page: 1, pageSize: pageSize);
    return EventListState(
      items: resp.items,
      page: resp.page,
      hasNext: resp.hasNext,
    );
  }

  /// Appends the next page. No-op while already loading, on the last page, or
  /// before the first page has loaded. A failed page load stops the spinner and
  /// keeps existing items (the bottom loader can be retried by scrolling).
  Future<void> loadMore() async {
    final current = state.valueOrNull;
    if (current == null || !current.hasNext || current.isLoadingMore) return;

    state = AsyncData(current.copyWith(isLoadingMore: true));
    final filter = ref.read(eventFilterProvider);
    final repo = ref.read(eventsRepositoryProvider);
    final nextPage = current.page + 1;

    try {
      final resp = await repo.fetchEvents(
        filter: filter,
        page: nextPage,
        pageSize: pageSize,
      );
      state = AsyncData(
        current.copyWith(
          items: [...current.items, ...resp.items],
          page: resp.page,
          hasNext: resp.hasNext,
          isLoadingMore: false,
        ),
      );
    } catch (_) {
      state = AsyncData(current.copyWith(isLoadingMore: false));
    }
  }
}
