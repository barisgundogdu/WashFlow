import '../../core/network/api_client.dart';
import '../auth/domain/auth_service.dart';
import '../auth/domain/session_service.dart';
import '../invitations/domain/invitation.dart';

class EmployeeMembership {
  EmployeeMembership(Map<String, dynamic> json)
    : id = invitationId(json['membershipId']),
      business = invitationId(json['businessId']),
      name = json['fullName'] as String,
      version = json['version'] as int,
      revokedAt = json['revokedAt'] == null
          ? null
          : DateTime.parse(json['revokedAt'] as String),
      owner = json['owner'] as bool {
    if (name.isEmpty || version < 1) throw const FormatException();
  }
  final String id, business, name;
  final int version;
  final DateTime? revokedAt;
  final bool owner;
}

class EmployeeError extends AuthError {
  EmployeeError({required super.code, this.reason});
  final String? reason;
}

String employeeErrorMessage(AuthError error) => switch (error) {
  EmployeeError(reason: 'employeeHasAssignments') => 'Çalışanın onaylı atamaları veya tamamlanmamış iş emirleri var. Önce bunları çözün. Hiçbir randevu değiştirilmedi.',
  EmployeeError(reason: 'ownerMembershipProtected') =>
    'İşletme sahibi üyeliği bu işlemle devre dışı bırakılamaz.',
  EmployeeError(reason: 'employeeVersionConflict') =>
    'Çalışan kaydı değişti. Listeyi yenileyin.',
  _ => authErrorMessage(error),
};

abstract interface class EmployeeService {
  Future<AuthResult<List<EmployeeMembership>>> list(String business, int page);
  Future<AuthResult<EmployeeMembership>> deactivate(
    String business,
    EmployeeMembership employee,
  );
}

class ApiEmployeeService implements EmployeeService {
  ApiEmployeeService({required this.apiClient, required this.session});
  final ApiClient apiClient;
  final AccessTokenProvider session;
  String root(String business) =>
      '/api/v1/businesses/${invitationId(business)}/employees';
  EmployeeMembership scoped(dynamic json, String business, {String? id}) {
    final employee = EmployeeMembership(json as Map<String, dynamic>);
    if (employee.business != business || id != null && employee.id != id) {
      throw const FormatException();
    }
    return employee;
  }

  Future<AuthResult<T>> run<T>(Future<T> Function(String) action) async {
    try {
      final identity = session is SessionIdentity
          ? session as SessionIdentity
          : null;
      final revision = identity?.sessionRevision;
      final token = await session.accessToken();
      if (token is AuthFailure<String>) return AuthFailure(token.error);
      if (token is! AuthSuccess<String> ||
          token.value.isEmpty ||
          identity != null && identity.sessionRevision != revision) {
        return AuthFailure(AuthError(code: AuthErrorCode.unauthenticated));
      }
      final result = await action(token.value);
      if (identity != null && identity.sessionRevision != revision) {
        return AuthFailure(AuthError(code: AuthErrorCode.unauthenticated));
      }
      return AuthSuccess(result);
    } on ApiException catch (e) {
      return AuthFailure(
        EmployeeError(
          reason: e.problemCode,
          code: switch (e.code) {
            ApiErrorCode.unauthenticated => AuthErrorCode.unauthenticated,
            ApiErrorCode.forbidden => AuthErrorCode.forbidden,
            ApiErrorCode.conflict => AuthErrorCode.conflict,
            ApiErrorCode.notFound => AuthErrorCode.notFound,
            ApiErrorCode.network => AuthErrorCode.network,
            ApiErrorCode.timeout => AuthErrorCode.timeout,
            ApiErrorCode.unavailable => AuthErrorCode.unavailable,
            ApiErrorCode.rateLimited => AuthErrorCode.rateLimited,
            ApiErrorCode.validation => AuthErrorCode.validation,
            _ => AuthErrorCode.unexpected,
          },
        ),
      );
    } catch (_) {
      return AuthFailure(AuthError(code: AuthErrorCode.unexpected));
    }
  }

  @override
  Future<AuthResult<List<EmployeeMembership>>> list(
    String business,
    int page,
  ) => run(
    (token) async => List.unmodifiable(
      (await apiClient.get(
        '${root(business)}/management',
        access: token,
        query: {'page': '$page'},
      ) as List).map((j) => scoped(j, business)),
    ),
  );
  @override
  Future<AuthResult<EmployeeMembership>> deactivate(
    String business,
    EmployeeMembership employee,
  ) => run((token) async {
    if (employee.business != business) throw const FormatException();
    final result = scoped(
      await apiClient.post('${root(business)}/${employee.id}/deactivate', {
        'version': employee.version,
      }, access: token),
      business,
      id: employee.id,
    );
    if (result.revokedAt == null || result.owner) throw const FormatException();
    return result;
  });
}
