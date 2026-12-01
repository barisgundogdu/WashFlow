using System.Security.Claims;
using WashFlow.Application.Employees;
using WashFlow.Application.Scheduling;

namespace WashFlow.Api.Features.Employees;

public static class EmployeeLifecycleEndpoints
{
    public static void MapEmployeeLifecycleEndpoints(this WebApplication app)
    {
        static SchedulingActor Actor(ClaimsPrincipal principal) => Guid.TryParse(principal.FindFirstValue("sub"), out var user) && user != Guid.Empty && Guid.TryParse(principal.FindFirstValue("sid"), out var session) && session != Guid.Empty
            ? new(user, session) : throw new EmployeeLifecycleFault(401, "unauthorized", "Oturum geçersiz.");
        static async Task<IResult> Result(Func<Task<object>> action)
        {
            try { return Results.Ok(await action()); }
            catch (EmployeeLifecycleFault error)
            {
                return Results.Problem(statusCode: error.Status, detail: error.Message, extensions: new Dictionary<string, object?>
                {
                    ["code"] = error.Code, ["appointmentIds"] = error.Appointments, ["workOrderIds"] = error.WorkOrders,
                    ["message"] = error.Code switch
                    {
                        "employeeHasAssignments" => "Çalışanın onaylı atamaları veya tamamlanmamış iş emirleri var. Önce bunları çözün; hiçbir randevu otomatik değiştirilmedi.",
                        "ownerMembershipProtected" => "İşletme sahibi üyeliği devre dışı bırakılamaz.",
                        "employeeVersionConflict" => "Çalışan kaydı değişti. Listeyi yenileyin.",
                        _ => null
                    }
                });
            }
        }
        var root = app.MapGroup("/api/v1/businesses/{businessId:guid}/employees").RequireAuthorization().RequireRateLimiting("authentication");
        root.AddEndpointFilter(async (context, next) => { context.HttpContext.Response.Headers.CacheControl = "no-store"; return await next(context); });
        root.MapGet("/management", (Guid businessId, ClaimsPrincipal actor, IEmployeeLifecycleService service, int? page, CancellationToken ct) =>
            Result(async () => await service.List(Actor(actor), businessId, page ?? 1, ct)));
        root.MapPost("/{membershipId:guid}/deactivate", (Guid businessId, Guid membershipId, DeactivateEmployeeInput? input, ClaimsPrincipal actor, IEmployeeLifecycleService service, CancellationToken ct) =>
            input == null ? Task.FromResult<IResult>(Results.ValidationProblem(new Dictionary<string, string[]> { ["version"] = ["Güncel çalışan sürümü gereklidir."] })) :
            Result(async () => await service.Deactivate(Actor(actor), businessId, membershipId, input, ct)));
    }
}
