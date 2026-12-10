import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, ApiError } from "./api";

export type User = { id: string; email: string; created_at: string };
type Credentials = { email: string; password: string };

export function useMe() {
  return useQuery({
    queryKey: ["me"],
    queryFn: async () => {
      try {
        return await api<User>("/auth/me");
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) return null;
        throw error;
      }
    },
  });
}

function useAuthMutation(path: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (credentials: Credentials) =>
      api<User>(path, { method: "POST", body: JSON.stringify(credentials) }),
    onSuccess: (user) => queryClient.setQueryData(["me"], user),
  });
}

export const useLogin = () => useAuthMutation("/auth/login");
export const useRegister = () => useAuthMutation("/auth/register");

export function useLogout() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => api<void>("/auth/logout", { method: "POST" }),
    onSuccess: () => {
      queryClient.setQueryData(["me"], null);
      queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== "me" });
    },
  });
}
