import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:washflow/main.dart' as production;
import 'package:washflow/features/auth/data/api_auth_service.dart';
import 'package:washflow/features/auth/data/token_store.dart';
import 'package:washflow/features/auth/domain/auth_service.dart';
import 'package:washflow/features/business_settings/data/api_business_settings_service.dart';
import 'package:washflow/features/business_settings/domain/business_settings.dart';
import 'package:washflow/features/customer_booking/customer_booking.dart';
import 'package:washflow/features/customer_vehicles/data/api_customer_vehicle_service.dart';
import 'package:washflow/features/customer_vehicles/domain/customer_vehicles.dart';
import 'package:washflow/features/scheduling/data/api_scheduling_service.dart';
import 'package:washflow/features/scheduling/domain/scheduling.dart';
import 'package:washflow/features/service_catalog/data/api_catalog_service.dart';
import 'package:washflow/features/service_catalog/domain/service_catalog.dart';
import 'package:washflow/features/work_orders/work_orders.dart';
import 'package:washflow/features/work_orders/work_order_screen.dart'
    show workRequestId;

import 'final_sprint_live_test.dart' as live;

Future<void> login(WidgetTester t, String email, String password) async {
  await live.click(t, 'Giriş yap');
  await t.enterText(find.byKey(const ValueKey('email')), email);
  await t.enterText(find.byKey(const ValueKey('password')), password);
  await t.ensureVisible(find.byKey(const ValueKey('submit')));
  await t.tap(find.byKey(const ValueKey('submit')));
  await live.settleApi(t);
  expect(find.byKey(const ValueKey('password')), findsNothing);
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('production entrypoint isolated launcher presentation smoke', (
    t,
  ) async {
    const url = String.fromEnvironment('API_BASE_URL');
    const scope = String.fromEnvironment('WASHFLOW_QA_SESSION_SCOPE');
    const phase = String.fromEnvironment('LAUNCHER_SMOKE_PHASE');
    expect(url, 'http://127.0.0.1:5080');
    expect(scope.startsWith('launcher_'), isTrue);
    expect(['flow', 'reopen'], contains(phase));
    final original = await const SecureTokenStore().read();
    final store = SecureTokenStore.isolated(scope);
    final file = File(
      '${Directory.systemTemp.path}/washflow-launcher-presentation-fixture.json',
    );
    debugPrint('LAUNCHER_SMOKE_FIXTURE_REQUEST');
    final fixture = await t.runAsync(() async {
      for (var i = 0; i < 100 && !await file.exists(); i++) {
        await Future<void>.delayed(const Duration(milliseconds: 200));
      }
      return jsonDecode(await file.readAsString()) as Map<String, dynamic>;
    });
    final f = fixture!;
    expect(f['api'], url);
    expect((f['businessName'] as String).startsWith('QA SUNUM '), isTrue);
    final business = f['business'] as String;
    final password = f['password'] as String;
    final ownerEmail = f['ownerEmail'] as String;
    final workerEmail = f['workerEmail'] as String;
    const plate = '34 SUNUM 27';
    if (phase == 'flow') {
      const prepared = bool.fromEnvironment('LAUNCHER_SMOKE_PREPARED');
      if (!prepared) {
        expect(
          await store.read(),
          isNull,
          reason: 'Use a fresh QA presentation scope; never clear an existing session.',
        );
        final owner = ApiAuthService(
          baseUrl: Uri.parse(url),
          store: live.MemorySession(),
        );
        final worker = ApiAuthService(
          baseUrl: Uri.parse(url),
          store: live.MemorySession(),
        );
        live.ok(
          await owner.login(
            LoginRequest(email: ownerEmail, password: password),
          ),
        );
        live.ok(
          await worker.login(
            LoginRequest(email: workerEmail, password: password),
          ),
        );
        final settings = ApiBusinessSettingsService(
          apiClient: owner.apiClient,
          session: owner,
        );
        final current = live.ok(await settings.read(business));
        live.ok(
          await settings.save(
            current.change(
              fields: {
                ...current.fields,
                'timeZoneId': 'Europe/Istanbul',
                'city': 'İstanbul',
              },
              hours: [
                for (var d = 1; d <= 7; d++) OpeningDay(d, false, 0, 1440),
              ],
            ),
          ),
        );
        final scheduling = ApiSchedulingService(
          apiClient: owner.apiClient,
          session: owner,
        );
        final area = live.ok(
          await scheduling.saveArea(
            business,
            const WorkAreaInput('Sunum alanı', 1),
          ),
        );
        final employee = live.ok(await scheduling.employees(business)).single;
        final now = DateTime.now().toUtc();
        final today = DateTime.utc(now.year, now.month, now.day);
        live.ok(
          await scheduling.saveAvailability(
            business,
            employee.membershipId,
            AvailabilityInput(
              today.subtract(const Duration(days: 1)),
              today.add(const Duration(days: 3)),
            ),
          ),
        );
        final catalog = ApiCatalogService(
          apiClient: owner.apiClient,
          session: owner,
        );
        final service = live.ok(
          await catalog.save(
            business,
            CatalogDraft(
              name: 'Sunum yıkama',
              enabled: true,
              published: true,
              offerings: [
                const Offering(
                  category: 'Car',
                  price: Lira(45000),
                  activeMinutes: 15,
                  employees: 1,
                ),
              ],
            ),
          ),
        );
        live.ok(
          await scheduling.saveRequirement(
            business,
            service.id,
            'Car',
            RequirementInput(area.id, true),
          ),
        );
        final vehicle = live.ok(
          await ApiCustomerVehicleService(
            apiClient: worker.apiClient,
            session: worker,
          ).saveVehicle(
            VehicleDraft({
              'plate': plate,
              'brand': 'Sunum',
              'model': 'QA',
              'category': 'Car',
            }),
          ),
        );
        final booking = ApiCustomerBookingService(
          apiClient: worker.apiClient,
          session: worker,
        );
        final local = BusinessClock('Europe/Istanbul').local(now);
        final slots = live.ok(
          await booking.slots(
            business,
            service.id,
            vehicle.id,
            DateTime(local.year, local.month, local.day),
            1,
          ),
        );
        expect(slots.items, isNotEmpty);
        final appointment = live.ok(
          await booking.book(
            CustomerAttempt(business, {
              'clientRequestId': workRequestId(),
              'ownedVehicleId': vehicle.id,
              'serviceId': service.id,
              'expectedServiceVersion': slots.serviceVersion,
              'expectedVehicleVersion': slots.vehicleVersion,
              'startsAtUtc': slots.items.first.start.toIso8601String(),
            }),
          ),
        );
        final ownerAppointment = live.ok(
          await scheduling.detail(business, appointment.id),
        );
        live.ok(
          await ApiWorkOrderService(
            apiClient: owner.apiClient,
            session: owner,
          ).create(business, ownerAppointment, [
            (name: 'Sunum aşaması', minutes: 15),
          ], workRequestId()),
        );
        live.ok(await owner.logout());
        live.ok(await worker.logout());
      }
      await production.main();
      await live.settleApi(t);
      if (await store.read() == null) {
        await login(t, ownerEmail, password);
      }
      expect(find.text('İşletme sahibi'), findsOneWidget);
      await live.click(t, 'Planlama ve randevular');
      await live.settleApi(t);
      expect(find.textContaining(plate), findsWidgets);
      await live.capture(t, 'launcher-owner-calendar');
      await t.tap(find.byTooltip('Geri'));
      await live.settleApi(t);
      await live.click(t, 'Finans yönetimi');
      await live.settleApi(t);
      expect(find.text('Tamamlanan hizmet geliri'), findsOneWidget);
      await live.capture(t, 'launcher-owner-finance');
      await t.tap(find.byTooltip('Geri'));
      await live.settleApi(t);
      await live.click(t, 'Çıkış yap');
      await live.settleApi(t);
      // Logout redirects directly to the real login form.
      await t.enterText(find.byKey(const ValueKey('email')), workerEmail);
      await t.enterText(find.byKey(const ValueKey('password')), password);
      await t.ensureVisible(find.byKey(const ValueKey('submit')));
      await t.tap(find.byKey(const ValueKey('submit')));
      await live.settleApi(t);
      await live.click(t, 'Müşteri');
      await live.click(t, 'Randevularım ve işletmeler');
      await live.settleApi(t);
      expect(find.text(f['businessName'] as String), findsWidgets);
      await live.capture(t, 'launcher-customer-booking-access');
      await t.tap(find.byTooltip('Geri'));
      await live.settleApi(t);
      await live.click(t, 'Hesap değiştir');
      await live.click(t, '${f['businessName']} · Çalışan');
      await live.click(t, 'Atanan işlerim');
      await live.settleApi(t);
      expect(find.textContaining(plate), findsWidgets);
      await live.capture(t, 'launcher-employee-context');
      await t.tap(find.byTooltip('Geri'));
      await live.settleApi(t);
      debugPrint('LIVE_BACKGROUND: launcher-smoke');
      await t.runAsync(() => Future<void>.delayed(const Duration(seconds: 6)));
      await live.settleApi(t);
      expect(find.text('Atanan işlerim'), findsOneWidget);
      expect(await store.read(), isNotNull);
    } else {
      final previous = jsonDecode((await store.read())!) as Map;
      await production.main();
      await live.settleApi(t);
      final restored = jsonDecode((await store.read())!) as Map;
      expect(restored['refreshToken'] == previous['refreshToken'], isFalse);
      await live.click(t, '${f['businessName']} · Çalışan');
      expect(find.text('Atanan işlerim'), findsOneWidget);
      await live.capture(t, 'launcher-persisted-role-picker');
      await live.click(t, 'Hesap değiştir');
      await live.click(t, 'Müşteri');
      expect(find.text('Randevularım ve işletmeler'), findsOneWidget);
      await live.click(t, 'Çıkış yap');
      await live.settleApi(t);
      await t.enterText(find.byKey(const ValueKey('email')), ownerEmail);
      await t.enterText(find.byKey(const ValueKey('password')), password);
      await t.ensureVisible(find.byKey(const ValueKey('submit')));
      await t.tap(find.byKey(const ValueKey('submit')));
      await live.settleApi(t);
      expect(find.text('İşletme sahibi'), findsOneWidget);
      await live.capture(t, 'launcher-presentation-owner-ready');
    }
    expect(
      await const SecureTokenStore().read() == original,
      isTrue,
      reason: 'Original demonstration Keychain value remains untouched.',
    );
  });
}
