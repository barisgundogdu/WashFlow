using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using WashFlow.Application.Authentication;
using WashFlow.Application.Employees;
using WashFlow.Application.Scheduling;
using WashFlow.Application.WorkOrders;
using WashFlow.Domain.Businesses;
using WashFlow.Domain.Catalog;
using WashFlow.Domain.Customers;
using WashFlow.Domain.Finance;
using WashFlow.Domain.Identity;
using WashFlow.Domain.Scheduling;
using WashFlow.Infrastructure.Persistence;

namespace WashFlow.IntegrationTests;

[Trait("Category", "PostgreSQL")]
public sealed class EmployeeLifecycleHttpPostgresTests(PostgresModelFixture fixture) : IClassFixture<PostgresModelFixture>
{
    private sealed class Clock : TimeProvider
    {
        public DateTimeOffset Now = new(DateTimeOffset.UtcNow.UtcTicks / TimeSpan.TicksPerMinute * TimeSpan.TicksPerMinute, TimeSpan.Zero);
        public override DateTimeOffset GetUtcNow() => Now;
    }
    private WashFlowDbContext Db() => new(fixture.Options);
    private WebApplicationFactory<Program> Api(ApiFactory root, Clock clock) => root.WithWebHostBuilder(b => b.ConfigureServices(s =>
    {
        s.RemoveAll<WashFlowDbContext>(); s.AddScoped(_ => Db());
        s.RemoveAll<TimeProvider>(); s.AddSingleton<TimeProvider>(clock);
    }));
    private sealed record Data(Guid Business, Guid OtherBusiness, Guid Employee, Guid OwnerMembership, uint Version,
        Guid LocalCustomer, Guid LocalVehicle, Guid Service, uint ServiceVersion, uint VehicleVersion,
        DeviceSession Owner, DeviceSession Worker, DeviceSession ForeignOwner, Guid Expense)
    {
        public string Management => $"/api/v1/businesses/{Business}/employees/management";
        public string Deactivate => $"/api/v1/businesses/{Business}/employees/{Employee}/deactivate";
        public string Appointments => $"/api/v1/businesses/{Business}/appointments";
        public BookingInput Booking(DateTimeOffset start) => new(Guid.NewGuid(), LocalCustomer, LocalVehicle, Service, ServiceVersion, VehicleVersion,
            start.ToString("yyyy-MM-dd'T'HH:mm"), null, [Employee]);
    }
    private async Task<Data> Seed(Clock clock, bool ownerEmployee = false)
    {
        await using var db = Db(); var n = clock.Now;
        User User(string name) { var user = new User(name, Guid.NewGuid() + "@example.test", "hash"); user.EmailVerifiedAt = user.CreatedAt; return user; }
        var owner = User("QA owner"); var worker = User("QA employee customer"); var foreign = User("QA other owner");
        DeviceSession Session(User u) => new() { UserId = u.Id, SecurityStamp = u.SecurityStamp, DeviceName = "QA", CreatedAt = n.AddMinutes(-1), UpdatedAt = n.AddMinutes(-1), ExpiresAt = n.AddDays(2) };
        var os = Session(owner); var es = Session(worker); var fs = Session(foreign);
        var business = new Business { Name = "QA deactivation", TimeZoneId = "Etc/UTC", HoursConfigured = true, CreatedAt = n.AddMinutes(-2), UpdatedAt = n.AddMinutes(-2) };
        var other = new Business { Name = "QA other business", CreatedAt = n.AddMinutes(-2), UpdatedAt = n.AddMinutes(-2) };
        BusinessMembership Membership(Guid b, Guid u) => new() { BusinessId = b, UserId = u, CreatedAt = n.AddMinutes(-2), UpdatedAt = n.AddMinutes(-2) };
        var om = Membership(business.Id, owner.Id); var em = Membership(business.Id, worker.Id); var fm = Membership(other.Id, foreign.Id); var otherWorker = Membership(other.Id, worker.Id);
        var customer = new LocalCustomer { BusinessId = business.Id, FullName = "QA local", NormalizedName = "QA LOCAL" };
        var vehicle = new LocalVehicle { BusinessId = business.Id, LocalCustomerId = customer.Id, Plate = "34 QA 8", NormalizedPlate = "34QA8", Brand = "QA", Model = "QA", Category = "Car" };
        var service = new BusinessService { BusinessId = business.Id, Name = "QA wash", SearchName = "QA WASH", Enabled = true, Published = true };
        var area = WorkArea.Create(business.Id, "QA area", 1, n.AddMinutes(-1));
        var expense = new Expense { BusinessId = business.Id, RequestId = Guid.NewGuid(), RequestHash = new string('a', 64), Amount = 12.25m, Category = "QA historical expense", ActorUserId = owner.Id, EmployeeMembershipId = em.Id, OccurredAtUtc = n.AddMinutes(-1), CreatedAt = n.AddMinutes(-1), UpdatedAt = n.AddMinutes(-1) };
        db.AddRange(owner, worker, foreign, business, other, os, es, fs, om, em, fm, otherWorker, customer, vehicle, service, area, expense,
            new CustomerProfile { UserId = worker.Id },
            new BusinessMembershipRole { BusinessMembershipId = om.Id, Role = MembershipRole.Owner },
            new BusinessMembershipRole { BusinessMembershipId = em.Id, Role = MembershipRole.Employee },
            new BusinessMembershipRole { BusinessMembershipId = fm.Id, Role = MembershipRole.Owner },
            new BusinessMembershipRole { BusinessMembershipId = otherWorker.Id, Role = MembershipRole.Employee },
            EmployeeAvailability.Create(business.Id, em.Id, new(n.AddDays(-1), n.AddDays(3)), n.AddMinutes(-1)),
            new ServiceOffering { ServiceId = service.Id, Category = "Car", Price = 450m, Currency = "TRY", ActiveMinutes = 30, Employees = 1 },
            ServiceSchedulingRequirement.Create(business.Id, service.Id, "Car", area.Id, true, n.AddMinutes(-1)));
        if (ownerEmployee) db.Add(new BusinessMembershipRole { BusinessMembershipId = em.Id, Role = MembershipRole.Owner });
        for (var d = 1; d <= 7; d++) db.Add(new WeeklyOpeningDay { BusinessId = business.Id, Day = d, OpensAtMinute = 0, ClosesAtMinute = 1440 });
        await db.SaveChangesAsync();
        return new(business.Id, other.Id, em.Id, om.Id, db.Entry(em).Property<uint>("Version").CurrentValue, customer.Id, vehicle.Id, service.Id,
            db.Entry(service).Property<uint>("Version").CurrentValue, db.Entry(vehicle).Property<uint>("Version").CurrentValue, os, es, fs, expense.Id);
    }
    private static HttpClient Client(WebApplicationFactory<Program> api, DeviceSession session)
    { var c = api.CreateClient(); c.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", api.Services.GetRequiredService<IAccessTokenIssuer>().Issue(session).Token); return c; }
    private static async Task<T> Json<T>(HttpResponseMessage response, HttpStatusCode status = HttpStatusCode.OK)
    { using (response) { Assert.Equal(status, response.StatusCode); return (await response.Content.ReadFromJsonAsync<T>())!; } }
    private static async Task Code(HttpResponseMessage response, HttpStatusCode status, string code)
    { using (response) { Assert.Equal(status, response.StatusCode); using var body = JsonDocument.Parse(await response.Content.ReadAsStringAsync()); Assert.Equal(code, body.RootElement.GetProperty("code").GetString()); } }
    private static async Task<EmployeeMembershipView> Deactivate(HttpClient c, Data d) => await Json<EmployeeMembershipView>(await c.PostAsJsonAsync(d.Deactivate, new DeactivateEmployeeInput(d.Version)));

    [PostgresFact]
    public async Task DeactivationRevokesOnlyThisMembershipKeepsCustomerOtherBusinessAndHistoryAndIsRetrySafe()
    {
        var clock = new Clock(); using var root = new ApiFactory(); using var api = Api(root, clock); var d = await Seed(clock);
        using var owner = Client(api, d.Owner); using var worker = Client(api, d.Worker);
        await using var before = Db(); var user = await before.Users.AsNoTracking().SingleAsync(x => x.Id == d.Worker.UserId); var expense = JsonSerializer.Serialize(await before.Expenses.AsNoTracking().SingleAsync(x => x.Id == d.Expense));
        var removed = await Deactivate(owner, d); Assert.NotNull(removed.RevokedAt); Assert.NotEqual(d.Version, removed.Version);
        var repeated = await Deactivate(owner, d); Assert.Equal(removed, repeated);
        var list = await Json<EmployeeMembershipView[]>(await owner.GetAsync(d.Management)); Assert.Single(list); Assert.NotNull(list[0].RevokedAt);
        var active = await Json<JsonElement[]>(await owner.GetAsync($"/api/v1/businesses/{d.Business}/scheduling-employees")); Assert.Empty(active);
        await Code(await worker.GetAsync($"/api/v1/businesses/{d.Business}/employee/work-orders"), HttpStatusCode.Forbidden, "forbidden");
        Assert.Equal(HttpStatusCode.OK, (await worker.GetAsync("/api/v1/me/vehicles/")).StatusCode);
        var contexts = await Json<JsonElement>(await worker.GetAsync("/api/v1/auth/contexts")); var businesses = contexts.GetProperty("businessContexts").EnumerateArray().ToArray();
        Assert.Single(businesses); Assert.Equal(d.OtherBusiness, businesses[0].GetProperty("businessId").GetGuid()); Assert.Equal(JsonValueKind.Object, contexts.GetProperty("customerContext").ValueKind);
        await Code(await owner.PostAsJsonAsync(d.Appointments, d.Booking(clock.Now.AddHours(3))), HttpStatusCode.Conflict, "employeeUnavailable");
        await using var after = Db(); var current = await after.Users.SingleAsync(x => x.Id == user.Id); Assert.Equal(user.PasswordHash, current.PasswordHash); Assert.Equal(user.SecurityStamp, current.SecurityStamp);
        Assert.Null((await after.DeviceSessions.SingleAsync(x => x.Id == d.Worker.Id)).RevokedAt);
        Assert.Equal(expense, JsonSerializer.Serialize(await after.Expenses.AsNoTracking().SingleAsync(x => x.Id == d.Expense))); Assert.Single(await after.EmployeeAvailabilities.Where(x => x.MembershipId == d.Employee).ToListAsync());
    }

    [PostgresFact]
    public async Task FutureAssignmentBlocksDeactivationWithoutChangingAppointmentReservationsOrFinance()
    {
        var clock = new Clock(); using var root = new ApiFactory(); using var api = Api(root, clock); var d = await Seed(clock); using var owner = Client(api, d.Owner);
        var booked = await Json<AppointmentView>(await owner.PostAsJsonAsync(d.Appointments, d.Booking(clock.Now.AddHours(3))), HttpStatusCode.Created);
        await Code(await owner.PostAsJsonAsync(d.Deactivate, new DeactivateEmployeeInput(d.Version)), HttpStatusCode.Conflict, "employeeHasAssignments");
        var intact = await Json<AppointmentView>(await owner.GetAsync(d.Appointments + "/" + booked.Id)); Assert.Equal(JsonSerializer.Serialize(booked with { Reservations = booked.Reservations.OrderBy(x => x.Id).ToArray() }), JsonSerializer.Serialize(intact with { Reservations = intact.Reservations.OrderBy(x => x.Id).ToArray() }));
        await using var db = Db(); Assert.Null((await db.BusinessMemberships.SingleAsync(x => x.Id == d.Employee)).RevokedAt); Assert.Equal(2, await db.AppointmentResourceReservations.CountAsync(x => x.AppointmentId == booked.Id && x.ReleasedAt == null)); Assert.True(await db.Expenses.AnyAsync(x => x.Id == d.Expense));
    }

    [PostgresFact]
    public async Task OverdueWorkBlocksAfterPlannedReservationsEndAndExplicitCancellationAllowsDeactivation()
    {
        var clock = new Clock(); using var root = new ApiFactory(); using var api = Api(root, clock); var d = await Seed(clock); using var owner = Client(api, d.Owner); using var worker = Client(api, d.Worker);
        var appointment = await Json<AppointmentView>(await owner.PostAsJsonAsync(d.Appointments, d.Booking(clock.Now.AddMinutes(1))), HttpStatusCode.Created);
        var order = await Json<WorkOrderView>(await owner.PostAsJsonAsync(d.Appointments + "/" + appointment.Id + "/work-order", new CreateWorkOrderInput(Guid.NewGuid(), appointment.Version, [new("QA stage", 30)])));
        clock.Now = clock.Now.AddMinutes(1);
        var started = await Json<WorkOrderView>(await worker.PostAsJsonAsync($"/api/v1/businesses/{d.Business}/employee/work-orders/{order.Id}/stages/{order.Stages[0].Id}/start", new WorkActionInput(Guid.NewGuid(), order.Version)));
        clock.Now = clock.Now.AddHours(1);
        await Code(await owner.PostAsJsonAsync(d.Deactivate, new DeactivateEmployeeInput(d.Version)), HttpStatusCode.Conflict, "employeeHasAssignments");
        // Owner explicitly resolves execution; deactivation never changes the work itself.
        var cancelled = await Json<WorkOrderView>(await owner.PostAsJsonAsync($"/api/v1/businesses/{d.Business}/owner/work-orders/{started.Id}/cancel", new WorkActionInput(Guid.NewGuid(), started.Version)));
        Assert.Equal("Cancelled", cancelled.Status);
        var done = await Deactivate(owner, d); Assert.NotNull(done.RevokedAt);
        var preserved = await Json<AppointmentView>(await owner.GetAsync(d.Appointments + "/" + appointment.Id)); Assert.Equal(appointment.StartsAtUtc, preserved.StartsAtUtc); Assert.Equal(appointment.Status, preserved.Status);
    }

    [PostgresFact]
    public async Task EmployeeForeignOwnerCrossTenantIdsStaleVersionAndOwnerMembershipAreRejected()
    {
        var clock = new Clock(); using var root = new ApiFactory(); using var api = Api(root, clock); var d = await Seed(clock); using var owner = Client(api, d.Owner); using var worker = Client(api, d.Worker); using var foreign = Client(api, d.ForeignOwner); using var anonymous = api.CreateClient();
        Assert.Equal(HttpStatusCode.Unauthorized, (await anonymous.GetAsync(d.Management)).StatusCode);
        await Code(await worker.GetAsync(d.Management), HttpStatusCode.Forbidden, "forbidden");
        await Code(await foreign.PostAsJsonAsync(d.Deactivate, new DeactivateEmployeeInput(d.Version)), HttpStatusCode.Forbidden, "forbidden");
        await Code(await owner.PostAsJsonAsync($"/api/v1/businesses/{d.OtherBusiness}/employees/{d.Employee}/deactivate", new DeactivateEmployeeInput(d.Version)), HttpStatusCode.Forbidden, "forbidden");
        await Code(await owner.PostAsJsonAsync(d.Deactivate, new DeactivateEmployeeInput(d.Version + 1)), HttpStatusCode.Conflict, "employeeVersionConflict");
        await Code(await owner.PostAsJsonAsync($"/api/v1/businesses/{d.Business}/employees/{d.OwnerMembership}/deactivate", new DeactivateEmployeeInput(d.Version)), HttpStatusCode.Conflict, "ownerMembershipProtected");
        var both = await Seed(clock, true); using var secondOwner = Client(api, both.Owner);
        await Code(await secondOwner.PostAsJsonAsync(both.Deactivate, new DeactivateEmployeeInput(both.Version)), HttpStatusCode.Conflict, "ownerMembershipProtected");
    }

    [PostgresFact]
    public async Task ConcurrentBookingAndDeactivationCannotBothInvalidateConfirmedWork()
    {
        var clock = new Clock(); using var root = new ApiFactory(); using var api = Api(root, clock); var d = await Seed(clock); using var first = Client(api, d.Owner); using var second = Client(api, d.Owner);
        var calls = await Task.WhenAll(first.PostAsJsonAsync(d.Appointments, d.Booking(clock.Now.AddHours(3))), second.PostAsJsonAsync(d.Deactivate, new DeactivateEmployeeInput(d.Version)));
        try
        {
            Assert.Contains(calls[0].StatusCode, new[] { HttpStatusCode.Created, HttpStatusCode.Conflict });
            Assert.Contains(calls[1].StatusCode, new[] { HttpStatusCode.OK, HttpStatusCode.Conflict });
            Assert.True(calls[0].StatusCode == HttpStatusCode.Created && calls[1].StatusCode == HttpStatusCode.Conflict || calls[0].StatusCode == HttpStatusCode.Conflict && calls[1].StatusCode == HttpStatusCode.OK);
            await using var db = Db(); var membership = await db.BusinessMemberships.SingleAsync(x => x.Id == d.Employee); var count = await db.Appointments.CountAsync(x => x.BusinessId == d.Business);
            Assert.Equal(membership.RevokedAt == null ? 1 : 0, count);
        }
        finally { foreach (var response in calls) response.Dispose(); }
    }
}
