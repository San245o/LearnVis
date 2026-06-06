/**
 * Configuration for API endpoints
 * Uses environment variables for deployment flexibility
 */

export const config = {
  // Backend API URL - set via NEXT_PUBLIC_BACKEND_URL in Railway
  backendUrl: process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000',

  // Supabase config (already in supabase.ts, but here for reference)
  supabaseUrl: process.env.NEXT_PUBLIC_SUPABASE_URL || '',
  supabaseAnonKey: process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || '',
} as const;

// Helper to build API URLs
export const apiUrl = (path: string) => {
  const base = config.backendUrl.replace(/\/$/, ''); // Remove trailing slash
  const cleanPath = path.startsWith('/') ? path : `/${path}`;
  return `${base}${cleanPath}`;
};
