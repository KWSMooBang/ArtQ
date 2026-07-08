import 'package:dio/dio.dart';

import '../session/session_id_store.dart';

/// Attaches the anonymous `session_id` to AI requests automatically so feature
/// code never has to pass it explicitly (see [docs/ARCHITECTURE.md]).
///
/// Only `/ai/*` endpoints receive the id; it is used solely for rate limiting
/// and query-log correlation.
class SessionInterceptor extends Interceptor {
  SessionInterceptor(this._store);

  final SessionIdStore _store;

  @override
  Future<void> onRequest(
    RequestOptions options,
    RequestInterceptorHandler handler,
  ) async {
    if (options.path.contains('/ai/')) {
      final id = await _store.ensure();
      options.headers['X-Session-Id'] = id;
    }
    handler.next(options);
  }
}
