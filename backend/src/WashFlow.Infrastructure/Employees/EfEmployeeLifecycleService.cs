using System.Data;
using Microsoft.EntityFrameworkCore;
using WashFlow.Application.Employees;
using WashFlow.Application.Scheduling;
using WashFlow.Domain.Businesses;
using WashFlow.Domain.Scheduling;
using WashFlow.Infrastructure.Persistence;

namespace WashFlow.Infrastructure.Employees;

/// <summary>Same business-first lock order as booking/work-order mutations; no resource mutation.</summary>
public sealed class EfEmployeeLifecycleService(WashFlowDbContext db, TimeProvider clock) : IEmployeeLifecycleService
{
    private static void Fail(int status, string code, string message) => throw new EmployeeLifecycleFault(status, code, message);

    private async Task<T> Run<T>(SchedulingActor actor, Guid business, Func<Task<T>> work, CancellationToken ct)
    {
        if (db.Database.CurrentTransaction != null || db.ChangeTracker.HasChanges())
            throw new InvalidOperationException("Çalışan işlemi bağımsız çalışma birimi gerektirir.");
        db.ChangeTracker.Clear();
        await using var transaction = await db.Database.BeginTransactionAsync(IsolationLevel.ReadCommitted, ct);
        try
        {
            var tenant = await db.Businesses.FromSqlInterpolated($"SELECT *, xmin FROM \"Businesses\" WHERE \"Id\" = {business} FOR UPDATE").SingleOrDefaultAsync(ct);
            if (tenant == null) Fail(403, "forbidden", "İşletme sahibi yetkisi gereklidir.");
            var owner = await db.BusinessMemberships.FromSqlInterpolated($"SELECT *, xmin FROM \"BusinessMemberships\" WHERE \"BusinessId\" = {business} AND \"UserId\" = {actor.UserId} FOR UPDATE").AsNoTracking().SingleOrDefaultAsync(ct);
            if (owner == null || owner.RevokedAt != null) Fail(403, "forbidden", "İşletme sahibi yetkisi gereklidir.");
            var grants = await db.BusinessMembershipRoles.FromSqlInterpolated($"SELECT * FROM \"BusinessMembershipRoles\" WHERE \"BusinessMembershipId\" = {owner!.Id} AND \"Role\" = 1 FOR UPDATE").AsNoTracking().ToListAsync(ct);
            if (grants.Count != 1) Fail(403, "forbidden", "İşletme sahibi yetkisi gereklidir.");
            var user = await db.Users.FromSqlInterpolated($"SELECT *, xmin FROM \"Users\" WHERE \"Id\" = {actor.UserId} FOR SHARE").AsNoTracking().SingleOrDefaultAsync(ct);
            var session = await db.DeviceSessions.FromSqlInterpolated($"SELECT *, xmin FROM \"DeviceSessions\" WHERE \"Id\" = {actor.SessionId} AND \"UserId\" = {actor.UserId} FOR SHARE").AsNoTracking().SingleOrDefaultAsync(ct);
            var now = clock.GetUtcNow();
            if (user?.EmailVerifiedAt == null || session == null || session.RevokedAt != null || session.ExpiresAt <= now || session.CreatedAt > now || session.SecurityStamp != user.SecurityStamp)
                Fail(401, "unauthorized", "Oturum geçersiz veya süresi dolmuş.");
            var result = await work();
            await transaction.CommitAsync(ct);
            return result;
        }
        catch (DbUpdateConcurrencyException)
        {
            throw new EmployeeLifecycleFault(409, "employeeVersionConflict", "Çalışan kaydı değişti. Listeyi yenileyin.");
        }
        finally { db.ChangeTracker.Clear(); }
    }

    public Task<IReadOnlyList<EmployeeMembershipView>> List(SchedulingActor actor, Guid business, int page = 1, CancellationToken ct = default)
        => Run<IReadOnlyList<EmployeeMembershipView>>(actor, business, async () =>
        {
            if (page is < 1 or > 10000) Fail(400, "validation", "Sayfa bilgisi geçersiz.");
            return await (from membership in db.BusinessMemberships.AsNoTracking()
                join user in db.Users.AsNoTracking() on membership.UserId equals user.Id
                where membership.BusinessId == business && db.BusinessMembershipRoles.Any(g => g.BusinessMembershipId == membership.Id && g.Role == MembershipRole.Employee)
                orderby user.FullName, membership.Id
                select new EmployeeMembershipView(membership.Id, business, user.FullName, EF.Property<uint>(membership, "Version"), membership.RevokedAt,
                    db.BusinessMembershipRoles.Any(g => g.BusinessMembershipId == membership.Id && g.Role == MembershipRole.Owner)))
                .Skip((page - 1) * 20).Take(20).ToListAsync(ct);
        }, ct);

    public Task<EmployeeMembershipView> Deactivate(SchedulingActor actor, Guid business, Guid membership, DeactivateEmployeeInput input, CancellationToken ct = default)
        => Run(actor, business, async () =>
        {
            if (input.Version == 0) Fail(400, "validation", "Güncel çalışan sürümü gereklidir.");
            var member = await db.BusinessMemberships.FromSqlInterpolated($"SELECT *, xmin FROM \"BusinessMemberships\" WHERE \"BusinessId\" = {business} AND \"Id\" = {membership} FOR UPDATE").SingleOrDefaultAsync(ct);
            if (member == null) Fail(404, "notFound", "Çalışan bulunamadı.");
            var roles = await db.BusinessMembershipRoles.FromSqlInterpolated($"SELECT * FROM \"BusinessMembershipRoles\" WHERE \"BusinessMembershipId\" = {membership} ORDER BY \"Role\" FOR UPDATE").AsNoTracking().ToListAsync(ct);
            if (roles.Any(x => x.Role == MembershipRole.Owner)) Fail(409, "ownerMembershipProtected", "İşletme sahibi üyeliği bu işlemle devre dışı bırakılamaz.");
            if (!roles.Any(x => x.Role == MembershipRole.Employee)) Fail(404, "notFound", "Çalışan bulunamadı.");
            if (member!.RevokedAt == null)
            {
                if (db.Entry(member).Property<uint>("Version").CurrentValue != input.Version)
                    Fail(409, "employeeVersionConflict", "Çalışan kaydı değişti. Listeyi yenileyin.");
                var now = clock.GetUtcNow();
                var appointments = await (from reservation in db.AppointmentResourceReservations.AsNoTracking()
                    join appointment in db.Appointments.AsNoTracking() on new { reservation.BusinessId, Id = reservation.AppointmentId } equals new { appointment.BusinessId, appointment.Id }
                    where appointment.BusinessId == business && appointment.Status == AppointmentStatus.Confirmed && reservation.EmployeeMembershipId == membership && reservation.ReleasedAt == null && reservation.EndsAtUtc > now
                    select appointment.Id).Distinct().OrderBy(x => x).ToArrayAsync(ct);
                var workOrders = await db.WorkOrders.AsNoTracking().Where(o => o.BusinessId == business && o.CancelledAtUtc == null && o.CompletedAtUtc == null &&
                    db.WorkOrderStages.Any(s => s.BusinessId == business && s.WorkOrderId == o.Id && s.Assignments.Any(a => a.EmployeeMembershipId == membership)))
                    .OrderBy(x => x.Id).Select(x => x.Id).ToArrayAsync(ct);
                if (appointments.Length != 0 || workOrders.Length != 0)
                    throw new EmployeeLifecycleFault(409, "employeeHasAssignments", "Çalışanın onaylı atamaları veya tamamlanmamış iş emirleri var. Önce bunları açıkça çözün; hiçbir randevu otomatik değiştirilmedi.", appointments, workOrders);
                member.RevokedAt = now;
                member.UpdatedAt = now;
                await db.SaveChangesAsync(ct);
            }
            // An uncertain successful response can be retried without another mutation.
            var name = await db.Users.Where(x => x.Id == member.UserId).Select(x => x.FullName).SingleAsync(ct);
            return new EmployeeMembershipView(member.Id, business, name, db.Entry(member).Property<uint>("Version").CurrentValue, member.RevokedAt, false);
        }, ct);
}
