-- Fix RLS policies for notifications
-- Run this in your Supabase SQL editor

-- Drop the problematic INSERT policy
DROP POLICY IF EXISTS "System can insert notifications" ON notifications;

-- Create a more permissive INSERT policy that allows system-level inserts
CREATE POLICY "Allow system and user inserts" 
    ON notifications FOR INSERT 
    WITH CHECK (true);

-- Alternative: If you want more security, use this instead:
-- CREATE POLICY "Allow authenticated inserts" 
--     ON notifications FOR INSERT 
--     TO authenticated
--     WITH CHECK (true);

-- Verify policies are working
SELECT 
    schemaname,
    tablename,
    policyname,
    permissive,
    roles,
    cmd,
    qual,
    with_check
FROM pg_policies 
WHERE tablename = 'notifications';