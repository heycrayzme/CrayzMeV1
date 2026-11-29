"use client";

import { useAuthContext } from "@/lib/auth/auth-provider";

export function useAuth() {
  return useAuthContext();
}
