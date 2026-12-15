const KEY = "gatepass_security_building_id";

export function getRememberedBuildingId(): string {
  return localStorage.getItem(KEY) ?? "";
}

export function rememberBuildingId(buildingId: string) {
  if (buildingId) {
    localStorage.setItem(KEY, buildingId);
  } else {
    localStorage.removeItem(KEY);
  }
}
