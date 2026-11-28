# tenant-isolation Specification

## Purpose
Enforces cross-tenant data isolation by requiring an `X-Tenant-ID` header on every request and injecting the tenant context into all database queries, so no tenant can access another tenant's data.

## Requirements

### Requirement: Stub authentication middleware

Every HTTP request SHALL carry the `X-Tenant-ID` header, or receive a 401 response. The middleware validates the tenant exists and has configured users.

#### Scenario: Valid tenant header
- **WHEN** a request includes `X-Tenant-ID: tenantA` and tenantA has configured users
- **THEN** the middleware injects tenant_id and role into the request context and the request proceeds to the handler

#### Scenario: Missing header
- **WHEN** a request does not include the `X-Tenant-ID` header
- **THEN** the request receives a 401 response and no handler is invoked

#### Scenario: Unknown tenant
- **WHEN** a request includes `X-Tenant-ID: unknown_tenant` that is not configured
- **THEN** the request receives a 401 response and no handler is invoked

### Requirement: Tenant isolation on data access

Every database query executed for an authenticated request SHALL include `tenant_id` as a parameter, enforced by the data-access layer.

#### Scenario: Isolation enforced on document query
- **WHEN** a tenant A user queries documents through the authenticated data-access layer
- **THEN** every returned document record has `tenant_id = 'tenantA'`

#### Scenario: Cross-tenant query returns no results
- **WHEN** a tenant B user attempts to query documents belonging to tenant A via the authenticated data-access layer
- **THEN** zero records are returned

### Requirement: Health endpoint exempt from auth

The `GET /health` endpoint SHALL bypass the authentication middleware and be accessible without an `X-Tenant-ID` header.

#### Scenario: Health check without auth
- **WHEN** a request is sent to `GET /health` without `X-Tenant-ID` header
- **THEN** a 200 response is returned
