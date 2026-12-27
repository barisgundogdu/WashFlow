namespace WashFlow.Application.Authentication;

/// <summary>Only for newly chosen passwords; never apply the minimum to login.</summary>
public static class NewPasswordPolicy
{
    public const int MinimumLength = 12;
    public const int MaximumLength = 1024;
    public const string Message = "Şifre en az 12, en fazla 1024 karakter olmalıdır.";

    public static bool IsValid(string? password) =>
        !string.IsNullOrWhiteSpace(password) && password.Length is >= MinimumLength and <= MaximumLength;
}
