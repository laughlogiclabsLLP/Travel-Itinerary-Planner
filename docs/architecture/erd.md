# Entity relationship diagram

The initial application schema contains one user identity table. Authentication fields are not yet present.

```mermaid
erDiagram
    USERS {
        int id PK
        string email UK
        string display_name
        datetime created_at
    }
```

| Version | Sprint | Ticket | Change |
| --- | --- | --- | --- |
| v0 | 2 | TIP-108 | Reserve the model package; no persistent entities. |
| v1 | 2 | TIP-109 | Create users with a unique email and creation timestamp. |