using WashFlow.Application.Authentication;

namespace WashFlow.UnitTests;

public sealed class NewPasswordValidationTests
{
    [Theory]
    [InlineData(1, false)]
    [InlineData(11, false)]
    [InlineData(12, true)]
    [InlineData(13, true)]
    [InlineData(1024, true)]
    [InlineData(1025, false)]
    public void RegistrationEnforcesApprovedBoundariesForBothRoles(int length, bool valid)
    {
        foreach (var business in new[] { false, true })
        {
            var errors = AuthValidation.Registration(new()
            {
                FullName = "QA müşteri", OwnerFullName = "QA sahip", BusinessName = "QA işletme",
                Email = "qa@example.test", Password = new string('x', length)
            }, business);
            Assert.Equal(valid, !errors.ContainsKey("password"));
        }
    }

    [Theory]
    [InlineData(1)]
    [InlineData(11)]
    public void ExistingShortPasswordLoginValidationRemainsCompatible(int length)
        => Assert.Empty(AuthValidation.Credentials("qa@example.test", new string('x', length)));

    [Fact]
    public void LongWhitespaceIsNotANewPassword()
        => Assert.Contains("password", AuthValidation.Registration(new()
        {
            FullName = "QA müşteri", Email = "qa@example.test", Password = new string(' ', 12)
        }, false));
}
