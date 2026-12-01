using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using WashFlow.Infrastructure.Health;
using WashFlow.Infrastructure.Persistence;

namespace WashFlow.Infrastructure;

public static class DependencyInjection
{
    public static IServiceCollection AddInfrastructure(
        this IServiceCollection services, IConfiguration configuration)
    {
        var connectionString = configuration.GetConnectionString("WashFlow");
        if (string.IsNullOrWhiteSpace(connectionString))
        {
            throw new InvalidOperationException(
                "ConnectionStrings__WashFlow yapılandırması gereklidir.");
        }

        services.TryAddSingleton(TimeProvider.System);
        services.AddScoped<WashFlow.Application.Employees.IEmployeeLifecycleService, Employees.EfEmployeeLifecycleService>();
        services.AddScoped<WashFlow.Application.Finance.IFinanceService, Finance.EfFinanceService>();
        services.AddScoped<WashFlow.Application.WorkOrders.IWorkOrderService, WorkOrders.EfWorkOrderService>();
        services.AddScoped<WashFlow.Application.Scheduling.ISchedulingService, Scheduling.EfSchedulingService>();
        services.AddScoped<WashFlow.Application.Scheduling.IStageSchedulingService, Scheduling.EfSchedulingService>();
        services.AddScoped<WashFlow.Application.CustomerBooking.ICustomerBookingService, Scheduling.EfSchedulingService>();
        services.AddScoped<WashFlow.Application.Catalog.ICatalogStore, Catalog.EfCatalogStore>();
        services.AddScoped<WashFlow.Application.Businesses.IBusinessSettingsStore, Businesses.EfBusinessSettingsStore>();
        services.AddScoped<WashFlow.Application.Customers.ICustomerVehicleStore, Customers.EfCustomerVehicleStore>();
        services.AddDbContext<WashFlowDbContext>(options =>
            options.UseNpgsql(connectionString));
        services.AddScoped<WashFlow.Application.Authorization.ICurrentUserContextStore, Authorization.EfUserContextStore>();
        services.AddScoped<WashFlow.Application.Authorization.IBusinessAuthorizationStore, Authorization.EfBusinessAuthorizationStore>();
        var invitationHours = configuration.GetValue<int?>("Invitations:LifetimeHours") ?? 24;
        if (invitationHours is < 1 or > 720) throw new InvalidOperationException("Invitations:LifetimeHours 1–720 arasında olmalıdır.");
        services.AddSingleton(new WashFlow.Application.Invitations.InvitationOptions { Lifetime = TimeSpan.FromHours(invitationHours) });
        services.AddSingleton<WashFlow.Application.Invitations.IInvitationTokens, Invitations.InvitationTokens>();
        services.AddScoped<WashFlow.Application.Invitations.IInvitationStore, Invitations.EfInvitationStore>();
        services.AddHealthChecks()
            .AddCheck<PostgresHealthCheck>("postgresql", tags: ["ready"]);
        return services;
    }
}
