-- 12 reusable psql reports for the W10 schema.

-- 1. Catalog with author and aggregated genre names.
SELECT b.id, b.title, a.name AS author, b.published_year, b.pages,
       b.available_copies, b.total_copies,
       string_agg(g.name, ', ' ORDER BY g.name) AS genres
FROM books b JOIN authors a ON a.id = b.author_id
LEFT JOIN book_genres bg ON bg.book_id = b.id
LEFT JOIN genres g ON g.id = bg.genre_id
GROUP BY b.id, a.name ORDER BY b.title;

-- 2. Overdue, unreturned loans.
SELECT l.id, u.full_name, b.title, l.due_at, now() - l.due_at AS overdue_for
FROM loans l JOIN users u ON u.id = l.user_id JOIN books b ON b.id = l.book_id
WHERE l.returned_at IS NULL AND l.due_at < now() ORDER BY l.due_at;

-- 3. Authors ranked by number of titles.
SELECT a.id, a.name, count(b.id) AS book_count
FROM authors a LEFT JOIN books b ON b.author_id = a.id
GROUP BY a.id ORDER BY book_count DESC, a.name LIMIT 10;

-- 4. Readers with no checkout history.
SELECT u.id, u.full_name, u.email FROM users u
WHERE NOT EXISTS (SELECT 1 FROM loans l WHERE l.user_id = u.id) ORDER BY u.id;

-- 5. Genre catalog size and available-copy totals.
SELECT g.name, count(DISTINCT bg.book_id) AS titles,
       coalesce(sum(b.available_copies), 0) AS available_copies
FROM genres g LEFT JOIN book_genres bg ON bg.genre_id = g.id
LEFT JOIN books b ON b.id = bg.book_id
GROUP BY g.id ORDER BY titles DESC, g.name;

-- 6. Stable page of catalog (page 2, 10 rows).
SELECT b.id, b.title, a.name AS author, b.published_year
FROM books b JOIN authors a ON a.id = b.author_id
ORDER BY b.title, b.id LIMIT 10 OFFSET 10;

-- 7. Search title and author.
SELECT b.id, b.title, a.name AS author
FROM books b JOIN authors a ON a.id = b.author_id
WHERE b.title ILIKE '%clean%' OR a.name ILIKE '%clean%'
ORDER BY b.title, b.id;

-- 8. Books in a named genre.
SELECT b.id, b.title, a.name AS author
FROM books b JOIN authors a ON a.id = b.author_id
JOIN book_genres bg ON bg.book_id = b.id JOIN genres g ON g.id = bg.genre_id
WHERE g.slug = 'classic' ORDER BY b.title;

-- 9. Active loans per reader (including readers with zero active loans).
SELECT u.id, u.full_name, count(l.id) FILTER (WHERE l.returned_at IS NULL) AS active_loans
FROM users u LEFT JOIN loans l ON l.user_id = u.id
GROUP BY u.id ORDER BY active_loans DESC, u.full_name;

-- 10. Complete reading history for one reader.
SELECT l.id, b.title, l.loaned_at, l.due_at, l.returned_at
FROM loans l JOIN books b ON b.id = l.book_id
WHERE l.user_id = 1 ORDER BY l.loaned_at DESC, l.id DESC;

-- 11. Authors whose books have no copies currently available.
SELECT a.name, b.title, b.total_copies
FROM books b JOIN authors a ON a.id = b.author_id
WHERE b.available_copies = 0 ORDER BY a.name, b.title;

-- 12. Per-author borrowing totals and returned/active breakdown.
SELECT a.name, count(l.id) AS loan_count,
       count(l.id) FILTER (WHERE l.returned_at IS NOT NULL) AS returned_count,
       count(l.id) FILTER (WHERE l.returned_at IS NULL) AS active_count
FROM authors a LEFT JOIN books b ON b.author_id = a.id
LEFT JOIN loans l ON l.book_id = b.id
GROUP BY a.id ORDER BY loan_count DESC, a.name;

-- Index evidence procedure: run each EXPLAIN ANALYZE on the seed database before
-- and after creating the named index. EXPLAIN ANALYZE executes the SELECT.
DROP INDEX IF EXISTS ix_books_author_year;
ANALYZE books;
EXPLAIN (ANALYZE, BUFFERS) SELECT id, title, published_year FROM books
WHERE author_id = 2 ORDER BY published_year DESC LIMIT 10;
CREATE INDEX ix_books_author_year ON books (author_id, published_year DESC);
ANALYZE books;
EXPLAIN (ANALYZE, BUFFERS) SELECT id, title, published_year FROM books
WHERE author_id = 2 ORDER BY published_year DESC LIMIT 10;
DROP INDEX IF EXISTS ix_loans_overdue;
ANALYZE loans;
EXPLAIN (ANALYZE, BUFFERS) SELECT id, book_id, user_id, due_at FROM loans
WHERE returned_at IS NULL AND due_at < now() ORDER BY due_at;
CREATE INDEX ix_loans_overdue ON loans (due_at, user_id) WHERE returned_at IS NULL;
ANALYZE loans;
EXPLAIN (ANALYZE, BUFFERS) SELECT id, book_id, user_id, due_at FROM loans
WHERE returned_at IS NULL AND due_at < now() ORDER BY due_at;
