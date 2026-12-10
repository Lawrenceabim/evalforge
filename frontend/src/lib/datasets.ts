import { useInfiniteQuery, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "./api";

export type Dataset = { id: string; name: string; description: string; created_at: string };
export type Version = { id: string; version: number; item_count: number; created_at: string };
export type Item = {
  id: string;
  position: number;
  input: Record<string, unknown>;
  expected: unknown;
  metadata: Record<string, unknown>;
};
type ItemPage = { items: Item[]; next_cursor: number | null };

export function useDatasets() {
  return useQuery({ queryKey: ["datasets"], queryFn: () => api<Dataset[]>("/datasets") });
}

export function useDataset(id: string) {
  return useQuery({ queryKey: ["datasets", id], queryFn: () => api<Dataset>(`/datasets/${id}`) });
}

export function useVersions(id: string) {
  return useQuery({
    queryKey: ["datasets", id, "versions"],
    queryFn: () => api<Version[]>(`/datasets/${id}/versions`),
  });
}

export function useItems(id: string, version: number | undefined) {
  return useInfiniteQuery({
    queryKey: ["datasets", id, "versions", version, "items"],
    queryFn: ({ pageParam }) => {
      const after = pageParam === null ? "" : `&after=${pageParam}`;
      return api<ItemPage>(`/datasets/${id}/versions/${version}/items?limit=50${after}`);
    },
    initialPageParam: null as number | null,
    getNextPageParam: (lastPage) => lastPage.next_cursor,
    enabled: version !== undefined,
  });
}

export function useCreateDataset() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: { name: string; description: string }) =>
      api<Dataset>("/datasets", { method: "POST", body: JSON.stringify(body) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["datasets"] }),
  });
}

export function useUploadVersion(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return api<Version>(`/datasets/${id}/versions`, { method: "POST", body: form });
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["datasets", id, "versions"] }),
  });
}
