# Entity relationship diagram

The user table includes registration credentials and roles. Legacy accounts have a null hash and cannot be authenticated using a password.

```mermaid
erDiagram
    USERS ||--o{ REFRESH_TOKENS : owns
    USERS ||--o{ TRIPS : owns
    TRIPS ||--o{ ITINERARY_DAYS : contains
    ITINERARY_DAYS ||--o{ ACTIVITIES : contains
    USERS {
        int id PK
        string email UK
        string display_name
        string password_hash "nullable for legacy accounts"
        string role "user or admin; default user"
        datetime created_at
    }
    REFRESH_TOKENS {
        int id PK
        int user_id FK
        string token_hash UK
        string family_id "rotation chain identifier"
        bigint expires_at "Unix timestamp"
        boolean revoked
    }
    TRIPS {
        int id PK
        int owner_id FK
        string title
        string destination
        date start_date
        date end_date
        string currency "three-character ISO code"
        string status "default draft"
        string cover_url "nullable"
        datetime created_at
        datetime updated_at
    }
    ITINERARY_DAYS {
        int id PK
        int trip_id FK "unique with date"
        date date "unique with trip_id"
    }
    ACTIVITIES {
        int id PK
        int day_id FK
        string title
        string category "sightseeing, food, transport, accommodation, other"
        time start_time "nullable"
        time end_time "nullable"
        text notes "nullable"
        int cost_minor "nullable; trip currency"
        int position
    }
```

| Version | Sprint | Ticket | Change |
| --- | --- | --- | --- |
| v0 | 2 | TIP-108 | Reserve the model package; no persistent entities. |
| v1 | 2 | TIP-109 | Create users with a unique email and creation timestamp. |
| v2 | 3 | TIP-114 | Add password hashes and user/admin roles. |
| v3 | 3 | TIP-115 | Add refresh token families and rotation state. |
| v4 | 4 | TIP-120 | Add trips with owner and date indexes. |
| v5 | 5 | TIP-125 | Add itinerary days and ordered activities. |