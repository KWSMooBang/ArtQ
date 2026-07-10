import 'package:freezed_annotation/freezed_annotation.dart';

import '../domain/event_enums.dart';

part 'event_dtos.freezed.dart';
part 'event_dtos.g.dart';

/// DTOs for the events read endpoints (feat-102 backend `schemas.py`).
/// These map 1:1 to the JSON the API returns; feature code consumes them
/// directly as the models for the list screen (F1).

/// Lightweight venue info embedded in list items.
/// Includes coordinates so the same shape works for map markers (F3).
@freezed
class VenueSummaryDto with _$VenueSummaryDto {
  const factory VenueSummaryDto({
    required String id,
    required String name,
    String? region,
    double? lat,
    double? lng,
  }) = _VenueSummaryDto;

  factory VenueSummaryDto.fromJson(Map<String, dynamic> json) =>
      _$VenueSummaryDtoFromJson(json);
}

/// A single row in `GET /events`.
@freezed
class EventListItemDto with _$EventListItemDto {
  const factory EventListItemDto({
    required String id,
    required EventType type,
    required String title,
    required EventStatus status,
    @JsonKey(name: 'start_date') DateTime? startDate,
    @JsonKey(name: 'end_date') DateTime? endDate,
    String? thumbnail,
    VenueSummaryDto? venue,
  }) = _EventListItemDto;

  factory EventListItemDto.fromJson(Map<String, dynamic> json) =>
      _$EventListItemDtoFromJson(json);
}

/// Paginated `GET /events` response envelope.
@freezed
class EventListResponseDto with _$EventListResponseDto {
  const factory EventListResponseDto({
    required List<EventListItemDto> items,
    required int total,
    required int page,
    @JsonKey(name: 'page_size') required int pageSize,
    @JsonKey(name: 'has_next') required bool hasNext,
  }) = _EventListResponseDto;

  factory EventListResponseDto.fromJson(Map<String, dynamic> json) =>
      _$EventListResponseDtoFromJson(json);
}
