import React, { useMemo } from 'react';
import ReactFlow, { Background, Controls, MiniMap } from 'reactflow';
import 'reactflow/dist/style.css';

export default function TraceabilityGraph({ projectTitle, requirements = [], evidence = [] }) {
  const { nodes, edges } = useMemo(() => {
    const rootNode = {
      id: 'project-root',
      sourcePosition: 'right',
      data: { label: projectTitle || 'Project Request' },
      position: { x: 0, y: 0 },
      style: {
        background: '#0B132B',
        color: '#FFFFFF',
        border: '2px solid #14B8A6',
        borderRadius: 10,
        padding: 10,
        fontWeight: 600,
      },
    };

    const rowOf = Object.fromEntries(requirements.map((req, idx) => [req.id, idx]));
    let looseRow = requirements.length;

    const reqNodes = requirements.map((req, idx) => {
      const bg =
        req.category === 'confirmed'
          ? '#ECFDF5'
          : req.category === 'unclear'
          ? '#FFFBEB'
          : '#FFF1F2';
      const border =
        req.category === 'confirmed'
          ? '#14B8A6'
          : req.category === 'unclear'
          ? '#F59E0B'
          : '#F43F5E';

      return {
        id: `req-${req.id}`,
        sourcePosition: 'right',
        targetPosition: 'left',
        data: { label: `[${req.category.toUpperCase()}] ${req.title}` },
        position: { x: 260, y: idx * 80 },
        style: {
          background: bg,
          border: `1.5px solid ${border}`,
          borderRadius: 8,
          padding: 8,
          width: 210,
          fontSize: 12,
        },
      };
    });

    const evNodes = evidence.map((ev) => ({
      id: `ev-${ev.id}`,
      targetPosition: 'left',
      data: { label: `"${ev.quote_text.slice(0, 60)}${ev.quote_text.length > 60 ? '...' : ''}"` },
      position: { x: 540, y: (rowOf[ev.requirement_id] ?? looseRow++) * 80 },
      style: {
        background: '#FAF9F6',
        border: '1px solid #94A3B8',
        borderRadius: 8,
        padding: 8,
        width: 210,
        fontSize: 11,
      },
    }));

    const reqEdges = requirements.map((req) => ({
      id: `e-root-${req.id}`,
      source: 'project-root',
      target: `req-${req.id}`,
      animated: req.category === 'unclear',
    }));

    const evEdges = evidence
      .filter((ev) => ev.requirement_id in rowOf)
      .map((ev) => ({
        id: `e-req-ev-${ev.id}`,
        source: `req-${ev.requirement_id}`,
        target: `ev-${ev.id}`,
      }));

    return {
      nodes: [rootNode, ...reqNodes, ...evNodes],
      edges: [...reqEdges, ...evEdges],
    };
  }, [projectTitle, requirements, evidence]);

  // Fitting dozens of rows into the frame makes them unreadable, so start zoomed in at the top.
  const viewport =
    requirements.length > 5 ? { defaultViewport: { x: 20, y: 20, zoom: 0.8 } } : { fitView: true };

  return (
    <div className="h-80 w-full rounded-xl border border-slate-200 bg-white overflow-hidden">
      <ReactFlow nodes={nodes} edges={edges} {...viewport}>
        <Background color="#E2E8F0" gap={16} />
        <Controls />
        <MiniMap />
      </ReactFlow>
    </div>
  );
}
