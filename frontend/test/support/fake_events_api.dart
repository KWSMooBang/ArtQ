import 'package:dio/dio.dart';

import 'package:artq/core/network/api_exception.dart';
import 'package:artq/features/events/data/event_dtos.dart';
import 'package:artq/features/events/data/events_api.dart';
import 'package:artq/features/events/domain/event_enums.dart';

/// Controllable fake standing in for the retrofit-generated [EventsApi].
/// Shared across tests via `eventsApiProvider.overrideWithValue(...)`.
class FakeEventsApi implements EventsApi {
  FakeEventsApi({this.pageBuilder, this.error});

  /// Builds a response for the requested page. Ignored if [error] is set.
  final EventListResponseDto Function(int page)? pageBuilder;

  /// When set, every call throws this wrapped in a [DioException], exactly as
  /// the real [ErrorInterceptor] would.
  final ApiException? error;

  String? lastType;
  String? lastRegion;
  String? lastStatus;

  @override
  Future<EventListResponseDto> listEvents({
    String? type,
    String? region,
    String? status,
    int page = 1,
    int pageSize = 20,
  }) async {
    lastType = type;
    lastRegion = region;
    lastStatus = status;
    if (error != null) {
      throw DioException(
        requestOptions: RequestOptions(path: '/events'),
        error: error,
      );
    }
    return pageBuilder!(page);
  }
}

EventListItemDto fakeEventItem(String id, String title) => EventListItemDto(
      id: id,
      type: EventType.exhibition,
      title: title,
      status: EventStatus.ongoing,
    );

EventListResponseDto emptyEventPage(int page) => const EventListResponseDto(
      items: [],
      total: 0,
      page: 1,
      pageSize: 20,
      hasNext: false,
    );
