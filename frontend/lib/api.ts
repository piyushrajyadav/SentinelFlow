const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8001";

export async function fetchAPI(path: string, options?: RequestInit) {
  const res = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export const api = {
  supervisors: {
    list: () => fetchAPI("/api/supervisors"),
    create: (body: any) =>
      fetchAPI("/api/supervisors", {
        method: "POST",
        body: JSON.stringify(body),
      }),
  },
  runs: {
    list: () => fetchAPI("/api/runs"),
    get: (id: string) => fetchAPI(`/api/runs/${id}`),
    create: (body: any) =>
      fetchAPI("/api/runs", { method: "POST", body: JSON.stringify(body) }),
    injectEvent: (id: string, body: any) =>
      fetchAPI(`/api/runs/${id}/events`, {
        method: "POST",
        body: JSON.stringify(body),
      }),
    addInstruction: (id: string, instruction: string) =>
      fetchAPI(`/api/runs/${id}/instructions`, {
        method: "POST",
        body: JSON.stringify({ instruction }),
      }),
    interrupt: (id: string) =>
      fetchAPI(`/api/runs/${id}/interrupt`, { method: "POST" }),
    resume: (id: string) =>
      fetchAPI(`/api/runs/${id}/resume`, { method: "POST" }),
    terminate: (id: string) =>
      fetchAPI(`/api/runs/${id}/terminate`, { method: "POST" }),
  },
};
