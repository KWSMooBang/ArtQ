import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/network/api_exception.dart';
import '../../../core/router/app_router.dart';
import '../../../core/widgets/empty_view.dart';
import '../../../core/widgets/error_view.dart';
import 'events_providers.dart';
import 'widgets/event_card.dart';
import 'widgets/event_card_skeleton.dart';
import 'widgets/event_filter_bar.dart';

/// F1 — EventListScreen. Category/region/status filters, infinite scroll, and
/// pull-to-refresh, wired to `GET /events` (see docs/SCREENS.md §1).
class EventListScreen extends ConsumerStatefulWidget {
  const EventListScreen({super.key});

  @override
  ConsumerState<EventListScreen> createState() => _EventListScreenState();
}

class _EventListScreenState extends ConsumerState<EventListScreen> {
  final _scrollController = ScrollController();

  @override
  void initState() {
    super.initState();
    _scrollController.addListener(_onScroll);
  }

  @override
  void dispose() {
    _scrollController.removeListener(_onScroll);
    _scrollController.dispose();
    super.dispose();
  }

  void _onScroll() {
    if (!_scrollController.hasClients) return;
    final position = _scrollController.position;
    // Trigger the next page a bit before the very bottom.
    if (position.pixels >= position.maxScrollExtent - 400) {
      ref.read(eventListProvider.notifier).loadMore();
    }
  }

  @override
  Widget build(BuildContext context) {
    final listAsync = ref.watch(eventListProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('ArtQ')),
      body: Column(
        children: [
          const EventFilterBar(),
          const Divider(height: 1),
          Expanded(
            child: RefreshIndicator(
              onRefresh: () => ref.refresh(eventListProvider.future),
              child: listAsync.when(
                loading: () => const EventCardSkeletonList(),
                error: (error, _) => _ErrorState(error: error),
                data: (state) => _EventList(
                  state: state,
                  scrollController: _scrollController,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _EventList extends StatelessWidget {
  const _EventList({required this.state, required this.scrollController});

  final EventListState state;
  final ScrollController scrollController;

  @override
  Widget build(BuildContext context) {
    if (state.items.isEmpty) {
      // Empty must still be scrollable so pull-to-refresh works.
      return ListView(
        controller: scrollController,
        children: const [
          SizedBox(height: 120),
          _EmptyState(),
        ],
      );
    }

    // +1 row for the bottom load-more indicator when more pages remain.
    final itemCount = state.items.length + (state.hasNext ? 1 : 0);

    return ListView.builder(
      controller: scrollController,
      itemCount: itemCount,
      itemBuilder: (context, index) {
        if (index >= state.items.length) {
          return const Padding(
            padding: EdgeInsets.symmetric(vertical: 16),
            child: Center(child: CircularProgressIndicator()),
          );
        }
        final event = state.items[index];
        return EventCard(
          event: event,
          onTap: () => context.pushNamed(
            Routes.eventDetail,
            pathParameters: {'eventId': event.id},
          ),
        );
      },
    );
  }
}

class _EmptyState extends ConsumerWidget {
  const _EmptyState();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final hasFilters = !ref.watch(eventFilterProvider).isEmpty;
    return EmptyView(
      message: hasFilters ? '조건에 맞는 전시/공연이 없어요.' : '표시할 전시/공연이 없어요.',
      actionLabel: hasFilters ? '필터 초기화' : null,
      onAction: hasFilters
          ? () => ref.read(eventFilterProvider.notifier).reset()
          : null,
    );
  }
}

class _ErrorState extends ConsumerWidget {
  const _ErrorState({required this.error});

  final Object error;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final message = error is ApiException
        ? (error as ApiException).message
        : '전시/공연을 불러오지 못했어요.';
    return ListView(
      children: [
        const SizedBox(height: 120),
        ErrorView(
          message: message,
          onRetry: () => ref.invalidate(eventListProvider),
        ),
      ],
    );
  }
}
