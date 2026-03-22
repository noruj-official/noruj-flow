import { useCallback, useEffect, useState } from "react"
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
import { Play, Square, Settings, Plus } from "lucide-react"

import type { components } from "../../shared/api-types.generated"

type WorkflowTaskRequest = components["schemas"]["WorkflowTaskRequest"]

interface WorkflowDesignerCanvasProps {
  initialTasks: WorkflowTaskRequest[]
  mappings: { id: string; name: string }[]
  onChange: (tasks: WorkflowTaskRequest[]) => void
}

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

const StartNode = ({ data }: any) => (
  <NodeWrapper title="Start" subtitle={data.id} icon={Play} type="start">
    <Handle type="source" position={Position.Right} />
  </NodeWrapper>
)

const EndNode = ({ data }: any) => (
  <NodeWrapper title="End" subtitle={data.id} icon={Square} type="end">
    <Handle type="target" position={Position.Left} />
  </NodeWrapper>
)

const TaskNode = ({ data }: any) => (
  <NodeWrapper title={data.mapping_id || "Task"} subtitle={data.id} icon={Settings} type="task">
    <Handle type="target" position={Position.Left} />
    <Handle type="source" position={Position.Right} />
  </NodeWrapper>
)

const nodeTypes = {
  start: StartNode,
  end: EndNode,
  task: TaskNode
}

export function WorkflowDesignerCanvas({
  initialTasks,
  mappings,
  onChange
}: WorkflowDesignerCanvasProps) {
  const [nodes, setNodes] = useState<Node[]>([])
  const [edges, setEdges] = useState<Edge[]>([])

  useEffect(() => {
    const newNodes: Node[] = []
    const newEdges: Edge[] = []

    initialTasks.forEach((t, i) => {
      let type = "task"
      if (t.task_type === "start") type = "start"
      if (t.task_type === "end") type = "end"

      // Position logic heuristically
      const x = type === "start" ? 50 : type === "end" ? 600 : 250 + (i * 150)
      const y = 200

      newNodes.push({
        id: t.id,
        type,
        position: { x, y },
        data: { id: t.id, mapping_id: t.mapping_id, session_context: t.session_context },
        deletable: type === "task"
      })

      const nextIds = t.next_task_ids || []
      nextIds.forEach((nextId: string) => {
        newEdges.push({
          id: `e-${t.id}-${nextId}`,
          source: t.id,
          target: nextId,
          type: 'smoothstep',
          animated: true,
        })
      })
    })

    if (newNodes.length === 0) {
      newNodes.push({ id: "task-start", type: "start", position: { x: 50, y: 200 }, data: { id: "task-start" }, deletable: false })
      newNodes.push({ id: "task-end", type: "end", position: { x: 500, y: 200 }, data: { id: "task-end" }, deletable: false })
    }

    setNodes(newNodes)
    setEdges(newEdges)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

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

  const addTask = () => {
    const id = `task-${Date.now()}`
    setNodes((nds) => [
      ...nds,
      {
        id,
        type: "task",
        position: { x: 300, y: 200 },
        data: { id, mapping_id: mappings[0]?.id || "", session_context: {} }
      }
    ])
  }

  // Sync to parent
  useEffect(() => {
    const tasks: WorkflowTaskRequest[] = nodes.map(n => {
      const taskEdges = edges.filter(e => e.source === n.id)
      return {
        id: n.id,
        task_type: n.type as "start" | "end" | "mapping",
        mapping_id: n.data.mapping_id as string | null,
        next_task_ids: taskEdges.map(e => e.target),
        session_context: (n.data.session_context as Record<string, unknown>) || {}
      }
    })
    onChange(tasks)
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
          <button type="button" className="canvas-btn" onClick={addTask}>
            <Plus size={16} /> Add Mapping Task
          </button>
        </Panel>
      </ReactFlow>
    </div>
  )
}
