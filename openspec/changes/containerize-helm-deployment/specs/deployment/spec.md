# Spec Delta

## Purpose

Defines how the platform is packaged and run outside development, so that the integrated system can be deployed reproducibly to a Kubernetes cluster and demonstrated in the Sprint Review.

## ADDED Requirements

### Requirement: Reproducible container image
The system SHALL be buildable with Podman from a `Containerfile` in the repository into a self-contained image that serves the platform with a production web server, runs as a non-root user and contains no local database, uploaded media or secrets.

Source: T81 (#134)

#### Scenario: Image builds from a clean checkout
- **WHEN** a team member runs `podman build` with the repository's `Containerfile` on a clean checkout
- **THEN** the build succeeds and produces an image tagged for the platform

#### Scenario: Image serves the platform
- **WHEN** the image is run with a secret key, debug off and a database URL
- **THEN** the platform answers HTTP requests with the discovery page and its styles loaded

#### Scenario: Image excludes local data
- **WHEN** the built image is inspected
- **THEN** it contains no `db.sqlite3`, no `media/` uploads, no `.env` files and no virtual environment

### Requirement: Helm-based Kubernetes deployment
The system SHALL provide a Helm chart that deploys the platform, its database and its persistent storage to a Kubernetes cluster with a single `helm install`, configurable through chart values without editing templates.

Source: T81 (#134); US024 (#95), US025 (#96), US026 (#97), US027 (#98), US028 (#99), US029 (#100), US030 (#101), US031 (#102), US032 (#103), US033 (#104), US034 (#105)

#### Scenario: Chart installs on a local cluster
- **WHEN** the image is available to a local cluster and a team member installs the chart with a secret key value
- **THEN** the web and database pods become ready and the platform is reachable through the chart's Service

#### Scenario: Sprint 3 features work on the deployment
- **WHEN** a user on the deployment creates an investor profile, browses and filters investor profiles, sends and answers a collaborator request, chats, sets a project stage, receives notifications, uploads a profile picture and adds social links
- **THEN** each action succeeds and its result is shown as it is in local development

#### Scenario: External database instead of the bundled one
- **WHEN** the chart is installed with the bundled database disabled and an external database URL provided
- **THEN** the platform uses the external database and no database pod is created

### Requirement: Schema migrations on deploy
The system SHALL apply pending database migrations, including the data migration with the initial categories, before a new release serves traffic.

Source: T81 (#134); US030 (#101)

#### Scenario: Fresh install has categories
- **WHEN** a student opens the idea submission form on a freshly installed release
- **THEN** the category dropdown lists the initial categories

#### Scenario: Upgrade applies new migrations
- **WHEN** a release is upgraded to an image that contains new migrations
- **THEN** the migrations are applied before the new web pods receive requests

### Requirement: Persistent data and media
The system SHALL keep accounts, ideas, messages and uploaded profile pictures across pod restarts, upgrades and redeploys of the same release.

Source: T81 (#134); US033 (#104)

#### Scenario: Data survives a pod restart
- **WHEN** a user has published an idea and the web and database pods are deleted and recreated
- **THEN** the account and the idea are still available

#### Scenario: Profile picture survives a pod restart
- **WHEN** a student has uploaded a profile picture and the web pod is recreated
- **THEN** the profile page still shows the uploaded picture instead of the default avatar

### Requirement: Production-safe configuration
The system SHALL run in the deployment with debug mode off, a secret key that is not the development default and is stored as a Kubernetes Secret, and form submissions accepted from the configured public origin.

Source: T81 (#134)

#### Scenario: Error page without debug information
- **WHEN** a user requests a page that does not exist on the deployment
- **THEN** the platform responds with HTTP 404 without showing debug information

#### Scenario: Form submission from the public origin
- **WHEN** a user signs in or submits any form through the configured public host
- **THEN** the submission passes CSRF validation and is processed

#### Scenario: Local development unchanged
- **WHEN** a developer runs the platform or the test suite without setting any deployment variable
- **THEN** it uses SQLite and the development defaults exactly as before

### Requirement: Health check for orchestration
The system SHALL expose a health-check URL that responds successfully without authentication, even when anonymous access to application pages is disabled, so that the cluster can detect unhealthy pods.

Source: T81 (#134)

#### Scenario: Health check while anonymous access is disabled
- **WHEN** anonymous access is disabled and an unauthenticated client requests the health-check URL
- **THEN** the platform responds with HTTP 200 instead of redirecting to the sign-in page
