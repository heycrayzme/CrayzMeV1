"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

import { useAuth } from "@/hooks/use-auth";
import type { DiscoveryRecommendationResponse } from "@/lib/discovery/types";

export interface DiscoveryStoreState {
  conversationId: string | null;
  discoveryRequestId: string | null;
  requestVersion: number;
  latestRequestLabel: string | null;
  discoveryResponse: DiscoveryRecommendationResponse | null;
  temporaryOverrides: Record<string, unknown>;
  loading: boolean;
  error: string | null;
}

export interface DiscoveryStoreContextValue extends DiscoveryStoreState {
  beginRequest: (label?: string | null) => number;
  applyDiscoveryResponse: (
    version: number,
    response: DiscoveryRecommendationResponse,
    meta?: {
      conversationId?: string | null;
      temporaryOverrides?: Record<string, unknown>;
      label?: string | null;
    },
  ) => boolean;
  failRequest: (version: number, message: string) => void;
  setConversationMeta: (meta: {
    conversationId?: string | null;
    temporaryOverrides?: Record<string, unknown>;
  }) => void;
  resetDiscoveryState: () => void;
}

const DiscoveryStoreContext = createContext<DiscoveryStoreContextValue | null>(null);

export function DiscoveryProvider({ children }: { children: ReactNode }) {
  const { status, user } = useAuth();
  const requestSeqRef = useRef(0);
  const prevIdentityRef = useRef<string | null>(null);
  const [state, setState] = useState<DiscoveryStoreState>({
    conversationId: null,
    discoveryRequestId: null,
    requestVersion: 0,
    latestRequestLabel: null,
    discoveryResponse: null,
    temporaryOverrides: {},
    loading: false,
    error: null,
  });

  useEffect(() => {
    if (status === "loading") return;
    const nextIdentity = status === "authenticated" && user ? user.id : status;
    if (prevIdentityRef.current !== null && prevIdentityRef.current !== nextIdentity) {
      requestSeqRef.current += 1;
      setState({
        conversationId: null,
        discoveryRequestId: null,
        requestVersion: requestSeqRef.current,
        latestRequestLabel: null,
        discoveryResponse: null,
        temporaryOverrides: {},
        loading: false,
        error: null,
      });
    }
    prevIdentityRef.current = nextIdentity;
  }, [status, user]);

  const beginRequest = useCallback((label?: string | null) => {
    const nextVersion = requestSeqRef.current + 1;
    requestSeqRef.current = nextVersion;
    setState((prev) => ({
      ...prev,
      requestVersion: nextVersion,
      latestRequestLabel: label !== undefined ? label : prev.latestRequestLabel,
      loading: true,
      error: null,
    }));
    return nextVersion;
  }, []);

  const applyDiscoveryResponse = useCallback(
    (
      version: number,
      response: DiscoveryRecommendationResponse,
      meta?: {
        conversationId?: string | null;
        temporaryOverrides?: Record<string, unknown>;
        label?: string | null;
      },
    ) => {
      if (version !== requestSeqRef.current) {
        return false;
      }
      setState((prev) => ({
        ...prev,
        conversationId:
          meta?.conversationId !== undefined ? meta.conversationId : prev.conversationId,
        discoveryRequestId: response.discovery_request_id,
        requestVersion: version,
        latestRequestLabel:
          meta?.label !== undefined
            ? meta.label
            : (response.normalized_intent.understood_activity_label ?? prev.latestRequestLabel),
        discoveryResponse: response,
        temporaryOverrides:
          meta?.temporaryOverrides !== undefined
            ? meta.temporaryOverrides
            : prev.temporaryOverrides,
        loading: false,
        error: null,
      }));
      return true;
    },
    [],
  );

  const failRequest = useCallback((version: number, message: string) => {
    if (version !== requestSeqRef.current) {
      return;
    }
    setState((prev) => ({
      ...prev,
      loading: false,
      error: message,
    }));
  }, []);

  const setConversationMeta = useCallback(
    (meta: { conversationId?: string | null; temporaryOverrides?: Record<string, unknown> }) => {
      setState((prev) => ({
        ...prev,
        conversationId:
          meta.conversationId !== undefined ? meta.conversationId : prev.conversationId,
        temporaryOverrides:
          meta.temporaryOverrides !== undefined
            ? meta.temporaryOverrides
            : prev.temporaryOverrides,
      }));
    },
    [],
  );

  const resetDiscoveryState = useCallback(() => {
    requestSeqRef.current += 1;
    setState({
      conversationId: null,
      discoveryRequestId: null,
      requestVersion: requestSeqRef.current,
      latestRequestLabel: null,
      discoveryResponse: null,
      temporaryOverrides: {},
      loading: false,
      error: null,
    });
  }, []);

  const value = useMemo<DiscoveryStoreContextValue>(
    () => ({
      ...state,
      beginRequest,
      applyDiscoveryResponse,
      failRequest,
      setConversationMeta,
      resetDiscoveryState,
    }),
    [
      state,
      beginRequest,
      applyDiscoveryResponse,
      failRequest,
      setConversationMeta,
      resetDiscoveryState,
    ],
  );

  return (
    <DiscoveryStoreContext.Provider value={value}>{children}</DiscoveryStoreContext.Provider>
  );
}

export function useDiscoveryStore(): DiscoveryStoreContextValue | null {
  return useContext(DiscoveryStoreContext);
}
