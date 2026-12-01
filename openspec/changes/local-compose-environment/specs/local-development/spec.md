# Spec Delta

## Purpose

Defines how developers run the platform locally in containers, so that day-to-day development uses the same database engine and runtime as the deployment while code changes still take effect immediately.

## ADDED Requirements

### Requirement: One-command local stack
The repository SHALL provide a Compose file that starts the platform and a PostgreSQL database with a single command on a clean checkout, without requiring any configuration file or environment variable.

Source: T81 (#134)

#### Scenario: First start on a clean checkout
- **WHEN** a developer with Podman and podman-compose runs `podman compose up` in a fresh clone
- **THEN** the image is built, the database starts, migrations are applied and the platform answers at http://localhost:8000/ with the discovery page and its styles

#### Scenario: Initial categories are available
- **WHEN** a student opens the idea submission form on a freshly started local stack
- **THEN** the category dropdown lists the initial categories

### Requirement: Database parity with the deployment
The local stack SHALL use PostgreSQL with the same major version as the Helm chart, not SQLite.

Source: T81 (#134)

#### Scenario: Application data is stored in PostgreSQL
- **WHEN** a developer signs up on the local stack
- **THEN** the account is stored in the stack's PostgreSQL database

### Requirement: Live code reload
The local stack SHALL serve the source code from the developer's working tree with debug mode on, so that changes to Python code and templates take effect without rebuilding the image or restarting the stack.

Source: T81 (#134)

#### Scenario: Template change appears without a rebuild
- **WHEN** the stack is running and a developer edits a template and reloads the page
- **THEN** the page shows the change

#### Scenario: Python change reloads the server
- **WHEN** the stack is running and a developer edits a view
- **THEN** the development server restarts by itself and serves the new code

### Requirement: Persistent local data
The local stack SHALL keep database contents and uploaded profile pictures when it is stopped and started again, and SHALL remove them only when the developer explicitly removes the volumes.

Source: T81 (#134); US033 (#104)

#### Scenario: Data survives a restart
- **WHEN** a developer has published an idea and uploaded a profile picture, then runs `podman compose down` and `podman compose up`
- **THEN** the idea and the picture are still shown

#### Scenario: Explicit reset
- **WHEN** a developer runs `podman compose down -v` and starts the stack again
- **THEN** the database is empty apart from migrations and initial data

### Requirement: Management commands and tests in the stack
The local stack SHALL let developers run Django management commands, including the test suite, inside the running environment against its PostgreSQL database.

Source: T81 (#134)

#### Scenario: Run the test suite against PostgreSQL
- **WHEN** a developer runs `podman compose exec web python manage.py test`
- **THEN** the test suite runs against a PostgreSQL test database and reports its result

#### Scenario: Create migrations from the stack
- **WHEN** a developer changes a model and runs `podman compose exec web python manage.py makemigrations`
- **THEN** the new migration file appears in the developer's working tree

### Requirement: Configurable local ports
The local stack SHALL let developers change the host ports used by the platform and the database through an optional git-ignored environment file, keeping working defaults when the file is absent.

Source: T81 (#134)

#### Scenario: Port already in use
- **WHEN** port 8000 is taken on the developer's machine and the developer sets another web port in `.env`
- **THEN** the platform is served on the chosen port
