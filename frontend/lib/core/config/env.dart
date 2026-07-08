/// Environment configuration.
///
/// The API base URL is injected per environment (dev/staging/prod) at build
/// time via `--dart-define=API_BASE_URL=...` and is never hardcoded per
/// [docs/API_INTEGRATION.md]. The default points at a local backend so the app
/// still boots during development without extra flags.
class Env {
  const Env._();

  /// Backend base URL, e.g. `https://api.artq.app`.
  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://localhost:8000',
  );

  /// Google Maps API key (used by native platform config / map screens).
  /// Injected separately per platform; kept here for Dart-side reference only.
  static const String googleMapsApiKey = String.fromEnvironment(
    'GOOGLE_MAPS_API_KEY',
    defaultValue: '',
  );

  /// Standard request timeout for regular queries.
  static const Duration requestTimeout = Duration(seconds: 10);

  /// Extended timeout for AI endpoints (`/ai/ask`, `/ai/vision`).
  static const Duration aiRequestTimeout = Duration(seconds: 30);
}
