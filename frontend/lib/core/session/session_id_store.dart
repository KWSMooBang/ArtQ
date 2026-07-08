import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:uuid/uuid.dart';

/// Anonymous, install-scoped session id.
///
/// v1 has no login, but the backend accepts an optional `session_id` on
/// `/ai/ask` and `/ai/vision` for rate limiting and query-log grouping
/// (see [docs/ARCHITECTURE.md] › Anonymous Session ID). We generate a UUID
/// once on first launch, persist it in `shared_preferences`, and reuse it for
/// the lifetime of the install. It is never tied to a user account.
class SessionIdStore {
  SessionIdStore(this._prefs);

  static const String _key = 'anonymous_session_id';

  final SharedPreferences _prefs;
  String? _cached;

  /// Returns the persisted session id, creating and storing one on first call.
  Future<String> ensure() async {
    final existing = _cached ?? _prefs.getString(_key);
    if (existing != null && existing.isNotEmpty) {
      return _cached = existing;
    }
    final generated = const Uuid().v4();
    await _prefs.setString(_key, generated);
    return _cached = generated;
  }

  /// Synchronously returns the id if already loaded, otherwise null.
  String? get currentOrNull => _cached ?? _prefs.getString(_key);
}

/// Overridden in `main()` after `SharedPreferences` is available.
final sharedPreferencesProvider = Provider<SharedPreferences>(
  (ref) => throw UnimplementedError(
    'sharedPreferencesProvider must be overridden in main()',
  ),
);

final sessionIdStoreProvider = Provider<SessionIdStore>(
  (ref) => SessionIdStore(ref.watch(sharedPreferencesProvider)),
);
