import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:artq/core/network/api_exception.dart';
import 'package:artq/features/events/data/event_dtos.dart';
import 'package:artq/features/events/domain/event_enums.dart';
import 'package:artq/features/events/presentation/event_list_screen.dart';
import 'package:artq/features/events/presentation/events_providers.dart';

import 'support/fake_events_api.dart';

EventListResponseDto _twoPerPage(int page) {
  return EventListResponseDto(
    items: [
      fakeEventItem('${page}a', '이벤트 ${page}A'),
      fakeEventItem('${page}b', '이벤트 ${page}B'),
    ],
    total: 4,
    page: page,
    pageSize: 20,
    hasNext: page < 2,
  );
}

ProviderContainer _container(FakeEventsApi api) {
  final container = ProviderContainer(
    overrides: [eventsApiProvider.overrideWithValue(api)],
  );
  addTearDown(container.dispose);
  return container;
}

void main() {
  group('event list pagination', () {
    test('loads the first page on build', () async {
      final container = _container(FakeEventsApi(pageBuilder: _twoPerPage));

      final state = await container.read(eventListProvider.future);

      expect(state.items, hasLength(2));
      expect(state.page, 1);
      expect(state.hasNext, isTrue);
    });

    test('loadMore appends the next page and stops at the last page', () async {
      final container = _container(FakeEventsApi(pageBuilder: _twoPerPage));
      await container.read(eventListProvider.future);

      await container.read(eventListProvider.notifier).loadMore();

      final state = container.read(eventListProvider).requireValue;
      expect(state.items, hasLength(4));
      expect(state.page, 2);
      expect(state.hasNext, isFalse);

      // No further pages fetched once hasNext is false.
      await container.read(eventListProvider.notifier).loadMore();
      expect(container.read(eventListProvider).requireValue.items, hasLength(4));
    });

    test('changing the filter reloads from page 1 with wire query params',
        () async {
      final api = FakeEventsApi(pageBuilder: _twoPerPage);
      final container = _container(api);
      await container.read(eventListProvider.future);

      container.read(eventFilterProvider.notifier)
        ..setType(EventType.performance)
        ..setStatus(EventStatus.endingSoon);

      final state = await container.read(eventListProvider.future);
      expect(state.page, 1);
      expect(api.lastType, 'performance');
      expect(api.lastStatus, 'ending_soon');
    });
  });

  group('event list screen states', () {
    Widget harness(FakeEventsApi api) => ProviderScope(
          overrides: [eventsApiProvider.overrideWithValue(api)],
          child: const MaterialApp(home: EventListScreen()),
        );

    testWidgets('renders event cards from the API', (tester) async {
      // Single fully-loaded page (hasNext:false) so there's no perpetual
      // bottom load-more spinner keeping the frame from settling.
      await tester.pumpWidget(
        harness(
          FakeEventsApi(
            pageBuilder: (page) => EventListResponseDto(
              items: [
                fakeEventItem('1a', '이벤트 1A'),
                fakeEventItem('1b', '이벤트 1B'),
              ],
              total: 2,
              page: 1,
              pageSize: 20,
              hasNext: false,
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('이벤트 1A'), findsOneWidget);
      expect(find.text('이벤트 1B'), findsOneWidget);
    });

    testWidgets('shows empty state when there are no events', (tester) async {
      await tester.pumpWidget(
        harness(
          FakeEventsApi(
            pageBuilder: (page) => const EventListResponseDto(
              items: [],
              total: 0,
              page: 1,
              pageSize: 20,
              hasNext: false,
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('표시할 전시/공연이 없어요.'), findsOneWidget);
    });

    testWidgets('shows error state with retry on ApiException', (tester) async {
      await tester.pumpWidget(
        harness(
          FakeEventsApi(
            error: const ApiException(
              code: ApiErrorCode.unknown,
              message: '서버 오류가 발생했어요.',
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('서버 오류가 발생했어요.'), findsOneWidget);
      expect(find.text('다시 시도'), findsOneWidget);
    });
  });
}
