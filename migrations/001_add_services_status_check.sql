-- Keep service statuses aligned with the API/service layer.
-- Safe to run more than once.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'services_status_check'
          AND conrelid = 'services'::regclass
    ) THEN
        ALTER TABLE services
            ADD CONSTRAINT services_status_check
            CHECK (status IN ('unknown', 'active', 'offline'));
    END IF;
END
$$;
