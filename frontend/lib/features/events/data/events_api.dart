import 'package:dio/dio.dart';
import 'package:retrofit/retrofit.dart';

import 'event_dtos.dart';

part 'events_api.g.dart';

/// Retrofit client for the events endpoints. `baseUrl` is the versioned prefix
/// (`{host}/api/v1`); see [EventsApiFactory].
@RestApi()
abstract class EventsApi {
  factory EventsApi(Dio dio, {String baseUrl}) = _EventsApi;

  /// `GET /events` — list with type/region/status filters + pagination.
  /// Null query params are omitted by Dio, matching "no filter".
  @GET('/events')
  Future<EventListResponseDto> listEvents({
    @Query('type') String? type,
    @Query('region') String? region,
    @Query('status') String? status,
    @Query('page') int page = 1,
    @Query('page_size') int pageSize = 20,
  });
}
