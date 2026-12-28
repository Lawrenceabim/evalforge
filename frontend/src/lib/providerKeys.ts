import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "./api";

export type Provider = "openai" | "anthropic" | "documind";
export type ProviderKey = { id: string; provider: Provider; last_four: string; created_at: string };

const queryKey = ["provider-keys"];

export function useProviderKeys() {
  return useQuery({ queryKey, queryFn: () => api<ProviderKey[]>("/provider-keys") });
}

/** What this server can call. DocuMind is only in the list if the operator connected one. */
export function useAvailableProviders(): Provider[] {
  const available = useQuery({
    queryKey: [...queryKey, "available"],
    queryFn: () => api<Provider[]>("/provider-keys/available"),
    staleTime: Infinity,
  });
  return available.data ?? ["anthropic", "openai"];
}

export function useSaveProviderKey() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: { provider: Provider; api_key: string }) =>
      api<ProviderKey>("/provider-keys", { method: "PUT", body: JSON.stringify(body) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey }),
  });
}

export function useDeleteProviderKey() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api<void>(`/provider-keys/${id}`, { method: "DELETE" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey }),
  });
}
