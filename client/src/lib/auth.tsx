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
  api,
  login as apiLogin,
  logoutAuth,
  type Role,
  type User,
} from "./api";

type AuthContextValue = {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  logout: () => void;
  homePath: string;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function homePathForRole(role: Role) {
  if (role === "PLATFORM_SUPER_ADMIN") return "/platform";
  if (role === "ADMIN") return "/admin";
  if (role === "BUILDING_MANAGER") return "/manager";
  if (role === "SECURITY") return "/security";
  return "/resident";
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    function loadFromToken() {
      const token = localStorage.getItem("gatepass_access");
      if (!token) {
        if (!cancelled) {
          setUser(null);
          setLoading(false);
        }
        return;
      }
      setLoading(true);
      api<User>("/auth/me/")
        .then((next) => {
          if (!cancelled) setUser(next);
        })
        .catch(() => {
          void logoutAuth();
          if (!cancelled) setUser(null);
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    }

    loadFromToken();

    // Keep role/token in sync when another tab signs in or out.
    function onStorage(event: StorageEvent) {
      if (event.key === "gatepass_access" || event.key === null) {
        loadFromToken();
      }
    }
    window.addEventListener("storage", onStorage);
    return () => {
      cancelled = true;
      window.removeEventListener("storage", onStorage);
    };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const next = await apiLogin(email, password);
    setUser(next);
    return next;
  }, []);

  const logout = useCallback(() => {
    void logoutAuth();
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({
      user,
      loading,
      login,
      logout,
      homePath: user ? homePathForRole(user.role) : "/login",
    }),
    [user, loading, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
