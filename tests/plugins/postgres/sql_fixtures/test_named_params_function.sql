CREATE OR REPLACE FUNCTION test_named_params_function(
    filter_name TEXT DEFAULT '%',
    min_count INTEGER DEFAULT 0
)
RETURNS TABLE (
    id INTEGER,
    item_name TEXT,
    count INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 1, 'apple'::TEXT, 5
    WHERE 'apple' LIKE filter_name AND 5 >= min_count
    UNION ALL
    SELECT 2, 'banana'::TEXT, 10
    WHERE 'banana' LIKE filter_name AND 10 >= min_count
    UNION ALL
    SELECT 3, 'apricot'::TEXT, 15
    WHERE 'apricot' LIKE filter_name AND 15 >= min_count;
END;
$$ LANGUAGE plpgsql IMMUTABLE;
