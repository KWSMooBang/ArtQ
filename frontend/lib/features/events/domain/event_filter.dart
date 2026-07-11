import 'event_enums.dart';

/// Active filter state for the event list (F1): category (type), region, and
/// status. Any field left null means "no constraint" for that dimension.
class EventFilter {
  const EventFilter({this.type, this.region, this.status});

  final EventType? type;
  final String? region;
  final EventStatus? status;

  bool get isEmpty => type == null && region == null && status == null;

  @override
  bool operator ==(Object other) =>
      other is EventFilter &&
      other.type == type &&
      other.region == region &&
      other.status == status;

  @override
  int get hashCode => Object.hash(type, region, status);
}
