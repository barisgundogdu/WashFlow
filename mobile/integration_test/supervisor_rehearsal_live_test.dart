import 'dart:convert';
import 'dart:io';

import 'package:washflow/main.dart' as production;

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:integration_test/integration_test.dart';
import 'package:washflow/app/app.dart';
import 'package:washflow/app/routing/app_router.dart';
import 'package:washflow/features/auth/data/api_auth_service.dart';
import 'package:washflow/features/auth/data/api_context_service.dart';
import 'package:washflow/features/auth/data/token_store.dart';
import 'package:washflow/features/auth/domain/auth_service.dart';
import 'package:washflow/features/business_settings/data/api_business_settings_service.dart';
import 'package:washflow/features/business_settings/domain/business_settings.dart';
import 'package:washflow/features/customer_booking/customer_booking.dart';
import 'package:washflow/features/customer_vehicles/data/api_customer_vehicle_service.dart';
import 'package:washflow/features/customer_vehicles/domain/customer_vehicles.dart';
import 'package:washflow/features/finance/finance.dart';
import 'package:washflow/features/invitations/data/api_owner_invitation_service.dart';
import 'package:washflow/features/invitations/data/api_invitation_redemption_service.dart';
import 'package:washflow/features/scheduling/data/api_scheduling_service.dart';
import 'package:washflow/features/scheduling/domain/scheduling.dart';
import 'package:washflow/features/service_catalog/data/api_catalog_service.dart';
import 'package:washflow/features/service_catalog/domain/service_catalog.dart';
import 'package:washflow/features/work_orders/work_orders.dart';
import 'package:washflow/features/work_orders/work_order_screen.dart';

// Opt-in supervisor rehearsal. Host must verify the existing persistent QA identity on port 55440 before launch.
// Existing secure-store values are read only for preservation assertions; no reset or credential diagnostics.
const base = String.fromEnvironment('FINAL_SPRINT_API_URL');
const qaPrefix = String.fromEnvironment(
  'FINAL_QA_PREFIX',
  defaultValue: 'QA P0 SUNUM',
);

class MemorySession implements TokenStore {
  String? value;
  @override
  Future<String?> read() async => value;
  @override
  Future<void> write(String text) async {
    value = text;
  }

  @override
  Future<void> clear() async {
    value = null;
  }
}

T ok<T>(AuthResult<T> result) {
  expect(
    result is AuthSuccess<T>,
    isTrue,
    reason: result is AuthFailure<T>
        ? 'API semantic error: ${result.error.code.name}'
        : null,
  );
  return (result as AuthSuccess<T>).value;
}

ApiAuthService actor() =>
    ApiAuthService(baseUrl: Uri.parse(base), store: MemorySession());
Future<String> mail(String address, String purpose) async {
  for (var i = 0; i < 100; i++) {
    final r = await http.post(
      Uri.parse('$base/api/dev/email/$purpose/take'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'email': address}),
    );
    if (r.statusCode == 200) {
      return (jsonDecode(r.body) as Map)['token'] as String;
    }
    expect(r.statusCode, 404);
    await Future<void>.delayed(const Duration(milliseconds: 100));
  }
  throw StateError('Isolated memory mailbox not ready');
}

Future<void> click(WidgetTester t, String label) async {
  final f = find.text(label);
  if (f.evaluate().isEmpty) {
    await t.scrollUntilVisible(
      f,
      250,
      scrollable: find.byType(Scrollable).first,
      maxScrolls: 60,
    );
  }
  await t.ensureVisible(f.last);
  await t.pumpAndSettle();
  await t.tap(f.last);
  await t.pumpAndSettle();
}

Future<void> text(WidgetTester t, String label, String value) async {
  final f = find.widgetWithText(TextField, label);
  if (f.evaluate().isEmpty) {
    await t.scrollUntilVisible(
      f,
      250,
      scrollable: find.byType(Scrollable).first,
      maxScrolls: 60,
    );
  }
  await t.ensureVisible(f);
  await t.pumpAndSettle();
  await t.enterText(f, value);
  await t.pumpAndSettle();
}

Future<void> capture(WidgetTester t, String name) async {
  await t.pumpAndSettle();
  debugPrint('LIVE_CAPTURE: $name');
  await t.runAsync(() => Future<void>.delayed(const Duration(seconds: 3)));
}

Future<void> settleApi(WidgetTester t) async {
  await t.pumpAndSettle();
  await t.pump(const Duration(milliseconds: 300));
  await t.pumpAndSettle();
}

Widget app(ApiAuthService auth) => WashFlowApp(
  authService: auth,
  contextService: ApiContextService(apiClient: auth.apiClient, session: auth),
  initialRoute: AppRouter.session,
  customerBookingService: ApiCustomerBookingService(
    apiClient: auth.apiClient,
    session: auth,
  ),
  customerVehicleService: ApiCustomerVehicleService(
    apiClient: auth.apiClient,
    session: auth,
  ),
  schedulingService: ApiSchedulingService(
    apiClient: auth.apiClient,
    session: auth,
  ),
  settingsService: ApiBusinessSettingsService(
    apiClient: auth.apiClient,
    session: auth,
  ),
  catalogService: ApiCatalogService(apiClient: auth.apiClient, session: auth),
  workOrderService: ApiWorkOrderService(
    apiClient: auth.apiClient,
    session: auth,
  ),
  financeService: ApiFinanceService(apiClient: auth.apiClient, session: auth),
);

// Exercise the actual login form without reading or changing the demo Keychain.
Future<void> loginThroughUi(
  WidgetTester t,
  ApiAuthService auth,
  String email,
  String password,
) async {
  await t.pumpWidget(const SizedBox.shrink());
  ok(await auth.logout());
  await t.pumpWidget(app(auth));
  await settleApi(t);
  await t.enterText(find.byKey(const ValueKey('email')), email);
  await t.enterText(find.byKey(const ValueKey('password')), password);
  final submit = find.byKey(const ValueKey('submit'));
  await t.ensureVisible(submit);
  await t.tap(submit);
  await settleApi(t);
  expect(find.byKey(const ValueKey('password')), findsNothing);
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets(
    'live customer booking employee ordered execution overdue and owner finance remain integrated',
    (t) async {
      expect(
        base,
        'http://127.0.0.1:5080',
        reason: 'Only the explicitly isolated final-sprint loopback backend is permitted.',
      );
      expect(
        const bool.fromEnvironment('SUPERVISOR_SAFE_RUN'),
        isTrue,
        reason:
            'Use scripts/qa/run_supervisor_rehearsal.py with --no-uninstall.',
      );
      const phase = String.fromEnvironment('P0_PHASE');
      const scope = String.fromEnvironment('WASHFLOW_QA_SESSION_SCOPE');
      const existingScope = String.fromEnvironment('P0_EXISTING_SCOPE');
      expect(RegExp(r'^p0_[0-9]{8}_[a-f0-9]{16}$').hasMatch(scope), isTrue);
      expect(existingScope.startsWith('launcher_'), isTrue);
      final originalSession = await const SecureTokenStore().read();
      final existingSession = await SecureTokenStore.isolated(existingScope)
          .read();
      if (phase == 'prepare-session') {
        // Explicit preparation of a missing QA login, never replacement of a saved session.
        expect(
          existingSession,
          isNull,
          reason: 'An existing QA session must never be overwritten.',
        );
        final priorFixture = File(
          '${Directory.systemTemp.path}/washflow-p0-rehearsal.json',
        );
        final data = jsonDecode(await priorFixture.readAsString()) as Map;
        final saved = ApiAuthService(
          baseUrl: Uri.parse(base),
          store: SecureTokenStore.isolated(existingScope),
        );
        await loginThroughUi(
          t,
          saved,
          data['ownerEmail'] as String,
          data['password'] as String,
        );
        expect(find.text('İşletme sahibi'), findsOneWidget);
        expect(
          await SecureTokenStore.isolated(existingScope).read(),
          isNotNull,
        );
        expect(await const SecureTokenStore().read(), originalSession);
        debugPrint(
          'MISSING_QA_SESSION_ESTABLISHED: normal existing-account login; no fixture or ledger writes',
        );
        return;
      }
      expect(
        existingSession,
        isNotNull,
        reason:
            'The pre-existing launcher Keychain session must remain available.',
      );
      final secureStore = SecureTokenStore.isolated(scope);
      final fixture = File(
        '${Directory.systemTemp.path}/washflow-p0-rehearsal.json',
      );
      if (phase == 'screenshots') {
        final data = jsonDecode(await fixture.readAsString()) as Map;
        for (final role in ['customer', 'employee', 'owner']) {
          final auth = actor();
          await loginThroughUi(
            t,
            auth,
            data['${role}Email'] as String,
            data['password'] as String,
          );
          if (role == 'employee') {
            await click(t, '${data['businessName']} · Çalışan');
          }
          // Allow the normal transition SnackBar to finish before capture.
          await t.pump(const Duration(seconds: 5));
          await settleApi(t);
          await capture(t, 'final-$role-dashboard');
          if (role == 'customer') {
            await click(t, 'Randevularım ve işletmeler');
            await text(
              t,
              'İşletme, il veya ilçe',
              data['businessName'] as String,
            );
            await click(t, 'Ara');
            await capture(t, 'final-customer-discovery');
          }
          if (role == 'employee') {
            await click(t, 'Atanan işlerim');
            await capture(t, 'final-employee-list');
          }
        }
        expect(await const SecureTokenStore().read(), originalSession);
        expect(
          await SecureTokenStore.isolated(existingScope).read(),
          existingSession,
        );
        return;
      }
      if (phase == 'reopen') {
        final before = jsonDecode((await secureStore.read())!) as Map;
        final data = jsonDecode(await fixture.readAsString()) as Map;
        await production.main();
        await settleApi(t);
        final after = jsonDecode((await secureStore.read())!) as Map;
        expect(before['refreshToken'] == after['refreshToken'], isFalse);
        expect(find.text('İşletme sahibi'), findsOneWidget);
        await click(t, 'Finans yönetimi');
        expect(find.textContaining('450,00 TL'), findsWidgets);
        await capture(t, 'p0-reopened-owner-finance');
        final auth = ApiAuthService(
          baseUrl: Uri.parse(base),
          store: MemorySession(),
        );
        ok(
          await auth.login(
            LoginRequest(
              email: data['ownerEmail'] as String,
              password: data['password'] as String,
            ),
          ),
        );
        final finance = ApiFinanceService(
          apiClient: auth.apiClient,
          session: auth,
        );
        final report = ok(await finance.report(data['business'] as String));
        expect(report.totals['earnedRevenue']!.wire, '450.00');
        expect(report.totals['collectedPayments']!.wire, '150.00');
        expect(report.totals['expenses']!.wire, '100.00');
        expect(report.totals['unpaidBalance']!.wire, '300.00');
        expect(await const SecureTokenStore().read(), originalSession);
        expect(
          await SecureTokenStore.isolated(existingScope).read(),
          existingSession,
        );
        debugPrint(
          'P0_REOPEN_PASSED: actual process restart, refresh rotation, finance and existing Keychain values preserved.',
        );
        return;
      }
      expect(phase, 'flow');
      expect(
        await secureStore.read(),
        isNull,
        reason: 'Use a fresh isolated rehearsal scope; never overwrite an existing session.',
      );
      final owner = actor(), customer = actor(), employee = actor();
      final suffix = DateTime.now().microsecondsSinceEpoch.toString();
      final password = 'Ephemeral-${workRequestId()}-A1!';
      final ownerEmail = 'owner-$suffix@example.test',
          customerEmail = 'customer-$suffix@example.test',
          employeeEmail = 'employee-$suffix@example.test',
          businessName = '$qaPrefix $suffix';
      ok(
        await owner.registerBusiness(
          BusinessRegistrationRequest(
            businessName: businessName,
            ownerFullName: '$qaPrefix sahibi',
            email: ownerEmail,
            password: password,
          ),
        ),
      );
      ok(await owner.verifyEmail(await mail(ownerEmail, 'verification')));
      ok(
        await owner.login(LoginRequest(email: ownerEmail, password: password)),
      );
      for (final pair in [
        (auth: customer, email: customerEmail, name: '$qaPrefix müşterisi'),
        (auth: employee, email: employeeEmail, name: '$qaPrefix çalışanı'),
      ]) {
        ok(
          await pair.auth.registerCustomer(
            CustomerRegistrationRequest(
              fullName: pair.name,
              email: pair.email,
              password: password,
            ),
          ),
        );
        ok(await pair.auth.verifyEmail(await mail(pair.email, 'verification')));
        ok(
          await pair.auth.login(
            LoginRequest(email: pair.email, password: password),
          ),
        );
      }
      final ownerContexts = ok(
        await ApiContextService(
          apiClient: owner.apiClient,
          session: owner,
        ).getContexts(),
      );
      final business = ownerContexts.businessContexts.single;
      ok(
        await ApiOwnerInvitationService(
          apiClient: owner.apiClient,
          session: owner,
        ).create(business.businessId, employeeEmail),
      );
      ok(
        await ApiInvitationRedemptionService(
          apiClient: employee.apiClient,
          session: employee,
        ).accept(await mail(employeeEmail, 'invitation')),
      );
      final scheduling = ApiSchedulingService(
        apiClient: owner.apiClient,
        session: owner,
      );
      final settingsApi = ApiBusinessSettingsService(
        apiClient: owner.apiClient,
        session: owner,
      );
      final catalog = ApiCatalogService(
        apiClient: owner.apiClient,
        session: owner,
      );
      final workApi = ApiWorkOrderService(
        apiClient: owner.apiClient,
        session: owner,
      );
      var settings = ok(await settingsApi.read(business.businessId));
      settings = ok(
        await settingsApi.save(
          settings.change(
            fields: {
              ...settings.fields,
              'timeZoneId': 'Europe/Istanbul',
              'city': 'İstanbul',
            },
            hours: [
              for (var day = 1; day <= 7; day++)
                OpeningDay(day, false, 0, 1440),
            ],
          ),
        ),
      );
      final area = ok(
        await scheduling.saveArea(
          business.businessId,
          const WorkAreaInput('Prova dış alan', 2),
        ),
      );
      final secondArea = ok(
        await scheduling.saveArea(
          business.businessId,
          const WorkAreaInput('Prova iç alan', 1),
        ),
      );
      final crew = ok(await scheduling.employees(business.businessId)).single;
      final now = DateTime.now().toUtc();
      ok(
        await scheduling.saveAvailability(
          business.businessId,
          crew.membershipId,
          AvailabilityInput(
            DateTime.utc(
              now.year,
              now.month,
              now.day,
            ).subtract(const Duration(days: 1)),
            DateTime.utc(
              now.year,
              now.month,
              now.day,
            ).add(const Duration(days: 2)),
          ),
        ),
      );
      final service = ok(
        await catalog.save(
          business.businessId,
          CatalogDraft(
            name: 'Prova iç dış yıkama',
            enabled: true,
            published: true,
            offerings: [
              const Offering(
                category: 'Car',
                price: Lira(45000),
                activeMinutes: 2,
                employees: 1,
              ),
            ],
          ),
        ),
      );
      final requirement = ok(
        await scheduling.saveRequirement(
          business.businessId,
          service.id,
          'Car',
          RequirementInput(area.id, true),
        ),
      );
      ok(
        await workApi.saveStagePlan(
          business.businessId,
          service.id,
          'Car',
          requirement.version,
          [
            ServiceStagePlan('Dış yıkama', 1, area.id, 1),
            ServiceStagePlan('İç temizlik', 1, secondArea.id, 1),
          ],
        ),
      );
      final vehicleApi = ApiCustomerVehicleService(
        apiClient: customer.apiClient,
        session: customer,
      );
      final vehicle = ok(
        await vehicleApi.saveVehicle(
          VehicleDraft({
            'plate': '34 P0 15',
            'brand': 'Prova',
            'model': 'Araç',
            'category': 'Car',
          }),
        ),
      );
      debugPrint(
        'LIVE: actual accounts, published service, ordered resources and owned vehicle configured.',
      );
      await loginThroughUi(t, customer, customerEmail, password);
      await capture(t, 'customer-authenticated');
      await t.pumpWidget(app(customer));
      await settleApi(t);
      await click(t, 'Randevularım ve işletmeler');
      await click(t, businessName);
      await click(t, '34 P0 15 • Otomobil');
      await click(t, 'Prova iç dış yıkama');
      expect(find.textContaining('450,00 TL'), findsWidgets);
      // Align the configured opening minute so the UI's 15-minute grid offers a near-future slot.
      final local = BusinessClock('Europe/Istanbul')
          .local(DateTime.now().toUtc());
      final opening = local.hour * 60 + local.minute + 1;
      expect(opening, lessThan(1430));
      settings = ok(
        await settingsApi.save(
          settings.change(
            hours: [
              for (var day = 1; day <= 7; day++)
                OpeningDay(day, false, opening, 1440),
            ],
          ),
        ),
      );
      await click(t, 'Uygun saatleri göster');
      final customerApi = ApiCustomerBookingService(
        apiClient: customer.apiClient,
        session: customer,
      );
      final date = DateTime(local.year, local.month, local.day);
      final quote = ok(
        await customerApi.slots(
          business.businessId,
          service.id,
          vehicle.id,
          date,
          1,
        ),
      );
      expect(quote.items, isNotEmpty);
      await click(t, quote.items.first.label);
      expect(find.text('Randevuyu onayla'), findsOneWidget);
      await click(t, 'Onayla');
      expect(find.text('Randevunuz onaylandı.'), findsOneWidget);
      await capture(t, 'customer-confirmed');
      final booking = ok(await customerApi.mine('upcoming', 1)).single;
      expect(
        booking.start.difference(DateTime.now().toUtc()).inSeconds,
        lessThan(70),
      );
      final ownerAppointment = ok(
        await scheduling.detail(business.businessId, booking.id),
      );
      expect(ownerAppointment.source, 'Customer');
      expect(ownerAppointment.localCustomerId, isNull);
      expect(ownerAppointment.stages.length, 2);
      final next = ok(
        await customerApi.book(
          CustomerAttempt(business.businessId, {
            'clientRequestId': workRequestId(),
            'ownedVehicleId': vehicle.id,
            'serviceId': service.id,
            'expectedServiceVersion': quote.serviceVersion,
            'expectedVehicleVersion': quote.vehicleVersion,
            'startsAtUtc': booking.start
                .add(const Duration(minutes: 5))
                .toIso8601String(),
          }),
        ),
      );
      // A contradictory hours edit must not invalidate either confirmed booking.
      final rejected = await settingsApi.save(
        settings.change(
          hours: [
            for (var day = 1; day <= 7; day++)
              OpeningDay(day, true, null, null),
          ],
        ),
      );
      expect(rejected, isA<AuthFailure<BusinessSettings>>());
      expect(
        ok(await scheduling.detail(business.businessId, booking.id))
            .startsAtUtc,
        booking.start,
      );
      final order = ok(
        await workApi.create(business.businessId, ownerAppointment, [
          (name: 'Dış yıkama', minutes: 1),
          (name: 'İç temizlik', minutes: 1),
        ], workRequestId()),
      );
      await loginThroughUi(t, owner, ownerEmail, password);
      await settleApi(t);
      await click(t, 'Planlama ve randevular');
      expect(find.text('34 P0 15'), findsWidgets);
      await capture(t, 'owner-calendar');
      // WidgetTester's pageBack searches the English tooltip, unlike this Turkish UI.
      await t.tap(find.byTooltip('Geri'));
      await settleApi(t);
      await click(t, 'İş emirleri');
      expect(find.textContaining('34 P0 15'), findsWidgets);
      await capture(t, 'owner-assigned-order');
      final wait = booking.start.difference(DateTime.now().toUtc());
      if (wait > Duration.zero) {
        debugPrint('LIVE: waiting for the real planned start.');
        await t.runAsync(
          () => Future<void>.delayed(wait + const Duration(seconds: 1)),
        );
      }
      final employeeApi = ApiWorkOrderService(
        apiClient: employee.apiClient,
        session: employee,
      );
      await loginThroughUi(t, employee, employeeEmail, password);
      await click(t, '$businessName · Çalışan');
      await capture(t, 'employee-authenticated');
      await click(t, 'Atanan işlerim');
      expect(find.textContaining('34 P0 15'), findsWidgets);
      await capture(t, 'employee-assigned-list');
      Widget detail(bool ownerMode) => MaterialApp(
        debugShowCheckedModeBanner: false,
        home: WorkOrderDetailScreen(
          service: ownerMode ? workApi : employeeApi,
          business: business.businessId,
          id: order.id,
          owner: ownerMode,
          isCurrent: () => true,
          onAuthorizationFailure: (_) async {},
        ),
      );
      await t.pumpWidget(detail(false));
      await settleApi(t);
      await click(t, 'Başlat');
      await click(t, 'Onayla');
      expect(find.text('Aşamayı tamamla'), findsOneWidget);
      expect(find.textContaining('kaldı'), findsWidgets);
      await capture(t, 'employee-countdown');
      debugPrint('LIVE_BACKGROUND: employee-countdown');
      await t.runAsync(() => Future<void>.delayed(const Duration(seconds: 6)));
      await settleApi(t);
      expect(find.text('Aşamayı tamamla'), findsOneWidget);
      expect(find.textContaining('kaldı'), findsWidgets);
      await capture(t, 'employee-resumed-countdown');
      await t.pumpWidget(const SizedBox.shrink());
      await t.pumpWidget(detail(false));
      await settleApi(t);
      expect(find.text('Aşamayı tamamla'), findsOneWidget);
      debugPrint(
        'LIVE: real employee countdown running; waiting for overdue without automatic completion.',
      );
      await t.runAsync(() => Future<void>.delayed(const Duration(seconds: 62)));
      await settleApi(t);
      expect(find.textContaining('gecikti'), findsWidgets);
      await capture(t, 'employee-overdue');
      expect(find.text('Aşamayı tamamla'), findsOneWidget);
      await t.pumpWidget(detail(true));
      await settleApi(t);
      expect(
        find.textContaining('otomatik kaydırma yapılmadı'),
        findsOneWidget,
      );
      await capture(t, 'owner-warning');
      expect(ok(await customerApi.detail(next.id)).start, next.start);
      await t.pumpWidget(detail(false));
      await settleApi(t);
      await click(t, 'Aşamayı tamamla');
      await click(t, 'Onayla');
      await click(t, 'Başlat');
      await click(t, 'Onayla');
      await click(t, 'Aşamayı tamamla');
      await click(t, 'Onayla');
      expect(find.text('Tamamlanma sunucuya kaydedildi.'), findsNWidgets(2));
      final completed = ok(
        await employeeApi.detail(business.businessId, order.id, false),
      );
      expect(completed.status, 'Completed');
      expect(
        completed.stages.every((stage) => stage.status == 'Completed'),
        isTrue,
      );
      await capture(t, 'employee-completed');
      final finance = ApiFinanceService(
        apiClient: owner.apiClient,
        session: owner,
      );
      await t.pumpWidget(app(owner));
      await settleApi(t);
      await click(t, 'Finans yönetimi');
      await click(t, 'Ödemeler');
      expect(find.textContaining('450,00 TL'), findsWidgets);
      await click(t, 'Ödeme kaydet');
      await text(t, 'Tutar (TRY)', '150,00');
      await click(t, 'Kaydı onayla');
      await click(t, 'Onayla');
      expect(find.text('Finans kaydı sunucuya kaydedildi.'), findsOneWidget);
      await click(t, 'Özet');
      await click(t, 'Gider ekle');
      await text(t, 'Tutar (TRY)', '100,00');
      await text(t, 'Kategori', 'Temizlik malzemesi');
      await text(t, 'Belge / referans (isteğe bağlı)', 'Prova referansı');
      await click(t, 'Kaydı onayla');
      await click(t, 'Onayla');
      await click(t, 'Özet');
      await capture(t, 'finance-report');
      final unpaid = find.text('300,00 TL');
      await t.scrollUntilVisible(
        unpaid,
        250,
        scrollable: find.byType(Scrollable).first,
      );
      await t.ensureVisible(unpaid);
      await t.pumpAndSettle();
      expect(unpaid, findsOneWidget);
      await capture(t, 'finance-unpaid-balance');
      final report = ok(await finance.report(business.businessId));
      expect(report.totals['earnedRevenue']!.wire, '450.00');
      expect(report.totals['collectedPayments']!.wire, '150.00');
      expect(report.totals['expenses']!.wire, '100.00');
      expect(report.totals['cashOperatingBalance']!.wire, '50.00');
      expect(report.totals['unpaidBalance']!.wire, '300.00');
      expect(ok(await customerApi.detail(next.id)).start, next.start);
      await t.pumpWidget(app(customer));
      await settleApi(t);
      await click(t, 'Randevularım ve işletmeler');
      await click(t, 'Randevularım');
      await click(t, 'Geçmiş randevular');
      expect(find.textContaining('Tamamlandı'), findsWidgets);
      await capture(t, 'customer-completed-history');
      expect(t.takeException(), isNull);
      debugPrint(
        'LIVE PASSED: customer → owner calendar → ordered employee countdown/overdue/completion → partial payment + expense → exact finance → own history. Existing demo untouched.',
      );
      final saved = ApiAuthService(
        baseUrl: Uri.parse(base),
        store: secureStore,
      );
      ok(
        await saved.login(LoginRequest(email: ownerEmail, password: password)),
      );
      await fixture.writeAsString(
        jsonEncode({
          'api': base,
          'business': business.businessId,
          'businessName': businessName,
          'ownerEmail': ownerEmail,
          'customerEmail': customerEmail,
          'employeeEmail': employeeEmail,
          'password': password,
          'completedOrder': order.id,
          'completedAppointment': booking.id,
          'futureAppointment': next.id,
        }),
      );
      await production.main();
      await settleApi(t);
      expect(find.text('İşletme sahibi'), findsOneWidget);
      await click(t, 'Finans yönetimi');
      await capture(t, 'p0-production-owner-finance');
      expect(await const SecureTokenStore().read(), originalSession);
      expect(
        await SecureTokenStore.isolated(existingScope).read(),
        existingSession,
      );
      debugPrint(
        'P0_FIXTURE_SAVED: synthetic credentials remain in app-private storage only.',
      );
      await owner.logout();
      await customer.logout();
      await employee.logout();
    },
    timeout: const Timeout(Duration(minutes: 12)),
  );
}
