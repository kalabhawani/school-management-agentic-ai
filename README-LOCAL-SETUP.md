# Anushka Academy terminology refactor — database patch

## What this package changes

This patch changes the database naming to match the agreed terminology:

| Existing database name | New database name | Meaning |
|---|---|---|
| `courses` | `exams` | Admin-created parent catalogue (e.g. RAS Exam) |
| `course_batches` | `courses` | Faculty-created student-facing course |
| `batch_purchases` | `course_purchases` | Student course purchases |

It also updates the model foreign-key targets and PostgreSQL enum type names.
Existing Python class names and existing API contracts are retained for
backward compatibility. Aliases `Exam`, `AcademyCourse`, and `CoursePurchase`
are exported for gradual adoption in new code.

The Alembic migration renames tables/types; it does not delete or recreate
records. Existing UUIDs and relationships are retained.

## Apply after pulling the latest `main`

1. Make sure your working tree is clean.
2. Back up your local PostgreSQL database before applying any migration.
3. Copy `terminology-refactor.patch` to the repository root.
4. Apply the patch:

   ```bash
   git apply --check terminology-refactor.patch
   git apply terminology-refactor.patch
   ```

5. Review the changed files:

   ```bash
   git status --short
   git diff --check
   ```

6. From the backend directory, inspect the migration graph:

   ```bash
   alembic heads
   alembic history
   ```

7. **Do not run `alembic upgrade head` until we have confirmed your local
   database's current Alembic revision and backup.** The migration in this
   patch is based on revision `d7f3a9c21b40`.

## Important scope note

This package is the database/model foundation only. It intentionally does
not rename frontend labels, routes, API payload fields, or service function
names. Those need a coordinated follow-up pass so the admin catalogue is
labelled Exams and faculty/student offerings are labelled Courses without
changing existing behavior.

## Rollback

The migration includes a `downgrade()` that reverses the table and enum
renames. Do not manually rename tables in PostgreSQL. If rollback is needed,
we will inspect the local Alembic state and use the appropriate downgrade
command together.
