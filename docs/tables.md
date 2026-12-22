# Tables

How the lab assistant stores data in Postgres. The matching endpoints are in [`api.md`](api.md).

Only `backend/` reads and writes these tables. Everyone else calls the API, so the backend enforces the access rules below. The one exception is `rag_chunks`, which `rag/` manages itself.

## How the tables connect

```mermaid
erDiagram
    students ||--o{ progress_updates : "has history of"
    students ||--o{ loans : borrows
    equipment ||--o{ loans : "is lent in"
    students |o--o{ questions : asks
    questions ||--o{ answers : has
    students |o--o{ answers : writes
    students |o--o{ library_items : adds
    rag_chunks {
        bigint id PK
        text source "owned by rag, no link to other tables"
    }
```

## Rules for every table

- `id` is `BIGSERIAL PRIMARY KEY`, the same as `rag_chunks`.
- Times are `TIMESTAMPTZ`, stored in UTC.
- Fixed choices (stage, status and so on) are `TEXT` with a `CHECK`, so adding a choice later is a small change.
- "Required" means `NOT NULL`.
- Anything that can be calculated is not stored: current stage, last update, available quantity, "answered".

**Roles.** `student` is a row in `students`. `professor` is the one professor, who has no row: their token is in `.env`. `assistant` is the AI job in `qa/` that suggests answers, and its token is also in `.env`. The chat is not a separate role. It uses the token of the person chatting, so it can never see more than they can.

## Who can read and write

| Table | Student | Professor | Assistant |
|-------|---------|-----------|-----------|
| `students` | Read own row. Change own `project_topic` and `opted_in` | Read, add, change, delete all | None |
| `progress_updates` | Read own. Add own | Read all. Add for any student, without `struggle` | None |
| `equipment` | Read all | Read, add, change all | None |
| `loans` | Read own. Borrow and return for self | Read all. Borrow and return for any student | None |
| `questions` | Read `everyone` questions and own. Add. Delete own | Read, add, delete all | Read `everyone` questions |
| `answers` | Read and add on any question they can read. Delete own | Read, add, delete all | Read and add on `everyone` questions |
| `library_items` | Read all. Add. Change and delete own | Read, add, change, delete all | None |

**Consent.** While `opted_in` is false, nothing new is stored about that student: they can read, but their only allowed write is changing `opted_in`. The professor cannot add progress or loans for them either. Returning a borrowed item always works.

## students

One row per student. The current stage is not here, it comes from the newest row in `progress_updates`.

| Column | Type | Rules | Personal data |
|--------|------|-------|---------------|
| `id` | BIGSERIAL | Primary key | Yes, points to a person |
| `name` | TEXT | Required | Yes |
| `student_number` | TEXT | Required, unique. Text keeps leading zeros | Yes |
| `year` | SMALLINT | Required, 1 to 6 | Yes |
| `project_topic` | TEXT | Optional | Yes |
| `opted_in` | BOOLEAN | Required, default `false` | Yes |
| `opted_in_at` | TIMESTAMPTZ | When consent was last given. Empty when `opted_in` is false | Yes |
| `token_hash` | TEXT | Required, unique. SHA-256 of the student's API token. Never returned by the API | Secret |
| `created_at` | TIMESTAMPTZ | Required, default `now()` | No |

Deleting a student also deletes their progress and loans. Their questions, answers and library items stay, with the link to the student set to empty. A student with an item still on loan cannot be deleted.

## progress_updates

The history. Every update is a new row, and rows are never edited. To fix a mistake, add a new update.

| Column | Type | Rules | Personal data |
|--------|------|-------|---------------|
| `id` | BIGSERIAL | Primary key | No |
| `student_id` | BIGINT | Required, foreign key to `students.id`, `ON DELETE CASCADE` | Yes |
| `stage` | TEXT | Required: `planning`, `research`, `development`, `testing`, `writing` or `done` | Yes |
| `note` | TEXT | Required, not empty | Yes |
| `struggle` | TEXT | Optional. Only the student can write it | Yes, sensitive |
| `entered_by` | TEXT | Required: `student` or `professor` (for lab meeting notes) | No |
| `created_at` | TIMESTAMPTZ | Required, default `now()` | Yes |

Check: `struggle` must be empty when `entered_by` is `professor`.
Index: `(student_id, created_at DESC)`, to find the newest update quickly.

## equipment

One row per kind of item, for example "Arduino Uno, quantity 5".

| Column | Type | Rules | Personal data |
|--------|------|-------|---------------|
| `id` | BIGSERIAL | Primary key | No |
| `name` | TEXT | Required | No |
| `category` | TEXT | Optional | No |
| `quantity` | INTEGER | Required, 0 or more. The total the lab owns | No |
| `location` | TEXT | Optional | No |
| `status` | TEXT | Required, default `usable`: `usable`, `broken` or `retired` | No |
| `notes` | TEXT | Optional. Do not write people's names here, every student can read it | No |

Available quantity = `quantity` minus loans that are not returned. It is 0 when `status` is not `usable`.

## loans

One row per borrowed item. Borrowing two Arduinos makes two rows. Returned loans stay as history.

| Column | Type | Rules | Personal data |
|--------|------|-------|---------------|
| `id` | BIGSERIAL | Primary key | No |
| `equipment_id` | BIGINT | Required, foreign key to `equipment.id`, `ON DELETE RESTRICT` | Yes, with `student_id` |
| `student_id` | BIGINT | Required, foreign key to `students.id`, `ON DELETE CASCADE` | Yes |
| `borrowed_at` | TIMESTAMPTZ | Required, default `now()` | Yes |
| `returned_at` | TIMESTAMPTZ | Empty while borrowed. Not before `borrowed_at` | Yes |

Indexes: `(student_id)`, and `(equipment_id) WHERE returned_at IS NULL` to count open loans.
When two people borrow the last item at once, only one may succeed. The backend locks the equipment row (`SELECT ... FOR UPDATE`) before it counts.

## questions

| Column | Type | Rules | Personal data |
|--------|------|-------|---------------|
| `id` | BIGSERIAL | Primary key | No |
| `author_role` | TEXT | Required: `student` or `professor` | No |
| `student_id` | BIGINT | Foreign key to `students.id`, `ON DELETE SET NULL`. Empty for the professor or a deleted student | Yes |
| `visibility` | TEXT | Required: `everyone` or `professor_only`. No default, so the writer must choose | No |
| `body` | TEXT | Required, not empty | Yes, may contain personal details |
| `created_at` | TIMESTAMPTZ | Required, default `now()` | No |

Check: `student_id` must be empty when `author_role` is not `student`.

A question is "answered" when it has at least one answer from a person. An AI suggestion alone does not count.

## answers

| Column | Type | Rules | Personal data |
|--------|------|-------|---------------|
| `id` | BIGSERIAL | Primary key | No |
| `question_id` | BIGINT | Required, foreign key to `questions.id`, `ON DELETE CASCADE` | No |
| `author_role` | TEXT | Required: `student`, `professor` or `assistant` (AI suggestion) | No |
| `student_id` | BIGINT | Foreign key to `students.id`, `ON DELETE SET NULL`. Empty unless a student wrote it | Yes |
| `body` | TEXT | Required, not empty | Yes, may contain personal details |
| `created_at` | TIMESTAMPTZ | Required, default `now()` | No |

Check: `student_id` must be empty when `author_role` is not `student`.
Indexes: `(question_id, created_at)`, and unique `(question_id) WHERE author_role = 'assistant'`, so each question gets at most one AI suggestion.

## library_items

Only information and links. The files are in Google Drive.

| Column | Type | Rules | Personal data |
|--------|------|-------|---------------|
| `id` | BIGSERIAL | Primary key | No |
| `title` | TEXT | Required | No |
| `author` | TEXT | Optional | No (published author) |
| `type` | TEXT | Required: `book`, `paper` or `document` | No |
| `tags` | TEXT[] | Required, default empty list | No |
| `access` | TEXT | Required: `open` (we may store the file) or `link_only` (paywalled) | No |
| `drive_file_id` | TEXT | Optional, unique | No |
| `file_link` | TEXT | Required, must start with `https://` | No |
| `uploaded_by` | BIGINT | Foreign key to `students.id`, `ON DELETE SET NULL`. Empty for the professor or a deleted student | Yes |
| `created_at` | TIMESTAMPTZ | Required, default `now()` | No |

Check: `drive_file_id` must be empty when `access` is `link_only`. This enforces our copyright rule.

## rag_chunks

Already exists. See [`rag/schema.sql`](../rag/schema.sql). It holds public guideline and library text, so never ingest student data into it.
