import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { useWorkspace } from "../hooks/useWorkspace";
import type { Analysis } from "../types";
import { Card, Empty } from "./ui";

export function NeedAnalysis({ children }: { children: (a: Analysis) => ReactNode }) {
  const { analysis } = useWorkspace();
  if (!analysis) return <Card><Empty text="No analysis yet. Upload a dataset or load the labelled demo data."><Link className="btn" to="/datasets">Open Dataset Manager</Link></Empty></Card>;
  return <>{children(analysis)}</>;
}
