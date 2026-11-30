"use client";

import { clearPrivateDiscoveryClientState } from "@/lib/discovery/client";
import { clearGamificationClientCache } from "@/lib/gamification/client";
import { clearJourneyClientCache } from "@/lib/journeys/client";
import { clearGuestOnboardingDraft } from "@/lib/onboarding/client";
import { clearPassportClientCache } from "@/lib/passport/client";
import { claimStoredGrowthAttribution, clearSharingClientCache } from "@/lib/sharing/client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import {
  getRedirectResult,
  onIdTokenChanged,
  signOut as firebaseSignOut,
  type User as FirebaseUser,
} from "firebase/auth";

import { ApiClientError } from "@/lib/api-client";
import {
  bootstrapAccount,
  fetchAuthSession,
  fetchMyProfile,
  notifyLocalLogout,
} from "@/lib/auth/auth-client";
import type { AuthStatus, BootstrapPayload, UserProfile } from "@/lib/auth/auth-types";
import {
  getFirebaseAuth,
  isFirebaseConfigured,
  signInWithGoogle as triggerGoogleSignIn,
} from "@/lib/firebase/client";

export interface AuthContextValue {
  status: AuthStatus;
  firebaseConfigured: boolean;
  user: UserProfile | null;
  firebaseEmail: string | null;
  error: string | null;
  clearError: () => void;
  signInWithGoogle: (options?: {
    consent?: BootstrapPayload;
    forceAccountSelect?: boolean;
  }) => Promise<{ isNewUser: boolean; user: UserProfile } | null>;
  completeRegistration: (
    consent: BootstrapPayload,
  ) => Promise<{ isNewUser: boolean; user: UserProfile } | null>;
  switchGoogleAccount: () => Promise<{ isNewUser: boolean; user: UserProfile } | null>;
  signOut: () => Promise<void>;
  refreshProfile: () => Promise<void>;
  getFreshIdToken: (forceRefresh?: boolean) => Promise<string | null>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

function translateFirebaseError(err: unknown): string {
  const code = (err as { code?: string })?.code;
  if (code === "auth/popup-closed-by-user" || code === "auth/cancelled-popup-request") {
    return "Sign-in was cancelled before completing.";
  }
  if (code === "auth/network-request-failed") {
    return "Network error while contacting Google authentication. Please try again.";
  }
  if (err instanceof ApiClientError) {
    return err.message;
  }
  return "Authentication could not be completed. Please try again.";
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const firebaseConfigured = isFirebaseConfigured();
  const [status, setStatus] = useState<AuthStatus>(
    firebaseConfigured ? "loading" : "unauthenticated",
  );
  const [firebaseUser, setFirebaseUser] = useState<FirebaseUser | null>(null);
  const [user, setUser] = useState<UserProfile | null>(null);
  const [error, setError] = useState<string | null>(null);

  const clearError = useCallback(() => setError(null), []);

  const syncSessionForFirebaseUser = useCallback(async (fbUser: FirebaseUser | null) => {
    setFirebaseUser(fbUser);
    if (!fbUser) {
      setUser(null);
      setStatus("unauthenticated");
      return;
    }

    try {
      const token = await fbUser.getIdToken();
      const session = await fetchAuthSession(token);
      if (session.provisioned && session.user) {
        setUser(session.user);
        setStatus("authenticated");
      } else {
        setUser(null);
        setStatus("needs_registration");
      }
    } catch (err) {
      setUser(null);
      setStatus("unauthenticated");
      setError(translateFirebaseError(err));
    }
  }, []);

  useEffect(() => {
    const auth = getFirebaseAuth();
    if (!auth) {
      setStatus("unauthenticated");
      return;
    }

    void getRedirectResult(auth).catch((err) => {
      setError(translateFirebaseError(err));
    });

    const unsubscribe = onIdTokenChanged(auth, (fbUser) => {
      void syncSessionForFirebaseUser(fbUser);
    });
    return () => unsubscribe();
  }, [syncSessionForFirebaseUser]);

  const getFreshIdToken = useCallback(
    async (forceRefresh = false): Promise<string | null> => {
      if (!firebaseUser) return null;
      return firebaseUser.getIdToken(forceRefresh);
    },
    [firebaseUser],
  );

  const completeRegistration = useCallback(
    async (consent: BootstrapPayload) => {
      if (!firebaseUser) {
        setError("Please sign in with Google first.");
        return null;
      }
      setError(null);
      try {
        const token = await firebaseUser.getIdToken(true);
        const res = await bootstrapAccount(token, consent);
        void claimStoredGrowthAttribution(token).catch(() => undefined);
        setUser(res.user);
        setStatus("authenticated");
        return { isNewUser: res.is_new_user, user: res.user };
      } catch (err) {
        setError(translateFirebaseError(err));
        return null;
      }
    },
    [firebaseUser],
  );

  const signInWithGoogle = useCallback(
    async (options?: { consent?: BootstrapPayload; forceAccountSelect?: boolean }) => {
      const auth = getFirebaseAuth();
      if (!auth) {
        setError(
          "Firebase Google sign-in is not configured yet for this environment. See backend/docs/FIREBASE_SETUP.md.",
        );
        return null;
      }

      setError(null);
      try {
        const cred = await triggerGoogleSignIn(auth, {
          forceAccountSelect: options?.forceAccountSelect,
        });
        if (!cred) {
          return null;
        }
        const token = await cred.user.getIdToken(true);
        if (options?.consent) {
          const res = await bootstrapAccount(token, options.consent);
          void claimStoredGrowthAttribution(token).catch(() => undefined);
          setFirebaseUser(cred.user);
          setUser(res.user);
          setStatus("authenticated");
          return { isNewUser: res.is_new_user, user: res.user };
        }

        const session = await fetchAuthSession(token);
        setFirebaseUser(cred.user);
        if (session.provisioned && session.user) {
          const res = await bootstrapAccount(token, {
            terms_accepted: true,
            terms_version: session.user.terms_accepted_version || "v1-draft",
            privacy_acknowledged: true,
            privacy_version: session.user.privacy_acknowledged_version || "v1-draft",
            adult_eligibility_confirmed: true,
            marketing_consent: session.user.marketing_consent,
          });
          void claimStoredGrowthAttribution(token).catch(() => undefined);
          setUser(res.user);
          setStatus("authenticated");
          return { isNewUser: res.is_new_user, user: res.user };
        }

        setUser(null);
        setStatus("needs_registration");
        return null;
      } catch (err) {
        setError(translateFirebaseError(err));
        return null;
      }
    },
    [],
  );

  const signOut = useCallback(async () => {
    const auth = getFirebaseAuth();
    const currentUser = firebaseUser;
    setUser(null);
    setError(null);
    setStatus("unauthenticated");
    clearPrivateDiscoveryClientState();
    clearJourneyClientCache();
    clearPassportClientCache();
    clearGamificationClientCache();
    clearGuestOnboardingDraft();
    clearSharingClientCache();
    try {
      if (currentUser) {
        const token = await currentUser.getIdToken();
        await notifyLocalLogout(token).catch(() => undefined);
      }
      if (auth) {
        await firebaseSignOut(auth);
      }
    } catch {
      // Local state is already cleared.
    }
  }, [firebaseUser]);

  const switchGoogleAccount = useCallback(async () => {
    await signOut();
    return signInWithGoogle({ forceAccountSelect: true });
  }, [signInWithGoogle, signOut]);

  const refreshProfile = useCallback(async () => {
    if (!firebaseUser) return;
    const token = await firebaseUser.getIdToken();
    const fresh = await fetchMyProfile(token);
    setUser(fresh);
  }, [firebaseUser]);

  const value = useMemo<AuthContextValue>(
    () => ({
      status,
      firebaseConfigured,
      user,
      firebaseEmail: firebaseUser?.email ?? user?.email ?? null,
      error,
      clearError,
      signInWithGoogle,
      completeRegistration,
      switchGoogleAccount,
      signOut,
      refreshProfile,
      getFreshIdToken,
    }),
    [
      status,
      firebaseConfigured,
      user,
      firebaseUser,
      error,
      clearError,
      signInWithGoogle,
      completeRegistration,
      switchGoogleAccount,
      signOut,
      refreshProfile,
      getFreshIdToken,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuthContext(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuthContext must be used inside AuthProvider.");
  }
  return ctx;
}
