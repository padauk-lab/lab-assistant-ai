# API list

How the frontend, the chat and the other jobs ask the backend for data. The tables behind it are in [`tables.md`](tables.md).

This is the contract between the two teams. Any change needs the project manager's agreement.

| Endpoint | What it does | Student | Professor | Assistant |
|----------|--------------|---------|-----------|-----------|
| `GET /me` | Who am I | Yes | Yes | Yes |
| `GET /students` | List students with latest progress | No | Yes | No |
| `POST /students` | Add a student | No | Yes | No |
| `GET /students/{id}` | One student with latest progress | Own | Yes | No |
| `PATCH /students/{id}` | Change a student | Own, some fields | Yes | No |
| `DELETE /students/{id}` | Delete a student and their data | No | Yes | No |
| `POST /students/{id}/token` | Replace a lost token | No | Yes | No |
| `GET /progress` | Progress history | Own | Yes | No |
| `POST /progress` | Add a progress update | Own | Yes | No |
| `GET /equipment` | List or search equipment | Yes | Yes | No |
| `GET /equipment/{id}` | One item | Yes | Yes | No |
| `POST /equipment` | Add an item | No | Yes | No |
| `PATCH /equipment/{id}` | Change an item | No | Yes | No |
| `GET /loans` | List loans | Own | Yes | No |
| `POST /loans` | Borrow an item | Own | Yes | No |
| `POST /loans/{id}/return` | Return an item | Own | Yes | No |
| `GET /questions` | List questions with answers | Visible to them | Yes | `everyone` only |
| `GET /questions/{id}` | One question with answers | Visible to them | Yes | `everyone` only |
| `POST /questions` | Ask a question | Yes | Yes | No |
| `DELETE /questions/{id}` | Delete a question and its answers | Own | Yes | No |
| `POST /questions/{id}/answers` | Answer a question | Visible to them | Yes | `everyone` only |
| `DELETE /answers/{id}` | Delete an answer | Own | Yes | No |
| `GET /library` | List or search library items | Yes | Yes | No |
| `POST /library` | Add an item | Yes | Yes | No |
| `PATCH /library/{id}` | Change an item | Own | Yes | No |
| `DELETE /library/{id}` | Remove an item | Own | Yes | No |
| `POST /chat` | Ask the assistant (placeholder) | Yes | Yes | No |

`GET /health` already exists and needs no token.

## Who is calling

Every request sends a token in one header:

```
Authorization: Bearer <token>
```

- **Students** each get their own token when the professor adds them. We store only its hash, so it is shown once.
- **The professor** uses `PROFESSOR_TOKEN` from `.env`. The Monday email job (`digest/`) uses this token too for now.
- **The assistant** (`qa/`, AI answer suggestions) uses `ASSISTANT_TOKEN` from `.env`.
- **The chat** passes on the token of the person who called `POST /chat` when it calls the API. A student's chat can then only reach that student's data.

The backend works out the role and student from the token, never from the request body. Generate tokens with `secrets.token_urlsafe(32)`, and never log them or put them in a URL. This is a simple start: a real login can replace it later without changing the endpoints.

### GET /me

The frontend calls this first to know which pages to show. `student` is `null` for the professor and the assistant.

```json
{"role": "student", "student": {"id": 1, "name": "Test Student 1", "opted_in": true}}
```

## Rules for every endpoint

- Bodies are JSON. Times are UTC, like `2026-12-01T09:30:00Z`.
- Lists return `{"items": [...], "total": 12}`, newest first (students, equipment and library by name or title). All lists accept `limit` (default 50, maximum 200) and `offset` (default 0).
- `PATCH` sends only the fields to change.
- `POST` that creates something returns `201`. `DELETE` returns `204` with no body. Everything else returns `200`.

**Errors** look like `{"detail": "Student not found"}`. For `422`, `detail` is FastAPI's standard list of field errors.

| Code | Meaning |
|------|---------|
| `401` | Token is missing or wrong. Possible on every endpoint except `/health` |
| `403` | Your role may not do this, or the student has not opted in |
| `404` | It does not exist, or you may not see it |
| `409` | It clashes with the current data, for example nothing left to borrow |
| `422` | A field is missing or not valid |

The sections below list only the errors that need explaining. Two cases to remember:

- A student asking for another student's `/students/{id}`, or sending someone else's `student_id`, always gets `403`, even if that student does not exist.
- A student asking for another student's loan or `professor_only` question gets `404`, so we do not reveal that it exists.

**Not opted in:** while `opted_in` is false, a student's `POST`, `PATCH` and `DELETE` requests get `403`. The exceptions are changing `opted_in` and returning a loan. `POST /chat` is also blocked.

## Students

### The student object

`latest_progress` is the newest row in `progress_updates`, or `null` if there is none. The "Stage" and "Last Update" columns on the Progress page come from here.

```json
{
  "id": 1,
  "name": "Test Student 1",
  "student_number": "TEST-0001",
  "year": 3,
  "project_topic": "IoT Monitoring",
  "opted_in": true,
  "opted_in_at": "2026-11-25T03:00:00Z",
  "created_at": "2026-11-24T03:00:00Z",
  "latest_progress": {
    "id": 42,
    "student_id": 1,
    "stage": "research",
    "note": "Compared three heart rate sensors.",
    "struggle": "Not sure how to filter the noise.",
    "entered_by": "student",
    "created_at": "2026-12-01T09:30:00Z"
  }
}
```

### GET /students

Professor only. Optional filter: `opted_in=true`. The Monday email must use this filter. Returns a list of student objects. Students get `403` and should use `GET /students/{id}` with their own id from `GET /me`.

### POST /students

Professor only. `project_topic` is optional. `opted_in` is optional and defaults to false: send true only when the student has already agreed.

```json
{"name": "Test Student 1", "student_number": "TEST-0001", "year": 3, "project_topic": "IoT Monitoring", "opted_in": true}
```

Returns the student object and the token. The token is never shown again.

```json
{"student": {"id": 1, "name": "Test Student 1"}, "token": "example-token-shown-once"}
```

(`student` is shortened here. The real response has the full student object.)

Errors: `409` the student number already exists.

### GET /students/{id}

Own student or professor. Returns the student object.

### PATCH /students/{id}

Students can change their own `project_topic` and `opted_in`. The professor can also change `name`, `student_number` and `year`. Returns the student object.

```json
{"project_topic": "IoT Monitoring for Elderly Care"}
```

Setting `opted_in` to true fills `opted_in_at`, and false clears it. Existing data stays until the professor deletes the student.

Errors: `403` a student sent a field they cannot change. `409` the student number already exists.

### DELETE /students/{id}

Professor only. Deletes the student, their progress and their loans. Questions, answers and library items stay without a name.

Errors: `409` the student still has a borrowed item.

### POST /students/{id}/token

Professor only. No body. The old token stops working at once.

```json
{"token": "new-example-token-shown-once"}
```

## Progress

### GET /progress

Students get their own history. The professor gets everyone's. Returns a list of progress objects (see `latest_progress` above).

Optional filters: `student_id`, and `since` (a time, returns updates from then on). For the Monday email: `GET /progress?since=2026-11-30T00:00:00Z`.

### POST /progress

Always adds a new row, so history is kept. Returns the progress object. `stage` is `planning`, `research`, `development`, `testing`, `writing` or `done`. `struggle` is optional.

A student:

```json
{"stage": "research", "note": "Compared three heart rate sensors.", "struggle": "Not sure how to filter the noise."}
```

The professor, for example after a lab meeting:

```json
{"student_id": 1, "stage": "development", "note": "Showed a first prototype in the lab meeting."}
```

Errors: `404` no such student (professor). `422` the professor left out `student_id`, or sent `struggle`, which only the student can write.

## Equipment

### GET /equipment

Optional filters: `name` (part of the name, ignoring case), `category`, and `available=true`. Returns a list of equipment objects:

```json
{
  "id": 1,
  "name": "Arduino Uno",
  "category": "Microcontroller",
  "quantity": 5,
  "available_quantity": 3,
  "location": "Shelf A",
  "status": "usable",
  "notes": null
}
```

`available_quantity` is calculated. Show "Available" when it is more than 0. It does not say who has the other items.

### GET /equipment/{id}

Returns one equipment object.

### POST /equipment

Professor only. Only `name` and `quantity` are required. Returns the equipment object.

```json
{"name": "Arduino Uno", "category": "Microcontroller", "quantity": 5, "location": "Shelf A"}
```

### PATCH /equipment/{id}

Professor only. Any field from `POST`, plus `status` (`usable`, `broken`, `retired`) and `notes`. There is no delete, so that loan history is kept: set `status` to `retired` instead.

```json
{"status": "broken", "notes": "USB port does not work"}
```

Errors: `409` the new `quantity` is lower than the number currently borrowed.

## Loans

### GET /loans

Students get their own loans. The professor gets all. Optional filters: `student_id`, `equipment_id`, and `open=true` (not returned yet). Returns a list of loan objects:

```json
{
  "id": 7,
  "equipment_id": 1,
  "equipment_name": "Arduino Uno",
  "student_id": 1,
  "student_name": "Test Student 1",
  "borrowed_at": "2026-12-02T04:00:00Z",
  "returned_at": null
}
```

### POST /loans

Borrows one item. The professor must also send `student_id`. Returns the loan object.

```json
{"equipment_id": 1}
```

Errors: `404` no such equipment, or no such student (professor). `409` none available. `422` the professor left out `student_id`.

### POST /loans/{id}/return

No body. Sets `returned_at` to now and returns the loan object.

Errors: `409` already returned.

## Questions and answers

### GET /questions

Returns the questions the caller may see, with their answers (oldest answer first). Optional filter: `answered=true` or `answered=false`.

```json
{
  "id": 3,
  "body": "How can I connect Arduino to Raspberry Pi?",
  "visibility": "everyone",
  "author_role": "student",
  "author_name": null,
  "is_mine": false,
  "is_answered": false,
  "created_at": "2026-12-03T02:00:00Z",
  "answers": [
    {
      "id": 9,
      "question_id": 3,
      "body": "You can use a USB cable and the serial port.",
      "author_role": "assistant",
      "author_name": null,
      "is_mine": false,
      "created_at": "2026-12-03T02:05:00Z"
    }
  ]
}
```

- `author_name` is filled only for the professor. Everyone else gets `null`, because students see only their own data. Show "A classmate", "Professor" or "AI suggestion" from `author_role`, and "You" when `is_mine` is true.
- `is_answered` ignores AI suggestions.

### GET /questions/{id}

Returns one question object.

### POST /questions

`visibility` is required: `everyone` or `professor_only`. The form on the Q&A page needs this choice. Returns the question object.

```json
{"body": "How can I connect Arduino to Raspberry Pi?", "visibility": "everyone"}
```

### DELETE /questions/{id}

The writer or the professor. Also deletes the answers. Errors: `403` someone else's question.

### POST /questions/{id}/answers

Anyone who can see the question can answer it. Returns the answer object. `author_role` comes from the token.

```json
{"body": "You can use a USB cable and the serial port."}
```

Errors: `409` the assistant has already suggested an answer to this question.

### DELETE /answers/{id}

The writer or the professor. The professor can remove a wrong AI suggestion here. Errors: `403` someone else's answer.

## Library

### GET /library

Optional filters: `q` (part of the title or author, ignoring case), `type`, and `tag`. Returns a list of library objects:

```json
{
  "id": 1,
  "title": "Sample IoT Book",
  "author": "Test Author 1",
  "type": "book",
  "tags": ["IoT", "Hardware"],
  "access": "open",
  "drive_file_id": "example-drive-id",
  "file_link": "https://example.com/iot",
  "is_mine": false,
  "created_at": "2026-12-01T01:00:00Z"
}
```

### POST /library

Saves information about an item. It does not upload the file: the helpers in `library/` put the file in Google Drive first. `title`, `type` (`book`, `paper`, `document`), `access` (`open`, `link_only`) and `file_link` are required. Returns the library object.

```json
{"title": "Sample AI Research Paper", "author": "Test Author 2", "type": "paper", "tags": ["AI"], "access": "link_only", "file_link": "https://example.com/ai"}
```

Errors: `409` that Drive file is already in the library. `422` a `link_only` item has a `drive_file_id`, or `file_link` does not start with `https://`.

### PATCH /library/{id}

The person who added it, or the professor. Any field from `POST`. Returns the library object. Errors: `403` someone else's item, and the same `409` and `422` as `POST /library`.

### DELETE /library/{id}

The person who added it, or the professor. Removes the database row, not the Drive file. Errors: `403` someone else's item.

## Chat (placeholder)

### POST /chat

`history` is optional. The frontend keeps the conversation and sends earlier messages back. Nothing is stored in the database.

```json
{
  "message": "What equipment is available?",
  "history": [
    {"role": "user", "content": "Hi"},
    {"role": "assistant", "content": "Hello! How can I help?"}
  ]
}
```

Returns:

```json
{"reply": "Chat coming soon", "sources": []}
```

Until the agent is connected, the backend always returns exactly this. Later, `sources` holds the RAG results used, with the same `source` and `page` as `rag/search.py`: `{"source": "lab-rules.pdf", "page": 3}`. `page` is `null` for text files.

Errors: `422` the message is empty. Later, `503` when the model is not running.
