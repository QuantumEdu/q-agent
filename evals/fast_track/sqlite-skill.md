---
name: sqlite-connection-convention
description: Apply when creating or changing a SQLite connection.
---

Enable foreign keys on each new SQLite connection before its first transaction.
Verify that inserting a dependent row with a missing parent raises IntegrityError.
