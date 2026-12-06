# BookNest security review — Lab 9

Reviewed statically against the Lab 9 requirements. Line references point to the checked-in
implementation. Runtime checks are described separately; they are not represented as executed
unless a result is available.

## Review checklist (15 controls)

1. **Password hashing — addressed.** `CryptContext` enables bcrypt only, and account registration
   hashes the password before persistence. See [security.py](../app/core/security.py#L16) and
   [auth.py](../app/services/auth.py#L22).
2. **Password policy — addressed.** Registration requires eight characters, at least one letter
   and digit, and enforces bcrypt's 72-byte input limit in
   [schemas/auth.py](../app/schemas/auth.py#L20).
3. **No caller-selected privilege — addressed.** Registration hardcodes `member`; the request
   schema has no role field. See [users.py](../app/repositories/users.py#L22) and
   [schemas/auth.py](../app/schemas/auth.py#L20).
4. **Duplicate account handling — addressed.** Email is normalized and checked by the service;
   the case-insensitive unique index closes the concurrent registration race.
   See [auth.py](../app/services/auth.py#L22), [models.py](../app/models.py#L201), and
   [20261206_03_authentication.py](../migrations/versions/20261206_03_authentication.py#L32).
5. **Login enumeration — addressed at the response layer.** Missing, inactive, and wrong-password
   accounts produce the same 401 message. See [auth.py](../app/services/auth.py#L34).
6. **Secret handling — addressed.** `SECRET_KEY` has no default, is loaded from the environment or
   ignored `.env`, and must be at least 32 characters. The committed
   [.env.example](../.env.example) contains only a replacement placeholder. See
   [config.py](../app/config.py#L18).
7. **JWT signing — addressed.** Tokens are signed and decoded with an explicit HS256 algorithm.
   See [security.py](../app/core/security.py#L13).
8. **JWT payload minimization and lifetimes — addressed.** The issuer creates exactly `sub`,
   `role`, `exp`, `iat`, and `type`; access lasts 20 minutes and refresh lasts 7 days.
   See [security.py](../app/core/security.py#L14) and
   [security.py](../app/core/security.py#L30).
9. **Token purpose and expiry — addressed.** Decoding requires expiry/issued-at/subject and rejects
   a token whose type does not match the endpoint. See [security.py](../app/core/security.py#L47).
10. **Active-account and server-side role checks — addressed.** Each access request reloads the
    user from the database; changing a role or deactivating an account takes effect on the next
    request. See [core/auth.py](../app/core/auth.py#L23).
11. **Catalog authorization — addressed.** Book and author create/update/delete routes depend on
    `require_role(librarian)`; the API enforces this even if the client is bypassed.
    See [books.py](../app/routers/books.py#L18), [books.py](../app/routers/books.py#L82), and
    [authors.py](../app/routers/authors.py#L20).
12. **Object-level authorization / IDOR — addressed.** A member requesting another member's loan
    receives the same 404 as for a missing loan. Librarians can inspect and return any loan.
    See [core/auth.py](../app/core/auth.py#L57) and
    [loans.py](../app/routers/loans.py#L72).
13. **Safe user serialization — addressed.** Public `UserRead` only exposes id, email, display
    name, role, active state and creation time; the password hash is not part of response models.
    See [schemas/auth.py](../app/schemas/auth.py#L46) and
    [auth.py](../app/routers/auth.py#L19).
14. **CORS — addressed.** Credentials are permitted only for a non-empty explicit origin allowlist;
    wildcard configuration is rejected. See [config.py](../app/config.py#L19) and
    [main.py](../app/main.py#L38).
15. **Client session handling — implemented with a documented trade-off.** Bearer headers, refresh,
    token clearing and redirect after an unrecoverable 401 are centralized in
    [client.ts](../src/api/client.ts#L3) and [client.ts](../src/api/client.ts#L75). Tokens are stored
    in `localStorage`, which is readable by same-origin JavaScript; an HttpOnly cookie would reduce
    token exposure to XSS and is a possible follow-up. The React app does not render API content as
    raw HTML.

## Role matrix

Catalog reads are intentionally public. The mutation checks are enforced by API dependencies, not
only by hidden client controls. `return` means the member's own loan; a foreign loan is 404.

| Operation | Guest | Member | Librarian |
|---|---:|---:|---:|
| `GET /api/v1/books` | 200 | 200 | 200 |
| `POST /api/v1/books` | 401 | 403 | 201 |
| `PATCH /api/v1/books/{id}` | 401 | 403 | 200 |
| `DELETE /api/v1/books/{id}` | 401 | 403 | 204 |
| `GET /api/v1/loans` (all) | 401 | 403 | 200 |
| `PATCH /api/v1/loans/{id}/return` | 401 | 200 own / 404 foreign | 200 |

`POST /api/v1/loans` is member-only: guest 401, member 201 or 409 when unavailable, librarian
403. `GET /api/v1/loans/mine` returns only the authenticated member's loans. A member reading a
foreign `GET /api/v1/loans/{id}` receives 404.

## Migration and operational notes

- Revision `20261206_03` adds the role check, case-insensitive email uniqueness, password hash and
  active flag. Existing Lab 8 users are inactive because the old schema had no credentials; the
  migration uses a non-password sentinel and prevents those records from authenticating.
- Registration always creates active members. For a local librarian demo, register an account and
  promote it through a trusted database administrator as shown in the root README.
- Refresh issues a new pair, but old refresh tokens remain valid until their seven-day expiry; a
  denylist/revocation table is a possible extension.
- `.env` is ignored by Git. The example file is safe to commit and must be customized locally.

## Verification status

- Frontend `npm run build` and `npm run lint` completed successfully. The build emitted two Rollup
  notices about removable purity comments inside the installed Zod dependency.
- Backend pytest, Ruff, Alembic against PostgreSQL, and the interactive auth scenarios were not run
  in the authoring environment because Python, PostgreSQL/psql, Docker, Ruff, pytest and Alembic
  executables were unavailable. `tests/test_api.py` contains those contract scenarios for a machine
  with the pinned dependencies installed.
