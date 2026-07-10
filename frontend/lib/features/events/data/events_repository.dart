import 'package:dio/dio.dart';

import '../../../core/network/api_exception.dart';
import '../domain/event_enums.dart';
import '../domain/event_filter.dart';
import 'event_dtos.dart';
import 'events_api.dart';

/// Data-layer entry point for the events list (F1). Translates the UI-facing
/// [EventFilter] into API query params and normalizes transport failures into
/// [ApiException] so presentation can branch on `code`.
class EventsRepository {
  const EventsRepository(this._api);

  final EventsApi _api;

  Future<EventListResponseDto> fetchEvents({
    required EventFilter filter,
    required int page,
    required int pageSize,
  }) async {
    try {
      return await _api.listEvents(
        type: filter.type?.wire,
        region: filter.region,
        status: filter.status?.wire,
        page: page,
        pageSize: pageSize,
      );
    } on DioException catch (e) {
      // ErrorInterceptor stores a mapped ApiException on `error`.
      final mapped = e.error;
      if (mapped is ApiException) throw mapped;
      throw ApiException(
        code: ApiErrorCode.unknown,
        message: '이벤트를 불러오지 못했어요.',
      );
    }
  }
}
