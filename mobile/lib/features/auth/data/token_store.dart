import 'package:flutter_secure_storage/flutter_secure_storage.dart';

abstract interface class TokenStore {
  Future<String?> read();
  Future<void> write(String value);
  Future<void> clear();
}

/// One secure value keeps both rotated credentials together.
class SecureTokenStore implements TokenStore {
  const SecureTokenStore() : scope = null;

  /// Explicit QA storage is separate from the existing demonstration session.
  const SecureTokenStore.isolated(String namespace) : scope = namespace;
  final String? scope;
  String get _key {
    if (scope == null) return 'washflow.auth.session.v1';
    if (!RegExp(r'^[a-zA-Z0-9_-]{1,80}$').hasMatch(scope!)) {
      throw ArgumentError('Invalid isolated session scope.');
    }
    return 'washflow.qa.auth.session.v1.$scope';
  }

  static const _storage = FlutterSecureStorage(
    iOptions: IOSOptions(
      accessibility: KeychainAccessibility.unlocked_this_device,
    ),
  );
  @override
  Future<String?> read() => _storage.read(key: _key);
  @override
  Future<void> write(String value) => _storage.write(key: _key, value: value);
  @override
  Future<void> clear() => _storage.delete(key: _key);
}
