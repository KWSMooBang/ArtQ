import 'package:dio/dio.dart';

import 'api_exception.dart';

/// Maps Dio errors into the common [ApiException] type.
///
/// - Backend errors (`{ "error": { "code", "message" } }`) keep their `code`
///   and `message` so the UI can branch on the code.
/// - Transport failures (timeout, connection error, cancellation) are mapped to
///   synthetic [ApiErrorCode] values.
class ErrorInterceptor extends Interceptor {
  @override
  void onError(DioException err, ErrorInterceptorHandler handler) {
    handler.reject(
      DioException(
        requestOptions: err.requestOptions,
        response: err.response,
        type: err.type,
        error: _mapToApiException(err),
      ),
    );
  }

  ApiException _mapToApiException(DioException err) {
    switch (err.type) {
      case DioExceptionType.connectionTimeout:
      case DioExceptionType.sendTimeout:
      case DioExceptionType.receiveTimeout:
      case DioExceptionType.transformTimeout:
        return const ApiException(
          code: ApiErrorCode.timeout,
          message: '요청 시간이 초과되었어요. 잠시 후 다시 시도해 주세요.',
        );
      case DioExceptionType.cancel:
        return const ApiException(
          code: ApiErrorCode.cancelled,
          message: '요청이 취소되었어요.',
        );
      case DioExceptionType.connectionError:
        return const ApiException(
          code: ApiErrorCode.network,
          message: '네트워크에 연결할 수 없어요. 연결 상태를 확인해 주세요.',
        );
      case DioExceptionType.badCertificate:
      case DioExceptionType.badResponse:
      case DioExceptionType.unknown:
        return _fromResponse(err);
    }
  }

  ApiException _fromResponse(DioException err) {
    final response = err.response;
    final data = response?.data;

    // Expected shape: { "error": { "code": "...", "message": "..." } }
    if (data is Map && data['error'] is Map) {
      final error = data['error'] as Map;
      final code = error['code']?.toString();
      final message = error['message']?.toString();
      if (code != null && code.isNotEmpty) {
        return ApiException(
          code: code,
          message: message?.isNotEmpty == true
              ? message!
              : '요청을 처리하지 못했어요.',
          statusCode: response?.statusCode,
        );
      }
    }

    return ApiException(
      code: ApiErrorCode.unknown,
      message: '알 수 없는 오류가 발생했어요.',
      statusCode: response?.statusCode,
    );
  }
}
