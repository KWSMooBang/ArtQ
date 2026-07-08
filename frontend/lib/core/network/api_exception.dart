/// Common exception type for all API failures.
///
/// The backend returns errors as `{ "error": { "code", "message" } }`. The
/// [ErrorInterceptor] converts every failure — backend error, timeout, or
/// connection error — into an [ApiException] so upper layers can branch on
/// [code] (e.g. show EmptyView on `NOT_FOUND`, ErrorView otherwise).
class ApiException implements Exception {
  const ApiException({
    required this.code,
    required this.message,
    this.statusCode,
  });

  /// Machine-readable error code from the backend, or a synthetic code for
  /// transport-level failures (see [ApiErrorCode]).
  final String code;

  /// Human-readable message safe to surface in the UI.
  final String message;

  /// HTTP status code, when the failure came with a response.
  final int? statusCode;

  bool get isNotFound => code == ApiErrorCode.notFound;
  bool get isNetwork => code == ApiErrorCode.network;

  @override
  String toString() => 'ApiException($code, $message, status: $statusCode)';
}

/// Well-known error codes. Backend codes are passed through as-is; the values
/// here are the synthetic codes produced for transport-level failures.
class ApiErrorCode {
  const ApiErrorCode._();

  static const String notFound = 'NOT_FOUND';
  static const String network = 'NETWORK_ERROR';
  static const String timeout = 'TIMEOUT';
  static const String cancelled = 'CANCELLED';
  static const String unknown = 'UNKNOWN';
}
