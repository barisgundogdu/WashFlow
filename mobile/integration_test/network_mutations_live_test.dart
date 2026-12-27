import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:integration_test/integration_test.dart';
import 'package:washflow/features/auth/data/api_auth_service.dart';
import 'package:washflow/features/auth/data/token_store.dart';
import 'package:washflow/features/auth/domain/auth_service.dart';
import 'package:washflow/features/business_settings/data/api_business_settings_service.dart';
import 'package:washflow/features/business_settings/domain/business_settings.dart';
import 'package:washflow/features/customer_booking/customer_booking.dart';
import 'package:washflow/features/customer_vehicles/data/api_customer_vehicle_service.dart';
import 'package:washflow/features/customer_vehicles/domain/customer_vehicles.dart';
import 'package:washflow/features/finance/finance.dart';
import 'package:washflow/features/scheduling/data/api_scheduling_service.dart';
import 'package:washflow/features/scheduling/domain/scheduling.dart';
import 'package:washflow/features/service_catalog/data/api_catalog_service.dart';
import 'package:washflow/features/service_catalog/domain/service_catalog.dart';

import 'final_sprint_live_test.dart' as live;
import 'session_reliability_live_test.dart' as reliability;

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets(
    'real lost booking and finance responses keep safe explicit idempotent retries',
    (t) async {
      const base = String.fromEnvironment('FINAL_SPRINT_API_URL');
      const scope = String.fromEnvironment('RELIABILITY_SCOPE');
      expect(base, 'http://127.0.0.1:5200');
      expect(scope.startsWith('rel_20261201_'), isTrue);
      await reliability.fault('normal');
      final fixture = jsonDecode(
        (await SecureTokenStore.isolated('${scope}_fixture').read())!,
      ) as Map;
      final business = fixture['business'] as String;
      final owner = ApiAuthService(
        baseUrl: Uri.parse(base),
        store: live.MemorySession(),
      );
      final customer = ApiAuthService(
        baseUrl: Uri.parse(base),
        store: SecureTokenStore.isolated('${scope}_mutations'),
      );
      live.ok(
        await owner.login(
          LoginRequest(
            email: fixture['ownerEmail'] as String,
            password: fixture['password'] as String,
          ),
        ),
      );
      live.ok(
        await customer.login(
          LoginRequest(
            email: fixture['employeeEmail'] as String,
            password: fixture['password'] as String,
          ),
        ),
      );
      final settingsApi = ApiBusinessSettingsService(
        apiClient: owner.apiClient,
        session: owner,
      );
      final settings = live.ok(await settingsApi.read(business));
      live.ok(
        await settingsApi.save(
          settings.change(
            fields: {...settings.fields, 'timeZoneId': 'Europe/Istanbul'},
            hours: [for (var d = 1; d <= 7; d++) OpeningDay(d, false, 0, 1440)],
          ),
        ),
      );
      final scheduling = ApiSchedulingService(
        apiClient: owner.apiClient,
        session: owner,
      );
      final areas = live.ok(await scheduling.areas(business));
      final area = areas.isNotEmpty ? areas.single : live.ok(
        await scheduling.saveArea(business, const WorkAreaInput('QA-R alan', 1)),
      );
      final employee = live.ok(await scheduling.employees(business)).single;
      final clock = DateTime.now().toUtc();
      final now = DateTime.utc(clock.year, clock.month, clock.day, clock.hour, clock.minute);
      live.ok(
        await scheduling.saveAvailability(
          business,
          employee.membershipId,
          AvailabilityInput(
            now.subtract(const Duration(days: 1)),
            now.add(const Duration(days: 2)),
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
            name: 'QA-R güvenli rezervasyon',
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
      final vehicles = ApiCustomerVehicleService(
        apiClient: customer.apiClient,
        session: customer,
      );
      final vehicle = live.ok(
        await vehicles.saveVehicle(
          VehicleDraft({
            'plate': '34 QA R27',
            'brand': 'QA-R',
            'model': 'Ağ',
            'category': 'Car',
          }),
        ),
      );
      final bookingApi = ApiCustomerBookingService(
        apiClient: customer.apiClient,
        session: customer,
      );
      await t.pumpWidget(live.app(customer));
      await live.settleApi(t);
      await live.click(t, 'Müşteri');
      await live.click(t, 'Randevularım ve işletmeler');
      await live.click(t, fixture['businessName'] as String);
      await live.click(t, '34 QA R27 • Otomobil');
      await live.click(t, 'QA-R güvenli rezervasyon • 450,00 TL');
      await live.click(t, 'Uygun saatleri göster');
      final local = BusinessClock('Europe/Istanbul')
          .local(DateTime.now().toUtc());
      final slots = live.ok(
        await bookingApi.slots(
          business,
          service.id,
          vehicle.id,
          DateTime(local.year, local.month, local.day),
          1,
        ),
      );
      expect(slots.items, isNotEmpty);
      await live.click(t, slots.items.first.label);
      await reliability.fault(
        'drop_after',
        path: '/api/v1/customer/businesses/$business/appointments',
      );
      await live.click(t, 'Onayla');
      expect(find.text('Randevunuz onaylandı.'), findsNothing);
      expect(find.text('Kaydedilmiş isteği kontrol et'), findsOneWidget);
      final dropped = jsonDecode(
        (await http.get(Uri.parse('$base/__qa/control'))).body,
      ) as Map;
      expect(dropped['hits'], 1);
      expect(dropped['forwarded'], 1);
      final committed = live.ok(await bookingApi.mine('all', 1)).single;
      await live.capture(t, 'lost-booking-response-pending');
      await reliability.fault('normal');
      await live.click(t, 'Kaydedilmiş isteği kontrol et');
      expect(find.text('Randevunuz onaylandı.'), findsOneWidget);
      final after = live.ok(await bookingApi.mine('all', 1)).single;
      expect(after.id, committed.id);
      expect(after.start, committed.start);
      await live.capture(t, 'booking-recovered-same-reservation');

      await t.pumpWidget(const SizedBox.shrink());
      await t.pumpWidget(live.app(owner));
      await live.settleApi(t);
      await live.click(t, 'Finans yönetimi');
      await live.click(t, 'Gider ekle');
      await live.text(t, 'Tutar (TRY)', '1,25');
      await live.text(t, 'Kategori', 'QA-R ağ kurtarma');
      await live.click(t, 'Kaydı onayla');
      await reliability.fault(
        'drop_after',
        path: '/api/v1/businesses/$business/finance/entries/expenses',
      );
      await live.click(t, 'Onayla');
      expect(find.text('Finans kaydı sunucuya kaydedildi.'), findsNothing);
      expect(
        find.text('Kaydedilmiş finans isteğini kontrol et'),
        findsOneWidget,
      );
      final finance = ApiFinanceService(
        apiClient: owner.apiClient,
        session: owner,
      );
      final entry = live
          .ok(await finance.entries(business, 'expenses', 1))
          .single;
      await live.capture(t, 'lost-finance-response-pending');
      await reliability.fault('normal');
      // Reconstruct the actual screen; its pending request is read from iOS secure storage.
      await t.pumpWidget(const SizedBox.shrink());
      await t.pumpWidget(live.app(owner));
      await live.settleApi(t);
      await live.click(t, 'Finans yönetimi');
      await live.click(t, 'Kaydedilmiş finans isteğini kontrol et');
      expect(find.text('Finans kaydı sunucuya kaydedildi.'), findsOneWidget);
      final retry = live
          .ok(await finance.entries(business, 'expenses', 1))
          .single;
      expect(retry.id, entry.id);
      expect(retry.amount.wire, '1.25');
      expect(
        live.ok(await finance.report(business)).totals['expenses']!.wire,
        '1.25',
      );
      await live.capture(t, 'finance-recovered-one-entry');
      live.ok(await owner.logout());
      live.ok(await customer.logout());
      await t.pumpWidget(const SizedBox.shrink());
      expect(t.takeException(), isNull);
      debugPrint(
        'RELIABILITY: committed responses lost over real sockets; explicit booking/finance retries persisted exactly once.',
      );
    },
    timeout: const Timeout(Duration(minutes: 6)),
  );
}
