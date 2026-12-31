import { createContext, useContext } from "react";
import type { Analysis, User } from "../types";

export interface Workspace {
  user: User; analyses: Analysis[]; analysis: Analysis | null; select: (id: number) => void;
  refresh: () => Promise<void>; logout: () => void;
}
export const WorkspaceContext = createContext<Workspace | null>(null);
export function useWorkspace() {
  const w = useContext(WorkspaceContext);
  if (!w) throw new Error("WorkspaceContext missing");
  return w;
}
