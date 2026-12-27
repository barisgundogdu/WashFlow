import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:washflow/features/auth/data/token_store.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  test('QA sessions cannot read or clear the original demo session', () async {
    FlutterSecureStorage.setMockInitialValues({
      'washflow.auth.session.v1': 'original-session',
    });
    const qa = SecureTokenStore.isolated('qa_reliability');
    expect(await qa.read(), isNull);
    await qa.write('qa-session');
    expect(
      await const SecureTokenStore.isolated('qa_reliability').read(),
      'qa-session',
    );
    expect(await const SecureTokenStore.isolated('other').read(), isNull);
    await qa.clear();
    expect(await const SecureTokenStore().read(), 'original-session');
  });
  test('invalid QA namespace fails before touching any storage', () async {
    FlutterSecureStorage.setMockInitialValues({
      'washflow.auth.session.v1': 'keep',
    });
    expect(
      () => const SecureTokenStore.isolated('../bad').read(),
      throwsArgumentError,
    );
    expect(await const SecureTokenStore().read(), 'keep');
  });
  test(
    'secure adapter writes, reads across instances and deletes only its key',
    () async {
      FlutterSecureStorage.setMockInitialValues({'unrelated': 'keep'});
      const first = SecureTokenStore();
      expect(await first.read(), isNull);
      await first.write('session-json');
      const restarted = SecureTokenStore();
      expect(await restarted.read(), 'session-json');
      await restarted.clear();
      expect(await first.read(), isNull);
      expect(await const FlutterSecureStorage().read(key: 'unrelated'), 'keep');
    },
  );
}
