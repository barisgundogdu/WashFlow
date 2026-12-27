import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:washflow/app/theme/washflow_theme.dart';
import 'package:washflow/features/customer/presentation/customer_home_screen.dart';
import 'package:washflow/features/employee/presentation/employee_home_screen.dart';
import 'package:washflow/features/work_orders/work_order_screen.dart';

import 'work_order_test.dart' as fixtures;

void main() {
  for (final employee in [true, false]) {
    for (final width in [320.0, 390.0, 1024.0]) {
      for (final scale in [1.0, 2.0]) {
        testWidgets(
          '${employee ? "employee" : "customer"} dashboard $width at text scale $scale keeps actions reachable',
          (t) async {
            t.view.physicalSize = Size(width, 640);
            t.view.devicePixelRatio = 1;
            addTearDown(t.view.resetPhysicalSize);
            addTearDown(t.view.resetDevicePixelRatio);
            int primary = 0, logout = 0;
            final accounts = [
              TextButton(
                onPressed: () => logout++,
                child: const Text('Çıkış yap'),
              ),
            ];
            await t.pumpWidget(
              MaterialApp(
                theme: WashFlowTheme.light,
                builder: (context, child) => MediaQuery(
                  data: MediaQuery.of(context)
                      .copyWith(textScaler: TextScaler.linear(scale)),
                  child: child!,
                ),
                home: employee
                    ? EmployeeHomeScreen(
                        businessName: 'İstanbul Uzun İşletme Adı',
                        onWorkOrders: () => primary++,
                        accountActions: accounts,
                      )
                    : CustomerHomeScreen(
                        onBookings: () => primary++,
                        onVehicles: () {},
                        accountActions: accounts,
                      ),
              ),
            );
            final button = find.widgetWithText(
              FilledButton,
              employee ? 'Atanan işlerim' : 'Randevularım ve işletmeler',
            );
            await t.ensureVisible(button);
            expect(t.getSize(button).height, greaterThanOrEqualTo(48));
            await t.tap(button);
            expect(primary, 1);
            await t.ensureVisible(find.text('Çıkış yap'));
            await t.tap(find.text('Çıkış yap'));
            expect(logout, 1);
            expect(t.takeException(), isNull);
          },
        );
      }
    }
  }

  for (final state in [
    'Waiting',
    'Scheduled',
    'InProgress',
    'Paused',
    'Completed',
    'Cancelled',
  ]) {
    testWidgets(
      'employee $state exposes only permitted next stage action on compact large text',
      (t) async {
        t.view.physicalSize = const Size(320, 640);
        t.view.devicePixelRatio = 1;
        addTearDown(t.view.resetPhysicalSize);
        addTearDown(t.view.resetDevicePixelRatio);
        final service = fixtures.FakeWork()
          ..value = fixtures.snapshot(status: state);
        await t.pumpWidget(
          MaterialApp(
            theme: WashFlowTheme.light,
            builder: (context, child) => MediaQuery(
              data: MediaQuery.of(context)
                  .copyWith(textScaler: const TextScaler.linear(2)),
              child: child!,
            ),
            home: WorkOrderDetailScreen(
              service: service,
              business: fixtures.business,
              id: fixtures.orderId,
              owner: false,
              isCurrent: () => true,
              onAuthorizationFailure: (_) async {},
            ),
          ),
        );
        await t.pumpAndSettle();
        final expected = switch (state) {
          'Scheduled' => ['Başlat'],
          'InProgress' => ['Aşamayı tamamla', 'Duraklat'],
          'Paused' => ['Devam et'],
          _ => <String>[],
        };
        for (final label in expected) {
          await t.scrollUntilVisible(
            find.text(label),
            250,
            scrollable: find.byType(Scrollable).first,
          );
          expect(find.text(label), findsOneWidget);
        }
        for (final label in [
          'Başlat',
          'Aşamayı tamamla',
          'Duraklat',
          'Devam et',
        ].where((e) => !expected.contains(e))) {
          expect(find.text(label), findsNothing);
        }
        expect(service.actions, 0);
        expect(t.takeException(), isNull);
        await t.pumpWidget(const SizedBox.shrink());
      },
    );
  }
}
