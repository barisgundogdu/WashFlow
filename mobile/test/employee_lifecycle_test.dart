import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:washflow/app/app.dart';
import 'package:washflow/app/routing/app_router.dart';
import 'package:washflow/core/network/api_client.dart';
import 'package:washflow/features/auth/domain/auth_service.dart';
import 'package:washflow/features/employees/employees.dart';
import 'package:washflow/features/employees/employee_screen.dart';

import 'support/redemption_fakes.dart';
import 'support/session_fakes.dart';

const employeeId = '66666666-6666-4666-8666-666666666666';
Map<String, dynamic> row({
  bool inactive = false,
  bool owner = false,
  String business = businessA,
}) => {
  'membershipId': employeeId,
  'businessId': business,
  'fullName': 'QA Çalışan',
  'version': inactive ? 8 : 7,
  'revokedAt': inactive ? '2026-12-01T10:00:00Z' : null,
  'owner': owner,
};

class FakeEmployees implements EmployeeService {
  int writes = 0;
  bool inactive = false, conflict = false, owner = false;
  Completer<AuthResult<List<EmployeeMembership>>>? delayed;
  @override
  Future<AuthResult<List<EmployeeMembership>>> list(
    String business,
    int page,
  ) async => delayed != null
      ? delayed!.future
      : AuthSuccess([
          EmployeeMembership(row(inactive: inactive, owner: owner)),
        ]);
  @override
  Future<AuthResult<EmployeeMembership>> deactivate(
    String business,
    EmployeeMembership employee,
  ) async {
    writes++;
    if (conflict) {
      return AuthFailure(
        EmployeeError(
          code: AuthErrorCode.conflict,
          reason: 'employeeHasAssignments',
        ),
      );
    }
    inactive = true;
    return AuthSuccess(EmployeeMembership(row(inactive: true)));
  }
}

Widget screen(FakeEmployees service, {bool Function()? current}) => MaterialApp(
  home: EmployeeScreen(
    service: service,
    business: businessA,
    isCurrent: current ?? () => true,
    onAuthorizationFailure: (_) async {},
  ),
);
Future<void> confirm(WidgetTester tester) async {
  await tester.tap(find.byTooltip('Devre dışı bırak'));
  await tester.pumpAndSettle();
  await tester.tap(find.text('Onayla'));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets(
    'cancel requires no write; confirmed action preserves inactive history',
    (tester) async {
      final service = FakeEmployees();
      await tester.pumpWidget(screen(service));
      await tester.pumpAndSettle();
      await tester.tap(find.byTooltip('Devre dışı bırak'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Vazgeç'));
      await tester.pumpAndSettle();
      expect(service.writes, 0);
      await confirm(tester);
      expect(service.writes, 1);
      expect(find.text('Devre dışı'), findsOneWidget);
      expect(find.text('QA Çalışan'), findsOneWidget);
      expect(find.byTooltip('Devre dışı bırak'), findsNothing);
      expect(find.textContaining('Geçmiş kayıtlar korundu'), findsOneWidget);
    },
  );
  testWidgets(
    '409 assignments displays Turkish resolution and no false success',
    (tester) async {
      final service = FakeEmployees()..conflict = true;
      await tester.pumpWidget(screen(service));
      await tester.pumpAndSettle();
      await confirm(tester);
      expect(service.writes, 1);
      expect(
        find.textContaining('Hiçbir randevu değiştirilmedi.'),
        findsOneWidget,
      );
      expect(find.text('Aktif'), findsOneWidget);
      expect(find.textContaining('devre dışı bırakıldı'), findsNothing);
    },
  );
  testWidgets('owner membership has no deactivation action', (tester) async {
    final service = FakeEmployees()..owner = true;
    await tester.pumpWidget(screen(service));
    await tester.pumpAndSettle();
    expect(find.byTooltip('Devre dışı bırak'), findsNothing);
    expect(service.writes, 0);
  });
  testWidgets(
    'late tenant response is ignored after authorization boundary changes',
    (tester) async {
      var current = true;
      final service = FakeEmployees()
        ..delayed = Completer<AuthResult<List<EmployeeMembership>>>();
      await tester.pumpWidget(screen(service, current: () => current));
      await tester.pump();
      current = false;
      service.delayed!.complete(AuthSuccess([EmployeeMembership(row())]));
      await tester.pump();
      expect(find.text('QA Çalışan'), findsNothing);
      await tester.pumpWidget(const SizedBox.shrink());
      expect(service.writes, 0);
    },
  );
  for (final role in ['Owner', 'Employee', 'Customer']) {
    testWidgets('management navigation is owner only: $role', (tester) async {
      final session = FakeSession();
      addTearDown(session.dispose);
      await tester.pumpWidget(
        WashFlowApp(
          authService: session,
          contextService: FakeContexts(
            grants(
              customer: role == 'Customer',
              businesses: role == 'Customer'
                  ? []
                  : [
                      businessContext(roles: [role]),
                    ],
            ),
          ),
          employeeService: FakeEmployees(),
          initialRoute: AppRouter.session,
        ),
      );
      await tester.pumpAndSettle();
      if (role == 'Owner') {
        await tester.scrollUntilVisible(
          find.text('Çalışan yönetimi'),
          250,
          scrollable: find.byType(Scrollable).first,
        );
        await tester.tap(find.text('Çalışan yönetimi'));
        await tester.pumpAndSettle();
        expect(find.text('QA Çalışan'), findsOneWidget);
      } else {
        expect(find.text('Çalışan yönetimi'), findsNothing);
      }
      await tester.pumpWidget(const SizedBox.shrink());
    });
  }
  test(
    'adapter sends current version and rejects mismatched tenant responses',
    () async {
      final session = RedemptionSession()..signedIn = true;
      addTearDown(session.dispose);
      var wrongTenant = false;
      final client = MockClient((request) async {
        expect(
          request.url.path,
          '/api/v1/businesses/$businessA/employees/$employeeId/deactivate',
        );
        expect(request.method, 'POST');
        expect(jsonDecode(request.body), {'version': 7});
        return http.Response(
          jsonEncode(
            row(inactive: true, business: wrongTenant ? businessB : businessA),
          ),
          200,
          headers: {'content-type': 'application/json'},
        );
      });
      addTearDown(client.close);
      final service = ApiEmployeeService(
        apiClient: ApiClient(
          baseUrl: Uri.parse('https://example.test'),
          client: client,
        ),
        session: session,
      );
      expect(
        await service.deactivate(businessA, EmployeeMembership(row())),
        isA<AuthSuccess<EmployeeMembership>>(),
      );
      wrongTenant = true;
      expect(
        await service.deactivate(businessA, EmployeeMembership(row())),
        isA<AuthFailure<EmployeeMembership>>(),
      );
    },
  );
  test(
    'adapter maps safe conflict codes without exposing raw server text',
    () async {
      final session = RedemptionSession()..signedIn = true;
      addTearDown(session.dispose);
      final client = MockClient(
        (_) async => http.Response(
          jsonEncode({
            'code': 'employeeHasAssignments',
            'message': 'sensitive raw message',
          }),
          409,
        ),
      );
      addTearDown(client.close);
      final service = ApiEmployeeService(
        apiClient: ApiClient(
          baseUrl: Uri.parse('https://example.test'),
          client: client,
        ),
        session: session,
      );
      final result = await service.deactivate(
        businessA,
        EmployeeMembership(row()),
      ) as AuthFailure<EmployeeMembership>;
      expect(
        employeeErrorMessage(result.error),
        contains('Hiçbir randevu değiştirilmedi.'),
      );
      expect(employeeErrorMessage(result.error), isNot(contains('sensitive')));
    },
  );
}
