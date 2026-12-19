import { useState } from "react";
import { ReactFlow, Background, Controls } from "@xyflow/react";
import "@xyflow/react/dist/style.css";

function App() {
  const [file, setFile] = useState(null);
  const [nodes, setNodes] = useState([]);
  const [edges, setEdges] = useState([]);
  const [message, setMessage] = useState("");

  async function uploadAndShowGraph() {
    if (!file) {
      setMessage("Pehle ek PDF select karo.");
      return;
    }

    try {
      setMessage("PDF upload aur graph extraction ho raha hai...");

      const formData = new FormData();
      formData.append("file", file);

      const uploadResponse = await fetch(
        "http://127.0.0.1:8000/documents/upload",
        {
          method: "POST",
          body: formData,
        }
      );

      if (!uploadResponse.ok) {
        throw new Error("PDF upload fail hua.");
      }

      const uploadData = await uploadResponse.json();

      const graphResponse = await fetch(
        "http://127.0.0.1:8000/documents/graph",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ document_id: uploadData.document_id }),
        }
      );

      if (!graphResponse.ok) {
        throw new Error("Graph extraction fail hua.");
      }

      const graphData = await graphResponse.json();
      const graph = graphData.graph;

      const flowNodes = graph.nodes.map((node, index) => ({
        id: node.id,
        position: {
          x: (index % 4) * 250,
          y: Math.floor(index / 4) * 150,
        },
        data: { label: `${node.label} (${node.type})` },
      }));

      const flowEdges = graph.edges.map((edge, index) => ({
        id: `${edge.source}-${edge.target}-${index}`,
        source: edge.source,
        target: edge.target,
        label: edge.label,
      }));

      setNodes(flowNodes);
      setEdges(flowEdges);
      setMessage(`Graph loaded: ${flowNodes.length} entities.`);
    } catch (error) {
      setMessage(error.message);
    }
  }

  return (
    <main style={{ padding: "20px", fontFamily: "Arial" }}>
      <h1>Legal Case Graph</h1>

      <input
        type="file"
        accept=".pdf,application/pdf"
        onChange={(event) => setFile(event.target.files[0])}
      />

      <button onClick={uploadAndShowGraph} style={{ marginLeft: "10px" }}>
        Upload PDF and show graph
      </button>

      <p>{message}</p>

      <div style={{ height: "75vh", border: "1px solid #ccc" }}>
        <ReactFlow nodes={nodes} edges={edges} fitView>
          <Background />
          <Controls />
        </ReactFlow>
      </div>
    </main>
  );
}

export default App;