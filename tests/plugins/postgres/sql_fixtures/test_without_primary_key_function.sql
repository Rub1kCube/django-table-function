CREATE OR REPLACE FUNCTION test_without_primary_key_function()
RETURNS TABLE (
    name TEXT,
    value INTEGER
) AS $$
    VALUES ('first', 100), ('second', 200), ('third', 300);
$$ LANGUAGE sql;
