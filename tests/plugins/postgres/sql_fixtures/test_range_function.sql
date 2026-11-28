CREATE OR REPLACE FUNCTION test_range_function(
    min_value INTEGER,
    max_value INTEGER
)
RETURNS TABLE (
    id INTEGER,
    name TEXT,
    value INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 1, 'low'::TEXT, 50
    WHERE 50 BETWEEN min_value AND max_value
    UNION ALL
    SELECT 2, 'medium'::TEXT, 150
    WHERE 150 BETWEEN min_value AND max_value
    UNION ALL
    SELECT 3, 'high'::TEXT, 250
    WHERE 250 BETWEEN min_value AND max_value;
END;
$$ LANGUAGE plpgsql IMMUTABLE;
