import { createClient } from '@supabase/supabase-js';

const supabaseUrl = 'https://yrfrvxeqoqafdxqdlpbc.supabase.co';
const supabaseKey = process.env.NEXT_PUBLIC_SUPABASE_KEY || 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InlyZnJ2eGVxb3FhZmR4cWRscGJjIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTIwODk1MjQsImV4cCI6MjA2NzY2NTUyNH0.siFilz5cXgYCf7lLcRCe_0rib3f8_hdKZ63J0HXEsvI';

export const supabase = createClient(supabaseUrl, supabaseKey); 