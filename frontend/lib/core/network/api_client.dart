import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../config/env.dart';
import '../session/session_id_store.dart';
import 'error_interceptor.dart';
import 'session_interceptor.dart';

/// Builds the shared [Dio] instance: base URL, timeouts, and the common
/// interceptor chain (session id → logging → error mapping).
///
/// Auto-retry on network errors and per-endpoint AI timeouts are applied by the
/// data layer that owns each call; this client provides the sane defaults.
Dio buildDio(SessionIdStore sessionIdStore) {
  final dio = Dio(
    BaseOptions(
      baseUrl: Env.apiBaseUrl,
      connectTimeout: Env.requestTimeout,
      receiveTimeout: Env.requestTimeout,
      sendTimeout: Env.requestTimeout,
      contentType: 'application/json',
      responseType: ResponseType.json,
    ),
  );

  dio.interceptors.addAll([
    SessionInterceptor(sessionIdStore),
    if (kDebugMode)
      LogInterceptor(
        requestBody: true,
        responseBody: true,
        logPrint: (Object o) => debugPrint(o.toString()),
      ),
    ErrorInterceptor(),
  ]);

  return dio;
}

/// App-wide Dio provider. Feature repositories read this to build their
/// retrofit API clients.
final dioProvider = Provider<Dio>(
  (ref) => buildDio(ref.watch(sessionIdStoreProvider)),
);
