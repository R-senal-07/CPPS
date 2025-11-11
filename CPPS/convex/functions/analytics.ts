import { action } from "convex/_generated/server";

export const getStats = action({
  args: {},
  handler: async (ctx) => {
    const apiBase = process.env.API_BASE_URL || "http://localhost:8000";
    const res = await fetch(`${apiBase}/admin/stats`);
    if (!res.ok) {
      throw new Error(`Failed to fetch stats: ${res.status}`);
    }
    return await res.json();
  },
});


