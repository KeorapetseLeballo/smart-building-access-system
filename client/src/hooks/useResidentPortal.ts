import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api";

export type ResidentMetrics = {
  activeInvitations: number;
  visitorsInside: number;
  invitationsRemainingToday: number;
  dailyCap: number;
  buildings: Array<{
    id: string;
    name: string;
    unitNumber: string;
    maxVisitorStayDays?: number;
    deliveryValidityMinutes?: number;
  }>;
};

export type InvitationRow = {
  id: string;
  status: string;
  invitationType: string;
  visitor: { fullName: string; phone: string | null };
  building: { name: string };
  validFrom: string;
  expiresAt: string;
};

export function useResidentPortal() {
  const [metrics, setMetrics] = useState<ResidentMetrics | null>(null);
  const [invitations, setInvitations] = useState<InvitationRow[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const [m, list] = await Promise.all([
        api<ResidentMetrics>("/resident/metrics/"),
        api<InvitationRow[]>("/invitations/?scope=active"),
      ]);
      setMetrics(m);
      setInvitations(list);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return { metrics, invitations, error, setError, loading, refresh };
}
