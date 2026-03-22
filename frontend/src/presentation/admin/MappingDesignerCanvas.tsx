import { useCallback, useEffect, useMemo, useState } from "react"
import {
  Background,
  Controls,
  ReactFlow,
  addEdge,
  applyEdgeChanges,
  applyNodeChanges,
  Handle,
  Position,
  type Edge,
  type Node,
  type OnConnect,
  type OnEdgesChange,
  type OnNodesChange,
  Panel
} from "@xyflow/react"
import "@xyflow/react/dist/style.css"
import { Database, ArrowRightLeft, FileDown, Plus } from "lucide-react"

import type { components } from "../../shared/api-types.generated"

type TransformationStepRequest = components["schemas"]["TransformationStepRequest"]
type PipelineDefinitionRequest = components["schemas"]["PipelineDefinitionRequest"]

interface MappingDesignerCanvasProps {
  sourceId: string
  sourceName: string
  targetId: string
  targetName: string
  initialTransformations: TransformationStepRequest[]
  initialPipeline: PipelineDefinitionRequest
  onChange: (transformations: TransformationStepRequest[], pipeline: PipelineDefinitionRequest) => void
}

// Custom Nodes
const NodeWrapper = ({ title, subtitle, icon: Icon, type, children }: any) => (
  <div className={`canvas-node canvas-node-${type}`}>
    <div className="canvas-node-header">
      <div className="canvas-node-icon"><Icon size={16} /></div>
      <div className="canvas-node-title">
        <strong>{title}</strong>
        <span>{subtitle}</span>
      </div>
    </div>
    {children}
  </div>
)

const SourceNode = ({ data }: any) => (
  <NodeWrapper title={data.name || "Source"} subtitle={data.id || "source"} icon={Database} type="source">
    <Handle type="source" position={Position.Right} />
  </NodeWrapper>
)

const TargetNode = ({ data }: any) => (
  <NodeWrapper title={data.name || "Target"} subtitle={data.id || "target"} icon={FileDown} type="target">
    <Handle type="target" position={Position.Left} />
  </NodeWrapper>
)

const TransformationNode = ({ data }: any) => (
  <NodeWrapper title={data.label || "Transformation"} subtitle={data.id} icon={ArrowRightLeft} type="transformation">
    <Handle type="target" position={Position.Left} />
    <Handle type="source" position={Position.Right} />
  </NodeWrapper>
)

const nodeTypes = {
  source: SourceNode,
  target: TargetNode,
  transformation: TransformationNode
}

export function MappingDesignerCanvas({
  sourceId,
  sourceName,
  targetId,
  targetName,
  initialTransformations,
  initialPipeline,
  onChange
}: MappingDesignerCanvasProps) {
  const [nodes, setNodes] = useState<Node[]>([])
  const [edges, setEdges] = useState<Edge[]>([])

  // Initialize from props only once or when source/target IDs change radically
  useEffect(() => {
    const newNodes: Node[] = []
    const newEdges: Edge[] = []

    let sourceNodeId = sourceId || "source-id"
    let targetNodeId = targetId || "target-id"

    // Add Source
    newNodes.push({
      id: sourceNodeId,
      type: "source",
      position: { x: 50, y: 150 },
      data: { id: sourceNodeId, name: sourceName },
      deletable: false
    })

    // Add Target
    newNodes.push({
      id: targetNodeId,
      type: "target",
      position: { x: 600, y: 150 },
      data: { id: targetNodeId, name: targetName },
      deletable: false
    })

    // Add Transformations
    initialTransformations.forEach((t, i) => {
      newNodes.push({
        id: t.id,
        type: "transformation",
        position: { x: 250 + (i * 150), y: 150 + (i % 2 === 0 ? -50 : 50) },
        data: { id: t.id, label: t.transformer_type, options: t.options },
      })
    })

    // Add Edges
    if (initialPipeline && initialPipeline.links) {
      initialPipeline.links.forEach((l, i) => {
        newEdges.push({
          id: `e-${l.source_node_id}-${l.target_node_id}`,
          source: l.source_node_id,
          target: l.target_node_id,
          type: 'smoothstep',
          animated: true,
        })
      })
    }

    setNodes(newNodes)
    setEdges(newEdges)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sourceId, targetId]) // Intentionally not including other deps to avoid overwriting user edits

  const onNodesChange: OnNodesChange = useCallback(
    (changes) => setNodes((nds) => applyNodeChanges(changes, nds)),
    [setNodes]
  )
  const onEdgesChange: OnEdgesChange = useCallback(
    (changes) => setEdges((eds) => applyEdgeChanges(changes, eds)),
    [setEdges]
  )
  const onConnect: OnConnect = useCallback(
    (connection) => setEdges((eds) => addEdge({ ...connection, type: 'smoothstep', animated: true }, eds)),
    [setEdges]
  )

  const addTransformation = () => {
    const id = `t-${Date.now()}`
    setNodes((nds) => [
      ...nds,
      {
        id,
        type: "transformation",
        position: { x: 300, y: 200 },
        data: { id, label: "json", options: {} }
      }
    ])
  }

  // Sync to parent when nodes/edges change
  useEffect(() => {
    const transformations: TransformationStepRequest[] = nodes
      .filter(n => n.type === "transformation")
      .map(n => ({
        id: n.data.id as string,
        transformer_type: n.data.label as string,
        options: n.data.options as Record<string, unknown>
      }))

    const pipelineNodes: components["schemas"]["PipelineNodeRequest"][] = nodes.map(n => ({
      id: n.id,
      node_type: n.type as "source" | "transformation" | "target",
      label: (n.data.name as string) || (n.data.label as string) || n.id
    }))

    const pipelineLinks: components["schemas"]["PipelineLinkRequest"][] = edges.map(e => ({
      source_node_id: e.source,
      target_node_id: e.target
    }))

    onChange(transformations, { nodes: pipelineNodes, links: pipelineLinks })
  }, [nodes, edges, onChange])

  return (
    <div className="canvas-container">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        nodeTypes={nodeTypes}
        fitView
        colorMode="dark"
      >
        <Background gap={16} color="#ffffff10" />
        <Controls />
        <Panel position="top-right">
          <button type="button" className="canvas-btn" onClick={addTransformation}>
            <Plus size={16} /> Add Transformation
          </button>
        </Panel>
      </ReactFlow>
    </div>
  )
}
