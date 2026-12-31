import api from "./api";

export const dashboardService = {
  async overview({ start_date, end_date }) {
    const { data } = await api.get("/dashboard/overview", {
      params: { start_date, end_date },
    });
    return data;
  },

  async revenueTrend({ start_date, end_date }) {
    const { data } = await api.get("/dashboard/revenue-trend", {
      params: { start_date, end_date },
    });
    return data;
  },

  async recentTransactions({ start_date, end_date, limit, offset }) {
    const { data } = await api.get("/dashboard/recent-transactions", {
      params: { start_date, end_date, limit, offset },
    });
    return data;
  },
};

export default dashboardService;
