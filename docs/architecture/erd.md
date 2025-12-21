# Entity relationship diagram

The user table includes registration credentials and roles. Legacy accounts have a null hash and cannot be authenticated using a password.

```mermaid
erDiagram
    USERS {
        int id PK
        string email UK
        string display_name
        string password_hash "nullable for legacy accounts"
        string role "user or admin; default user"
        datetime created_at
    }
```

| Version | Sprint | Ticket | Change |
| --- | --- | --- | --- |
| v0 | 2 | TIP-108 | Reserve the model package; no persistent entities. |
| v1 | 2 | TIP-109 | Create users with a unique email and creation timestamp. |
| v2 | 3 | TIP-114 | Add password hashes and user/admin roles. |