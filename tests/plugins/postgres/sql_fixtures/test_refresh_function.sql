CREATE OR REPLACE FUNCTION test_refresh_function(multiplier INTEGER DEFAULT 1)
RETURNS TABLE (id INTEGER, name TEXT, value INTEGER)
LANGUAGE sql AS $$
    SELECT n, 'row-' || n::TEXT, n * multiplier
    FROM generate_series(1, 3) AS n;
$$;
