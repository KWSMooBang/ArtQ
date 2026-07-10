// Smoke test for the app scaffold (feat-001).
//
// Verifies the app boots into the Home (Event List) tab and renders the four
// bottom navigation destinations wired by the router.

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:artq/core/session/session_id_store.dart';
import 'package:artq/features/events/presentation/events_providers.dart';
import 'package:artq/main.dart';

import 'support/fake_events_api.dart';

void main() {
  testWidgets('boots into Home tab with 4 bottom navigation destinations',
      (WidgetTester tester) async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          sharedPreferencesProvider.overrideWithValue(prefs),
          // Avoid a real network call from the Home (Event List) tab.
          eventsApiProvider.overrideWithValue(
            FakeEventsApi(pageBuilder: emptyEventPage),
          ),
        ],
        child: const ArtQApp(),
      ),
    );
    await tester.pumpAndSettle();

    // Bottom navigation present with all four tabs.
    expect(find.byType(NavigationBar), findsOneWidget);
    expect(find.text('홈'), findsOneWidget);
    expect(find.text('지도'), findsOneWidget);
    expect(find.text('큐레이션'), findsOneWidget);
    expect(find.text('AI'), findsOneWidget);

    // Home (Event List) is the initial route: its app bar title renders.
    expect(find.widgetWithText(AppBar, 'ArtQ'), findsOneWidget);
  });

  testWidgets('session id is generated and persisted on first use',
      (WidgetTester tester) async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    final store = SessionIdStore(prefs);

    final first = await store.ensure();
    final second = await store.ensure();

    expect(first, isNotEmpty);
    expect(second, equals(first)); // stable across calls
    expect(prefs.getString('anonymous_session_id'), equals(first));
  });
}
