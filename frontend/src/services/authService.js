import api, { TOKEN_STORAGE_KEY } from "./api";

function storeToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export const authService = {
  async register(payload) {
    const { data } = await api.post("/auth/register", payload);
    storeToken(data.access_token);
    return data;
  },

  async login(credentials) {
    const { data } = await api.post("/auth/login", credentials);
    storeToken(data.access_token);
    return data;
  },

  async logout() {
    try {
      await api.post("/auth/logout");
    } finally {
      storeToken(null);
    }
  },

  async me() {
    const { data } = await api.get("/auth/me");
    return data;
  },

  getToken() {
    return localStorage.getItem(TOKEN_STORAGE_KEY);
  },

  clearToken() {
    storeToken(null);
  },
};

export default authService;
