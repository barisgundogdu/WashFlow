import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:washflow/features/auth/domain/auth_submission.dart';
import 'package:washflow/features/auth/domain/new_password_policy.dart';
import 'package:washflow/features/auth/presentation/auth_form_screen.dart';

class RecordingSubmission implements AuthSubmission {
  final List<AuthFormInput> inputs = [];
  @override
  Future<void> submit(AuthFormInput input) async => inputs.add(input);
}

void main() {
  for (final length in [1, 11, 12, 13, 1024, 1025]) {
    test('new password boundary $length', () {
      expect(
        NewPasswordPolicy.isValid('x' * length),
        length >= 12 && length <= 1024,
      );
    });
  }
  test('whitespace alone is not a new password', () {
    expect(NewPasswordPolicy.isValid(' ' * 12), isFalse);
  });
  for (final kind in [
    AuthFormKind.customerRegistration,
    AuthFormKind.businessRegistration,
    AuthFormKind.login,
  ]) {
    testWidgets(
      '$kind preserves login compatibility and validates new password boundaries',
      (t) async {
        final submission = RecordingSubmission();
        await t.pumpWidget(
          MaterialApp(
            home: AuthFormScreen(
              kind: kind,
              submission: submission,
              onSuccess: (_) {},
            ),
          ),
        );
        await t.enterText(
          find.byKey(const ValueKey('email')),
          'qa@example.test',
        );
        if (kind != AuthFormKind.login) {
          await t.enterText(find.byKey(const ValueKey('fullName')), 'QA kişi');
          if (kind == AuthFormKind.businessRegistration) {
            await t.enterText(
              find.byKey(const ValueKey('businessName')),
              'QA işletme',
            );
          }
        }
        for (final length in [11, 12]) {
          final password = 'x' * length;
          await t.enterText(find.byKey(const ValueKey('password')), password);
          if (kind != AuthFormKind.login) {
            await t.enterText(
              find.byKey(const ValueKey('confirmation')),
              password,
            );
          }
          final button = find.byKey(const ValueKey('submit'));
          await t.ensureVisible(button);
          await t.tap(button);
          await t.pumpAndSettle();
          expect(
            submission.inputs.length,
            kind == AuthFormKind.login ? length - 10 : length - 11,
          );
        }
        expect(t.takeException(), isNull);
      },
    );
  }
}
