CREATE OR REPLACE FUNCTION test_json_array_function()
RETURNS JSON
LANGUAGE SQL IMMUTABLE AS $$
    SELECT '[
        {"id": 1, "name": "first", "value": 100},
        {"id": 2, "name": "second", "value": 200},
        {"id": 3, "name": "third", "value": 300}
    ]'::JSON;
$$;
