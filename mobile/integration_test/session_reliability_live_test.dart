import 'dart:convert';
import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:integration_test/integration_test.dart';
import 'package:washflow/features/auth/data/api_auth_service.dart';
import 'package:washflow/features/auth/data/api_context_service.dart';
import 'package:washflow/features/auth/data/token_store.dart';
import 'package:washflow/features/auth/domain/auth_service.dart';
import 'package:washflow/features/invitations/data/api_owner_invitation_service.dart';
import 'package:washflow/features/invitations/data/api_invitation_redemption_service.dart';

import 'final_sprint_live_test.dart' as live;

const phase = String.fromEnvironment('RELIABILITY_PHASE');
const scope = String.fromEnvironment('RELIABILITY_SCOPE');
const base = String.fromEnvironment('FINAL_SPRINT_API_URL');

Future<void> fault(
  String mode, {
  String path = '',
  String method = 'POST',
}) async {
  final r = await http.post(
    Uri.parse('$base/__qa/control'),
    headers: {'Content-Type': 'application/json'},
    body: jsonEncode({'mode': mode, 'path': path, 'method': method}),
  );
  expect(r.statusCode, 200);
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('real secure-storage process phase $phase', (t) async {
    expect(base, 'http://127.0.0.1:5200');
    expect(scope.startsWith('rel_20261201_'), isTrue);
    final store = SecureTokenStore.isolated(
      phase == 'network-auth' ? '${scope}_network' : scope,
    );
    final fixtureStore = SecureTokenStore.isolated('${scope}_fixture');
    final initialStore = SecureTokenStore.isolated('${scope}_initial');
    final auth = ApiAuthService(
      baseUrl: Uri.parse(base),
      store: store,
      timeout: const Duration(seconds: 4),
    );
    await fault('normal');
    if (phase == 'seed') {
      expect(
        await store.read(),
        isNull,
        reason: 'Use a fresh QA scope; never clear existing sessions to seed.',
      );
      final suffix = DateTime.now().microsecondsSinceEpoch.toString();
      final password =
          'QA-${base64UrlEncode(List.generate(32, (_) => Random.secure().nextInt(256)))}-Aa!';
      final ownerEmail = 'rel-owner-$suffix@example.test';
      final employeeEmail = 'rel-employee-$suffix@example.test';
      final owner = ApiAuthService(
        baseUrl: Uri.parse(base),
        store: live.MemorySession(),
      );
      final name = 'QA-R-20261201 $suffix';
      live.ok(
        await owner.registerBusiness(
          BusinessRegistrationRequest(
            businessName: name,
            ownerFullName: 'QA-R sahibi',
            email: ownerEmail,
            password: password,
          ),
        ),
      );
      live.ok(
        await owner.verifyEmail(await live.mail(ownerEmail, 'verification')),
      );
      live.ok(
        await owner.login(LoginRequest(email: ownerEmail, password: password)),
      );
      live.ok(
        await auth.registerCustomer(
          CustomerRegistrationRequest(
            fullName: 'QA-R müşteri çalışan',
            email: employeeEmail,
            password: password,
          ),
        ),
      );
      live.ok(
        await auth.verifyEmail(await live.mail(employeeEmail, 'verification')),
      );
      live.ok(
        await auth.login(
          LoginRequest(email: employeeEmail, password: password),
        ),
      );
      final context = live
          .ok(
            await ApiContextService(
              apiClient: owner.apiClient,
              session: owner,
            ).getContexts(),
          )
          .businessContexts
          .single;
      live.ok(
        await ApiOwnerInvitationService(
          apiClient: owner.apiClient,
          session: owner,
        ).create(context.businessId, employeeEmail),
      );
      live.ok(
        await ApiInvitationRedemptionService(
          apiClient: auth.apiClient,
          session: auth,
        ).accept(await live.mail(employeeEmail, 'invitation')),
      );
      await fixtureStore.write(
        jsonEncode({
          'ownerEmail': ownerEmail,
          'employeeEmail': employeeEmail,
          'password': password,
          'business': context.businessId,
          'businessName': name,
        }),
      );
      await live.loginThroughUi(t, auth, employeeEmail, password);
      await live.click(t, 'Müşteri');
      expect(find.text('Randevularım ve işletmeler'), findsOneWidget);
      await initialStore.write((await store.read())!);
      await live.capture(t, 'secure-session-seeded');
      live.ok(await owner.logout());
      debugPrint(
        'RELIABILITY: genuine Keychain session written; host must terminate this process.',
      );
    } else if (phase == 'restart') {
      final old = jsonDecode((await store.read())!) as Map<String, dynamic>;
      expect(live.ok(await auth.restoreSession()), isTrue);
      final fresh = jsonDecode((await store.read())!) as Map<String, dynamic>;
      expect(fresh['refreshToken'] == old['refreshToken'], isFalse);
      await t.pumpWidget(live.app(auth));
      await live.settleApi(t);
      await live.click(t, 'Müşteri');
      expect(find.text('Randevularım ve işletmeler'), findsOneWidget);
      await live.click(t, 'Hesap değiştir');
      final fixture = jsonDecode((await fixtureStore.read())!) as Map;
      await live.click(t, '${fixture['businessName']} · Çalışan');
      expect(find.text('Atanan işlerim'), findsOneWidget);
      debugPrint('LIVE_BACKGROUND: secure-session');
      await t.runAsync(() => Future<void>.delayed(const Duration(seconds: 6)));
      await live.settleApi(t);
      expect(find.text('Atanan işlerim'), findsOneWidget);
      await live.capture(t, 'secure-session-restarted-role-resumed');
      debugPrint(
        'RELIABILITY_ACCESS_EXPIRES: ${fresh['accessTokenExpiresAt']}',
      );
      debugPrint(
        'RELIABILITY: new process restored real Keychain and rotated refresh; roles/background preserved.',
      );
    } else if (phase == 'expiry') {
      final old = jsonDecode((await store.read())!) as Map<String, dynamic>;
      expect(
        DateTime.parse(old['accessTokenExpiresAt'] as String)
            .isBefore(DateTime.now().toUtc()),
        isTrue,
        reason: 'Wait for genuine server-issued JWT expiry; never edit token payloads or clocks.',
      );
      final expired = await http.get(
        Uri.parse('$base/api/v1/auth/contexts'),
        headers: {'Authorization': 'Bearer ${old['accessToken']}'},
      );
      expect(expired.statusCode, 401);
      expect(live.ok(await auth.restoreSession()), isTrue);
      final next = jsonDecode((await store.read())!) as Map;
      expect(next['refreshToken'] == old['refreshToken'], isFalse);
      expect(
        live
            .ok(
              await ApiContextService(
                apiClient: auth.apiClient,
                session: auth,
              ).getContexts(),
            )
            .customerContext,
        isNotNull,
      );
      await t.pumpWidget(live.app(auth));
      await live.settleApi(t);
      await live.click(t, 'Müşteri');
      await live.capture(t, 'secure-session-expired-token-recovered');
      live.ok(await auth.logout());
      expect(await store.read(), isNull);
      debugPrint(
        'RELIABILITY: genuinely expired JWT rejected; refresh recovered; logout cleared QA key.',
      );
    } else if (phase == 'logged-out-reopen') {
      expect(await store.read(), isNull);
      expect(live.ok(await auth.restoreSession()), isFalse);
      await t.pumpWidget(live.app(auth));
      await live.settleApi(t);
      expect(find.byKey(const ValueKey('password')), findsOneWidget);
      expect(find.text('Atanan işlerim'), findsNothing);
      await live.capture(t, 'secure-logout-reopened');
      debugPrint(
        'RELIABILITY: logged-out new process cannot restore or expose previous role.',
      );
    } else if (phase == 'network-auth') {
      final fixture = jsonDecode((await fixtureStore.read())!) as Map;
      live.ok(
        await auth.login(
          LoginRequest(
            email: fixture['employeeEmail'] as String,
            password: fixture['password'] as String,
          ),
        ),
      );
      await fault('unavailable', path: '/api/v1/auth/contexts', method: 'GET');
      await t.pumpWidget(live.app(auth));
      await live.settleApi(t);
      expect(find.text('Randevularım ve işletmeler'), findsNothing);
      expect(find.text('Atanan işlerim'), findsNothing);
      await live.capture(t, 'api-unavailable-no-role-success');
      await fault('normal');
      await live.click(t, 'Yenile');
      await live.click(t, 'Müşteri');
      expect(find.text('Randevularım ve işletmeler'), findsOneWidget);
      await fault('drop_before', path: '/api/v1/auth/refresh');
      final failed = await auth.restoreSession();
      expect(failed, isA<AuthFailure<bool>>());
      expect(
        await store.read(),
        isNull,
        reason: 'Uncertain refresh must not replay the predecessor.',
      );
      final state = jsonDecode(
        (await http.get(Uri.parse('$base/__qa/control'))).body,
      ) as Map;
      expect(state['hits'], 1);
      await fault('normal');
      expect(live.ok(await auth.restoreSession()), isFalse);
      await live.loginThroughUi(
        t,
        auth,
        fixture['employeeEmail'] as String,
        fixture['password'] as String,
      );
      await live.click(t, 'Müşteri');
      expect(find.text('Randevularım ve işletmeler'), findsOneWidget);
      await live.capture(t, 'network-auth-explicit-relogin');
      live.ok(await auth.logout());
      debugPrint(
        'RELIABILITY: real dropped refresh did not replay; explicit login recovered after reconnection.',
      );
    } else {
      fail('Unknown reliability phase');
    }
    await t.pumpWidget(const SizedBox.shrink());
    expect(t.takeException(), isNull);
  }, timeout: const Timeout(Duration(minutes: 6)));
}
