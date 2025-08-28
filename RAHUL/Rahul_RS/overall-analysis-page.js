import { useEffect, useState } from "react";

function OverallAnalysis() {
  const [candidates, setCandidates] = useState([]);

  useEffect(() => {
    fetch("http://localhost:3000/api/candidates") // call your API
      .then(res => res.json())
      .then(data => setCandidates(data))
      .catch(err => console.error("Error fetching candidates:", err));
  }, []);

  return (
    <div className="p-4">
      <h2 className="text-xl font-bold mb-4">Overall Candidate Analysis</h2>

      <table className="w-full border">
        <thead>
          <tr>
            <th className="border p-2">Name</th>
            <th className="border p-2">Role</th>
            <th className="border p-2">Overall Score</th>
          </tr>
        </thead>
        <tbody>
          {candidates.map((c, idx) => (
            <tr key={idx}>
              <td className="border p-2">{c.name}</td>
              <td className="border p-2">{c.role}</td>
              <td className="border p-2">{c.score}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default OverallAnalysis;
