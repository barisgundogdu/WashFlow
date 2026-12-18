
# WashFlow
### Smart Car Wash & Business Management System

![Flutter](https://img.shields.io/badge/Flutter-Mobile-02569B?logo=flutter)
![ASP.NET Core](https://img.shields.io/badge/ASP.NET_Core-Web_API-512BD4?logo=dotnet)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql)
![Docker](https://img.shields.io/badge/Docker-Development-2496ED?logo=docker)
![Status](https://img.shields.io/badge/Status-Active_Development-blue)

## Project Overview

WashFlow is a Computer Engineering graduation project designed to digitalize and optimize car wash business operations.

The system integrates customer appointment scheduling, employee management, service execution, resource allocation, and financial management into a single mobile application.

Its primary objective is to reduce operational conflicts, improve resource utilization, and provide a centralized management platform for car wash businesses.

## Main Features

### Business Owner

- Business and service management
- Vehicle category-based service pricing
- Employee and working schedule management
- Physical workspace and capacity management
- Appointment and reservation management
- Work order monitoring
- Revenue, expense, and payment tracking
- Financial reporting and outstanding balance monitoring

### Employee

- Assigned work order management
- Service stage tracking
- Task duration monitoring
- Work progress and completion management

### Customer

- Customer account and vehicle management
- Business and service discovery
- Available appointment slot selection
- Online appointment creation
- Reservation tracking

## Intelligent Appointment Scheduling

WashFlow implements server-side scheduling rules to prevent operational conflicts.

Appointment availability is evaluated based on:

- Business operating hours
- Employee availability
- Employee working schedules
- Physical workspace capacity
- Service duration
- Existing reservations
- Required operational resources

PostgreSQL transactions and locking mechanisms are used to prevent conflicting concurrent reservations.

The scheduling system also validates changes that could invalidate existing appointments.

## Work Order & Stage Management

Services are managed through structured work orders and individual execution stages.

Employees can monitor assigned tasks, track service progress, and complete operational stages.

Business owners can monitor the overall execution process through the management interface.

## Financial Management

WashFlow provides centralized financial management capabilities, including:

- Service revenue tracking
- Payment and collection management
- Expense management
- Outstanding balance tracking
- Cash balance monitoring
- Financial reports

## Technology Stack

| Layer | Technology |
| --- | --- |
| Mobile Application | Flutter / Dart |
| Backend | ASP.NET Core Web API / C# |
| Database | PostgreSQL |
| Development Environment | Docker |
| Version Control | Git & GitHub |
| Continuous Integration | GitHub Actions |
| Project Management | GitHub Issues & Projects |

## System Architecture

WashFlow follows a client-server architecture with centralized business logic.

```mermaid
flowchart TD
    A[Business Owner] --> D[Flutter Mobile Application]
    B[Employee] --> D
    C[Customer] --> D
    D --> E[ASP.NET Core Web API]
    E --> F[Business Logic and Validation]
    F --> G[(PostgreSQL Database)]
```

All three user roles operate within the same mobile application through role-specific interfaces and authorization rules.

Critical business rules, scheduling validation, resource allocation, and data management are handled by the backend.

## Database Design

The relational database model supports the management of:

- Users and business memberships
- Businesses and employees
- Customers and vehicles
- Services and pricing
- Working schedules and resources
- Appointments and reservations
- Work orders and execution stages
- Payments, expenses, and financial records

The database architecture prioritizes relational integrity, consistency, and reliable operational data management.

## Testing & Quality Assurance

The project includes automated backend, mobile application, and development environment safety tests.

### Latest Verified Development Results

| Test Category | Result |
| --- | ---: |
| Backend Tests | 472 passed |
| Flutter Tests | 394 passed |
| Launcher Safety Tests | 31 passed |
| Scheduling Validation Scenarios | 16/16 passed |

The scheduling validation scenarios cover business operating hours, employee availability, resource capacity, reservation conflicts, and related operational constraints.

These results represent verified development test runs and do not imply that every test category was executed on every supported mobile platform.

## Running the Project Locally

### Prerequisites

- Flutter SDK
- .NET SDK
- Docker
- PostgreSQL
- Git
- Android or iOS development environment

Clone the repository:

```bash
git clone https://github.com/barisgundogdu/WashFlow.git
cd WashFlow
git checkout feature/phase10-ui-ux
```

Configure the local development environment according to the repository configuration and documentation.

Start the PostgreSQL database and backend API before launching the Flutter mobile application.

Local environment configuration and credentials must not be committed to the repository.

## Current Development Status

The core application workflows are implemented and undergoing final academic evaluation.

### Implemented Core Capabilities

- Three-role mobile application
- Customer appointment scheduling
- Resource and scheduling conflict prevention
- Service and pricing management
- Employee task management
- Work order and stage tracking
- Financial management
- Automated testing and continuous integration

### Remaining Work & Limitations

The project remains under active development.

Some supplementary requirements are partially implemented or pending final scope confirmation, including:

- Advanced walk-in queue management
- Late arrival policies
- Extended multi-service work order scenarios
- Additional account and profile management workflows
- Final usability improvements and academic documentation

Remaining requirements are tracked through GitHub Issues and the project development board.

## Repository & Development Tracking

- [Current Development Branch](https://github.com/barisgundogdu/WashFlow/tree/feature/phase10-ui-ux)
- [GitHub Issues](https://github.com/barisgundogdu/WashFlow/issues)
- [GitHub Actions](https://github.com/barisgundogdu/WashFlow/actions)
- [Pull Requests](https://github.com/barisgundogdu/WashFlow/pulls)

The current integrated implementation is maintained on the `feature/phase10-ui-ux` branch during final development and validation.

## Academic Project Information

| Information | Details |
| --- | --- |
| Project | WashFlow |
| Project Type | Graduation Project |
| University | Istanbul Arel University |
| Department | Computer Engineering (English) |
| Developer | Barış Gündoğdu |
| Academic Year | 2026–2027 |

---

**WashFlow — Smart Car Wash & Business Management System**

Developed as a Computer Engineering graduation project.
