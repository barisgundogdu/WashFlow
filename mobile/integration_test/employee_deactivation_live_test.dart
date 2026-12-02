// ignore_for_file: avoid_print

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:integration_test/integration_test.dart';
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

import 'final_sprint_live_test.dart' as live;

import 'package:washflow/app/app.dart';
import 'package:washflow/app/routing/app_router.dart';
import 'package:washflow/features/auth/data/api_context_service.dart';
import 'package:washflow/features/invitations/data/api_owner_invitation_service.dart';
import 'package:washflow/features/invitations/data/api_invitation_redemption_service.dart';
import 'package:washflow/features/employees/employees.dart';
import 'package:washflow/features/work_orders/work_order_screen.dart'
    show workRequestId;

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets(
    'owner safely resolves an assignment before isolated employee deactivation',
    (t) async {
      const base = String.fromEnvironment('FINAL_SPRINT_API_URL');
      expect(base, 'http://127.0.0.1:5201');
      final owner = live.actor(), customer = live.actor();
      final suffix = DateTime.now().microsecondsSinceEpoch.toString();
      final password = 'Ephemeral-${workRequestId()}-A1!';
      final ownerEmail = 'owner-d-$suffix@example.test',
          employeeEmail = 'employee-d-$suffix@example.test';
      live.ok(
        await owner.registerBusiness(
          BusinessRegistrationRequest(
            businessName: 'QA-D $suffix',
            ownerFullName: 'QA-D sahibi',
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
        await customer.registerCustomer(
          CustomerRegistrationRequest(
            fullName: 'QA-D çalışanı',
            email: employeeEmail,
            password: password,
          ),
        ),
      );
      live.ok(
        await customer.verifyEmail(
          await live.mail(employeeEmail, 'verification'),
        ),
      );
      live.ok(
        await customer.login(
          LoginRequest(email: employeeEmail, password: password),
        ),
      );
      final contexts = live.ok(
        await ApiContextService(
          apiClient: owner.apiClient,
          session: owner,
        ).getContexts(),
      );
      final business = contexts.businessContexts.single.businessId;
      live.ok(
        await ApiOwnerInvitationService(
          apiClient: owner.apiClient,
          session: owner,
        ).create(business, employeeEmail),
      );
      live.ok(
        await ApiInvitationRedemptionService(
          apiClient: customer.apiClient,
          session: customer,
        ).accept(await live.mail(employeeEmail, 'invitation')),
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
      final area = areas.isNotEmpty
          ? areas.single
          : live.ok(
              await scheduling.saveArea(
                business,
                const WorkAreaInput('QA-D alan', 1),
              ),
            );
      final employee = live.ok(await scheduling.employees(business)).single;
      final clock = DateTime.now().toUtc();
      final now = DateTime.utc(
        clock.year,
        clock.month,
        clock.day,
        clock.hour,
        clock.minute,
      );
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
            name: 'QA-D güvenli rezervasyon',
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
            'plate': '34 QA D28',
            'brand': 'QA-D',
            'model': 'Ağ',
            'category': 'Car',
          }),
        ),
      );
      final bookingApi = ApiCustomerBookingService(
        apiClient: customer.apiClient,
        session: customer,
      );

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
      final slot = slots.items.first;
      final quote = slots;
      final booking = live.ok(
        await bookingApi.book(
          CustomerAttempt(business, {
            'clientRequestId': workRequestId(),
            'ownedVehicleId': vehicle.id,
            'serviceId': service.id,
            'expectedServiceVersion': quote.serviceVersion,
            'expectedVehicleVersion': quote.vehicleVersion,
            'startsAtUtc': slot.start.toIso8601String(),
          }),
        ),
      );
      final employees = ApiEmployeeService(
        apiClient: owner.apiClient,
        session: owner,
      );
      await t.pumpWidget(
        WashFlowApp(
          authService: owner,
          contextService: ApiContextService(
            apiClient: owner.apiClient,
            session: owner,
          ),
          employeeService: employees,
          initialRoute: AppRouter.session,
        ),
      );
      await live.settleApi(t);
      await live.click(t, 'Çalışan yönetimi');
      await t.tap(find.byTooltip('Devre dışı bırak'));
      await t.pumpAndSettle();
      await live.click(t, 'Onayla');
      await live.settleApi(t);
      expect(
        find.textContaining('Hiçbir randevu değiştirilmedi.'),
        findsOneWidget,
      );
      expect(find.text('Aktif'), findsOneWidget);
      final unchanged = live.ok(await bookingApi.detail(booking.id));
      expect(unchanged.status, 'Confirmed');
      expect(unchanged.start, booking.start);
      await live.capture(t, 'employee-deactivation-conflict');
      final appointment = live.ok(
        await scheduling.detail(business, booking.id),
      );
      live.ok(
        await scheduling.cancel(business, appointment),
      ); // Explicit owner action for this identified QA booking only.
      await live.click(t, 'Yenile');
      await live.settleApi(t);
      await t.tap(find.byTooltip('Devre dışı bırak'));
      await t.pumpAndSettle();
      await live.click(t, 'Onayla');
      await live.settleApi(t);
      expect(find.text('Devre dışı'), findsOneWidget);
      expect(live.ok(await scheduling.employees(business)), isEmpty);
      final token = live.ok(await customer.accessToken());
      final denied = await http.get(
        Uri.parse('$base/api/v1/businesses/$business/employee/work-orders/'),
        headers: {'Authorization': 'Bearer $token'},
      );
      expect(denied.statusCode, 403);
      final customerAccess = await http.get(
        Uri.parse('$base/api/v1/me/vehicles/'),
        headers: {'Authorization': 'Bearer $token'},
      );
      expect(customerAccess.statusCode, 200);
      final resolved = live.ok(await bookingApi.detail(booking.id));
      expect(resolved.status, 'Cancelled');
      expect(resolved.start, booking.start);
      await live.capture(t, 'employee-deactivated-history-preserved');
      print(
        'LIVE_EMPLOYEE_VERIFIED: business=$business appointment=${booking.id} originalDatabaseAccess=false',
      );
      await t.pumpWidget(const SizedBox.shrink());
      live.ok(await owner.logout());
      live.ok(await customer.logout());
    },
  );
}
