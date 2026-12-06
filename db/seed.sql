-- Deterministic development data for BookNest. Safe to re-run on a disposable DB.
TRUNCATE TABLE loans, profiles, book_genres, books, users, genres, authors RESTART IDENTITY CASCADE;

INSERT INTO authors (name, biography, birth_year, nationality) VALUES
('Robert C. Martin', 'Software engineer and author of Clean Code.', 1952, 'American'),
('Ursula K. Le Guin', 'Author of speculative fiction and Earthsea.', 1929, 'American'),
('George Orwell', 'English novelist and essayist.', 1903, 'British'),
('Agatha Christie', 'English writer known for detective novels.', 1890, 'British'),
('Jane Austen', 'English novelist of social realism.', 1775, 'British');

INSERT INTO genres (slug, name) VALUES
('fantasy', 'Fantasy'), ('science-fiction', 'Science Fiction'), ('technology', 'Technology'),
('classic', 'Classic'), ('history', 'History');

INSERT INTO books (author_id, title, isbn, published_year, pages, total_copies, available_copies) VALUES
(1,'Clean Code','9780132350884',2008,464,4,3),
(1,'The Clean Coder','9780137081073',2011,256,3,2),
(1,'Clean Architecture','9780134494166',2017,432,2,1),
(1,'Agile Software Development','9780000000019',2002,552,2,2),
(1,'The Future of Software','9780000000026',2020,310,2,2),
(1,'Code Craft','9780000000033',2019,288,2,2),
(2,'A Wizard of Earthsea','9780547773742',1968,205,4,2),
(2,'The Left Hand of Darkness','9780441478125',1969,304,3,2),
(2,'The Dispossessed','9780061054884',1974,387,2,2),
(2,'The Tombs of Atuan','9780547722031',1970,146,2,2),
(2,'Tehanu','9780689316502',1990,227,2,2),
(2,'The Farthest Shore','9780689845362',1972,224,2,2),
(3,'Nineteen Eighty-Four','9780451524935',1949,328,4,2),
(3,'Animal Farm','9780451526342',1945,112,4,3),
(3,'Homage to Catalonia','9780156421171',1938,256,2,2),
(3,'Down and Out in Paris and London','9780156262248',1933,228,2,2),
(3,'Burmese Days','9780156148505',1934,288,2,2),
(3,'Keep the Aspidistra Flying','9780156196254',1936,288,2,2),
(4,'Murder on the Orient Express','9780062693662',1934,256,4,3),
(4,'And Then There Were None','9780062073488',1939,272,4,2),
(4,'The Murder of Roger Ackroyd','9780062073563',1926,288,3,2),
(4,'The ABC Murders','9780062073587',1936,256,2,2),
(4,'Death on the Nile','9780062073556',1937,333,2,2),
(4,'The Mysterious Affair at Styles','9780062073501',1920,296,2,2),
(5,'Pride and Prejudice','9780141439518',1813,432,4,3),
(5,'Sense and Sensibility','9780141439662',1811,409,3,2),
(5,'Emma','9780141439587',1815,474,2,2),
(5,'Persuasion','9780141439686',1817,272,2,2),
(5,'Mansfield Park','9780141439808',1814,480,2,2),
(5,'Northanger Abbey','9780141439792',1817,251,2,2);

-- Map each book to one or more normalized genres (M:N join, no genre lists in books).
INSERT INTO book_genres (book_id, genre_id)
SELECT id, CASE
    WHEN id BETWEEN 1 AND 6 THEN 3
    WHEN id BETWEEN 7 AND 12 THEN CASE WHEN id IN (8,9) THEN 2 ELSE 1 END
    WHEN id BETWEEN 13 AND 18 THEN CASE WHEN id = 13 THEN 2 ELSE 4 END
    WHEN id BETWEEN 19 AND 24 THEN 4
    ELSE 4 END
FROM books;
INSERT INTO book_genres (book_id, genre_id) VALUES (1,4),(13,5),(15,5),(25,5);

INSERT INTO users (email, full_name) VALUES
('reader01@example.test','Alex Morgan'),('reader02@example.test','Sam Taylor'),
('reader03@example.test','Jordan Lee'),('reader04@example.test','Casey Brown'),
('reader05@example.test','Riley Davis'),('reader06@example.test','Avery Wilson'),
('reader07@example.test','Quinn Moore'),('reader08@example.test','Morgan Clark'),
('reader09@example.test','Jamie Hall'),('reader10@example.test','Taylor Young');
INSERT INTO profiles (user_id, bio, avatar_url)
SELECT id, 'BookNest reader profile ' || id, NULL FROM users;

-- 20 loans: 6 returned, 7 overdue and still open, 7 open but not overdue.
INSERT INTO loans (book_id, user_id, loaned_at, due_at, returned_at)
SELECT n, ((n - 1) % 10) + 1,
       now() - (CASE WHEN n <= 13 THEN interval '40 days' ELSE interval '5 days' END),
       now() + (CASE WHEN n <= 6 THEN interval '10 days'
                     WHEN n <= 13 THEN interval '-10 days'
                     ELSE interval '10 days' END),
       CASE WHEN n BETWEEN 1 AND 6 THEN now() - interval '5 days' ELSE NULL END
FROM generate_series(1, 20) AS n;

-- Reconcile inventory with currently outstanding loans after creating all history rows.
UPDATE books AS b SET available_copies = b.total_copies - (
    SELECT count(*) FROM loans AS l WHERE l.book_id = b.id AND l.returned_at IS NULL
);
