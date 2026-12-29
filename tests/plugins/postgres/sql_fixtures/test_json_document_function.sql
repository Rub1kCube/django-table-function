CREATE OR REPLACE FUNCTION test_json_document_function(document_version INTEGER DEFAULT 1)
RETURNS JSONB
LANGUAGE SQL IMMUTABLE AS $$
    SELECT jsonb_build_object(
        'version', document_version,
        'value', 10.5,
        'items', '[
            {"id": 1, "value": 1.5, "active": true, "label": "first"},
            {"id": 2, "value": 2.5, "active": false, "label": null}
        ]'::JSONB,
        'tags', '["alpha", "beta", null]'::JSONB,
        'empty', '[]'::JSONB,
        'nullable', NULL
    );
$$;
