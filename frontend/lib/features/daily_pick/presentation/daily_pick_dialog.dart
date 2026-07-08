import 'package:flutter/material.dart';

/// F6 — DailyPickDialog. Scaffolded in feat-001; behavior lands in feat-206.
///
/// On app start, [maybeShow] compares the locally stored "last shown date"
/// against today and shows the dialog at most once per day. The fetch/caching
/// logic is filled in with feat-206.
class DailyPickDialog extends StatelessWidget {
  const DailyPickDialog({super.key});

  static Future<void> maybeShow(BuildContext context) async {
    // feat-206: read last-shown date from shared_preferences, fetch
    // GET /daily-pick, and show the dialog if today hasn't been shown yet.
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('오늘의 추천'),
      content: const Text('Daily Pick (feat-206)'),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('닫기'),
        ),
      ],
    );
  }
}
