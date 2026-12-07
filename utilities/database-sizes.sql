-- How big is each database on this MySQL or MariaDB server?
--
--     mysql -u root -p < database-sizes.sql
--
-- Reads the server's own table of sizes and nothing else.  The figure is
-- data and indexes together, in whole megabytes, and for InnoDB it is the
-- server's estimate, not a count.
--
-- A WordPress database is usually small beside its uploads.  A large one is
-- most often a plugin's log, or a form plugin keeping every entry.

SELECT table_schema AS database_name,
       ROUND(SUM(data_length + index_length) / 1024 / 1024) AS megabytes,
       COUNT(*) AS tables
  FROM information_schema.tables
 WHERE table_schema NOT IN ('information_schema', 'performance_schema', 'mysql', 'sys')
 GROUP BY table_schema
 ORDER BY megabytes DESC;
