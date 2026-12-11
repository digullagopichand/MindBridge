import React, { createContext, useContext, useEffect, useState } from "react";
import api from "../services/api";
import { AuthResponse, University, User } from "../types";

interface AuthContextValue {
  user: User | null;
  university: University | null;
  providerId: number | null;
  staffVerificationStatus: string | null;
  departmentId: number | null;
  departmentName: string | null;
  permissions: Record<string, boolean>;
  loading: boolean;
  login: (email: string, password: string, universityCode?: string) => Promise<AuthResponse>;
  registerStudent: (payload: Record<string, unknown>) => Promise<AuthResponse>;
  changePassword: (currentPassword: string, newPassword: string) => Promise<AuthResponse>;
  logout: () => Promise<void>;
  refreshMe: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [university, setUniversity] = useState<University | null>(null);
  const [providerId, setProviderId] = useState<number | null>(null);
  const [staffVerificationStatus, setStaffVerificationStatus] = useState<string | null>(null);
  const [departmentId, setDepartmentId] = useState<number | null>(null);
  const [departmentName, setDepartmentName] = useState<string | null>(null);
  const [permissions, setPermissions] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(true);

  const applyAuth = (data: AuthResponse) => {
    localStorage.setItem("mindbridge_token", data.access_token);
    setUser(data.user);
    setUniversity(data.university);
    setProviderId(data.provider_id ?? null);
    setStaffVerificationStatus(data.staff_verification_status ?? null);
    setDepartmentId(data.department_id ?? null);
    setDepartmentName(data.department_name ?? null);
    setPermissions(data.permissions ?? {});
  };

  const clearAuth = () => {
    localStorage.removeItem("mindbridge_token");
    setUser(null);
    setUniversity(null);
    setProviderId(null);
    setStaffVerificationStatus(null);
    setDepartmentId(null);
    setDepartmentName(null);
    setPermissions({});
  };

  const refreshMe = async () => {
    const token = localStorage.getItem("mindbridge_token");
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get<AuthResponse>("/api/auth/me");
      applyAuth(data);
    } catch {
      clearAuth();
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshMe();
    const handleUnauthorized = () => {
      clearAuth();
    };
    window.addEventListener("mindbridge:unauthorized", handleUnauthorized);
    return () => window.removeEventListener("mindbridge:unauthorized", handleUnauthorized);
  }, []);

  const login = async (email: string, password: string, universityCode?: string) => {
    const { data } = await api.post<AuthResponse>("/api/auth/login", {
      email,
      password,
      university_code: universityCode || undefined,
    });
    applyAuth(data);
    return data;
  };

  const registerStudent = async (payload: Record<string, unknown>) => {
    const { data } = await api.post<AuthResponse>("/api/auth/register", payload);
    applyAuth(data);
    return data;
  };

  const changePassword = async (currentPassword: string, newPassword: string) => {
    const { data } = await api.post<AuthResponse>("/api/auth/change-password", {
      current_password: currentPassword,
      new_password: newPassword,
    });
    applyAuth(data);
    return data;
  };

  const logout = async () => {
    try {
      await api.post("/api/auth/logout");
    } catch {
      // Stateless token cleanup still proceeds
    }
    clearAuth();
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        university,
        providerId,
        staffVerificationStatus,
        departmentId,
        departmentName,
        permissions,
        loading,
        login,
        registerStudent,
        changePassword,
        logout,
        refreshMe,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
