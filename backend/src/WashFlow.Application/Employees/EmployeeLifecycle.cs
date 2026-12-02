using WashFlow.Application.Scheduling;

namespace WashFlow.Application.Employees;

public sealed record EmployeeMembershipView(Guid MembershipId, Guid BusinessId, string FullName,
    uint Version, DateTimeOffset? RevokedAt, bool Owner);
public sealed record DeactivateEmployeeInput(uint Version);
public sealed class EmployeeLifecycleFault(int status, string code, string message,
    Guid[]? appointments = null, Guid[]? workOrders = null) : Exception(message)
{
    public int Status { get; } = status;
    public string Code { get; } = code;
    public Guid[] Appointments { get; } = appointments ?? [];
    public Guid[] WorkOrders { get; } = workOrders ?? [];
}
public interface IEmployeeLifecycleService
{
    Task<IReadOnlyList<EmployeeMembershipView>> List(SchedulingActor actor, Guid business, int page = 1, CancellationToken ct = default);
    Task<EmployeeMembershipView> Deactivate(SchedulingActor actor, Guid business, Guid membership, DeactivateEmployeeInput input, CancellationToken ct = default);
}
