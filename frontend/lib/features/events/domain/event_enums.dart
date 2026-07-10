import 'package:json_annotation/json_annotation.dart';

/// Event type / status enums, mirroring the backend `EventType` / `EventStatus`
/// (backend `app/domain/events/enums.py`). `@JsonValue` maps each to its wire
/// value so DTO (de)serialization matches the API exactly.

enum EventType {
  @JsonValue('exhibition')
  exhibition,
  @JsonValue('performance')
  performance,
}

enum EventStatus {
  @JsonValue('upcoming')
  upcoming,
  @JsonValue('ongoing')
  ongoing,
  @JsonValue('ending_soon')
  endingSoon,
  @JsonValue('ended')
  ended,
}

extension EventTypeX on EventType {
  /// User-facing Korean label.
  String get label => switch (this) {
        EventType.exhibition => '전시',
        EventType.performance => '공연',
      };

  /// Wire value sent as a query parameter to the backend.
  String get wire => switch (this) {
        EventType.exhibition => 'exhibition',
        EventType.performance => 'performance',
      };
}

extension EventStatusX on EventStatus {
  String get label => switch (this) {
        EventStatus.upcoming => '예정',
        EventStatus.ongoing => '진행중',
        EventStatus.endingSoon => '종료임박',
        EventStatus.ended => '종료',
      };

  String get wire => switch (this) {
        EventStatus.upcoming => 'upcoming',
        EventStatus.ongoing => 'ongoing',
        EventStatus.endingSoon => 'ending_soon',
        EventStatus.ended => 'ended',
      };
}
