import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "./api";

export type Provider = "openai" | "anthropic";
export type ProviderKey = { id: string; provider: Provider; last_four: string; created_at: string };

const queryKey = ["provider-keys"];

export function useProviderKeys() {
  return useQuery({ queryKey, queryFn: () => api<ProviderKey[]>("/provider-keys") });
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
