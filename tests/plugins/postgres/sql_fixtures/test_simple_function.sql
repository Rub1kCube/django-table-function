CREATE OR REPLACE FUNCTION test_simple_function()
RETURNS TABLE (
    id INTEGER,
    name TEXT,
    value INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 1, 'first'::TEXT, 100
    UNION ALL
    SELECT 2, 'second'::TEXT, 200
    UNION ALL
    SELECT 3, 'third'::TEXT, 300;
END;
$$ LANGUAGE plpgsql IMMUTABLE;
