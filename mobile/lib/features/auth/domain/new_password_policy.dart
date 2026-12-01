/// Applies when choosing a new password, never to an existing account's login.
abstract final class NewPasswordPolicy {
  static const minimumLength = 12;
  static const maximumLength = 1024;
  static const message = 'Şifre en az 12, en fazla 1024 karakter olmalıdır.';

  static bool isValid(String value) =>
      value.trim().isNotEmpty &&
      value.length >= minimumLength &&
      value.length <= maximumLength;
}
