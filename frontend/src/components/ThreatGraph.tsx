import cytoscape from "cytoscape";
import { useEffect, useRef } from "react";
import type { GraphData } from "../types";

const EDGE_COLORS: Record<string, string> = { follow: "#334a7d", interaction: "#8b5cf6", shared_content: "#22d3ee" };

export function ThreatGraph({ data, height = 460, onSelect }: { data: GraphData; height?: number; onSelect: (id: string) => void }) {
  const box = useRef<HTMLDivElement>(null);
  const select = useRef(onSelect);
  select.current = onSelect;
  useEffect(() => {
    if (!box.current) return;
    const cy = cytoscape({
      container: box.current,
      elements: [...data.nodes, ...data.edges],
      style: [
        { selector: "node", style: {
          "background-color": (n: cytoscape.NodeSingular) => { const r = n.data("risk"); return r >= 0.75 ? "#f43f5e" : r >= 0.55 ? "#fb923c" : r >= 0.35 ? "#facc15" : "#3b82f6"; },
          width: (n: cytoscape.NodeSingular) => 12 + 26 * n.data("risk"), height: (n: cytoscape.NodeSingular) => 12 + 26 * n.data("risk"),
          "border-width": 2, "border-color": "#0e1427" } },
        { selector: "node:selected", style: { label: "data(label)", color: "#fff", "font-size": 12, "border-color": "#22d3ee", "border-width": 4 } },
        { selector: "edge", style: { width: 1, "line-color": (e: cytoscape.EdgeSingular) => EDGE_COLORS[e.data("kind")] ?? "#334a7d", opacity: 0.45, "curve-style": "haystack" } },
      ],
      layout: { name: "cose", animate: false, randomize: true, nodeRepulsion: () => 9000, idealEdgeLength: () => 70 },
    });
    cy.on("tap", "node", (e) => select.current(e.target.id()));
    return () => cy.destroy();
  }, [data]);
  return (
    <div>
      <div ref={box} data-testid="graph" style={{ height }} className="w-full rounded-xl border border-edge bg-ink/70" />
      <div className="mt-2 flex flex-wrap gap-4 text-xs text-slate-400">
        {Object.entries(EDGE_COLORS).map(([k, c]) => <span key={k} className="flex items-center gap-1"><i className="h-0.5 w-4" style={{ background: c }} />{k.replace("_", " ")}</span>)}
        <span>Node size and colour show risk. Click a node to investigate.{data.truncated ? " View limited to the highest-risk accounts." : ""}</span>
      </div>
    </div>
  );
}
