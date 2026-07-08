import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../features/ai_assistant/presentation/ai_assistant_screen.dart';
import '../../features/curation/presentation/curation_detail_screen.dart';
import '../../features/curation/presentation/curation_list_screen.dart';
import '../../features/events/presentation/event_detail_screen.dart';
import '../../features/events/presentation/event_list_screen.dart';
import '../../features/home/presentation/home_shell.dart';
import '../../features/map/presentation/map_explore_screen.dart';

/// Route path/name constants so features can navigate without string literals.
class Routes {
  const Routes._();

  static const events = '/events';
  static const eventDetail = 'event-detail'; // name; path: 'events/:eventId'
  static const map = '/map';
  static const curations = '/curations';
  static const curationDetail = 'curation-detail';
  static const ai = '/ai';
}

final _rootNavigatorKey = GlobalKey<NavigatorState>();

/// App router. The four bottom tabs live in a [StatefulShellRoute] so each
/// keeps its own stack; detail routes push onto the root navigator (full-screen,
/// no bottom bar).
final routerProvider = Provider<GoRouter>((ref) {
  return GoRouter(
    navigatorKey: _rootNavigatorKey,
    initialLocation: Routes.events,
    routes: [
      StatefulShellRoute.indexedStack(
        builder: (context, state, navigationShell) =>
            HomeShell(navigationShell: navigationShell),
        branches: [
          // Tab 1 — Home (Event List)
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: Routes.events,
                builder: (context, state) => const EventListScreen(),
                routes: [
                  GoRoute(
                    path: ':eventId',
                    name: Routes.eventDetail,
                    parentNavigatorKey: _rootNavigatorKey,
                    builder: (context, state) => EventDetailScreen(
                      eventId: state.pathParameters['eventId']!,
                    ),
                  ),
                ],
              ),
            ],
          ),
          // Tab 2 — Map
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: Routes.map,
                builder: (context, state) => const MapExploreScreen(),
              ),
            ],
          ),
          // Tab 3 — Curation
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: Routes.curations,
                builder: (context, state) => const CurationListScreen(),
                routes: [
                  GoRoute(
                    path: ':curationId',
                    name: Routes.curationDetail,
                    parentNavigatorKey: _rootNavigatorKey,
                    builder: (context, state) => CurationDetailScreen(
                      curationId: state.pathParameters['curationId']!,
                    ),
                  ),
                ],
              ),
            ],
          ),
          // Tab 4 — AI
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: Routes.ai,
                builder: (context, state) => AIAssistantScreen(
                  eventId: state.uri.queryParameters['eventId'],
                ),
              ),
            ],
          ),
        ],
      ),
    ],
  );
});
