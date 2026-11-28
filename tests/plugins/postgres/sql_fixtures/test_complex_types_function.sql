CREATE OR REPLACE FUNCTION test_complex_types_function()
RETURNS TABLE (
    id INTEGER,
    created_at TIMESTAMP WITH TIME ZONE,
    price NUMERIC(10, 2),
    is_active BOOLEAN,
    tags TEXT[],
    metadata JSONB
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        1,
        '2024-01-01 10:00:00+00'::TIMESTAMP WITH TIME ZONE,
        99.99::NUMERIC(10, 2),
        TRUE,
        ARRAY['tag1', 'tag2']::TEXT[],
        '{"key": "value1"}'::JSONB
    UNION ALL
    SELECT
        2,
        '2024-02-01 15:30:00+00'::TIMESTAMP WITH TIME ZONE,
        149.50::NUMERIC(10, 2),
        FALSE,
        ARRAY['tag3']::TEXT[],
        '{"key": "value2", "count": 42}'::JSONB;
END;
$$ LANGUAGE plpgsql IMMUTABLE;
