-- Run after db/schema.sql with psql. Each statement is intentionally rejected.
-- Keep ON_ERROR_STOP off so all three PostgreSQL constraint errors are shown.
\set ON_ERROR_STOP off

-- Expected SQLSTATE 23514: ck_authors_name_nonblank.
INSERT INTO authors (name) VALUES (' ');

-- Expected SQLSTATE 23503: fk_books_author (author 999999 does not exist).
INSERT INTO books (author_id, title, isbn, published_year, pages, total_copies, available_copies)
VALUES (999999, 'Invalid author reference', '9780000000040', 2020, 100, 1, 1);

-- Expected SQLSTATE 23514: ck_books_available_copies.
INSERT INTO books (author_id, title, isbn, published_year, pages, total_copies, available_copies)
VALUES (1, 'Invalid copy count', '9780000000057', 2020, 100, 1, 2);
