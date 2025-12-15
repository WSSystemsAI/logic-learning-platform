import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

// Proof API
export const proofApi = {
  solveProof: async (premises: string[], conclusion: string, logicType: string = 'TFL') => {
    const response = await api.post('/api/proof/check', {
      premises,
      conclusion,
      proof_steps: [],
      logic_type: logicType,
    });
    return response.data;
  },

  generateTruthTable: async (formula: string) => {
    const response = await api.post('/api/proof/truth-table', { formula });
    return response.data;
  },

  validateStep: async (
    stepNumber: number,
    formula: string,
    justification: string,
    dependencies: number[],
    previousSteps: any[],
    logicType: string = 'TFL'
  ) => {
    const response = await api.post('/api/proof/validate-step', {
      step_number: stepNumber,
      formula,
      justification,
      dependencies,
      previous_steps: previousSteps,
      logic_type: logicType,
    });
    return response.data;
  },

  parseFormula: async (formula: string, logicType: string = 'TFL') => {
    const response = await api.post('/api/proof/parse', { formula, logic_type: logicType });
    return response.data;
  },
};

// Chat API
export const chatApi = {
  sendMessage: async (
    message: string,
    conversationHistory: { role: string; content: string }[] = [],
    context?: any
  ) => {
    const response = await api.post('/api/chat/message', {
      message,
      conversation_history: conversationHistory,
      context,
    });
    return response.data;
  },

  getHint: async (problemDescription: string, currentProgress: string = '', hintLevel: number = 1) => {
    const response = await api.post('/api/chat/hint', {
      problem_description: problemDescription,
      current_progress: currentProgress,
      hint_level: hintLevel,
    });
    return response.data;
  },

  explainConcept: async (concept: string, level: string = 'intermediate') => {
    const response = await api.post('/api/chat/explain-concept', { concept, level });
    return response.data;
  },

  explainProof: async (proofText: string, logicType: string = 'TFL') => {
    const response = await api.post('/api/chat/explain-proof', {
      proof_text: proofText,
      logic_type: logicType,
    });
    return response.data;
  },
};

// Translator API
export const translatorApi = {
  toEnglish: async (
    formula: string,
    logicType: string = 'TFL',
    symbolMeanings?: Record<string, string>,
    useAiEnhancement: boolean = true
  ) => {
    const response = await api.post('/api/translator/to-english', {
      formula,
      logic_type: logicType,
      symbol_meanings: symbolMeanings,
      use_ai_enhancement: useAiEnhancement,
    });
    return response.data;
  },

  toLogic: async (
    sentence: string,
    logicType: string = 'TFL',
    availableSymbols?: Record<string, string>
  ) => {
    const response = await api.post('/api/translator/to-logic', {
      formula: sentence,
      logic_type: logicType,
      symbol_meanings: availableSymbols,
    });
    return response.data;
  },

  symbolize: async (premises: string[], conclusion: string, context: string = '') => {
    const response = await api.post('/api/translator/symbolize', {
      premises,
      conclusion,
      context,
    });
    return response.data;
  },

  getSymbols: async () => {
    const response = await api.get('/api/translator/symbols');
    return response.data;
  },
};

// Learning API
export const learningApi = {
  getDefinitions: async (category?: string, search?: string) => {
    const params = new URLSearchParams();
    if (category) params.append('category', category);
    if (search) params.append('search', search);
    const response = await api.get(`/api/learning/definitions?${params}`);
    return response.data;
  },

  getDefinition: async (term: string) => {
    const response = await api.get(`/api/learning/definitions/${term}`);
    return response.data;
  },

  getFormulas: async (category?: string) => {
    const params = category ? `?category=${category}` : '';
    const response = await api.get(`/api/learning/formulas${params}`);
    return response.data;
  },

  getInferenceRules: async () => {
    const response = await api.get('/api/learning/inference-rules');
    return response.data;
  },

  getInferenceRule: async (abbreviation: string) => {
    const response = await api.get(`/api/learning/inference-rules/${abbreviation}`);
    return response.data;
  },

  getModules: async () => {
    const response = await api.get('/api/learning/modules');
    return response.data;
  },

  getModule: async (moduleId: number) => {
    const response = await api.get(`/api/learning/modules/${moduleId}`);
    return response.data;
  },

  getProblems: async (chapter?: number, difficulty?: string, type?: string) => {
    const params = new URLSearchParams();
    if (chapter) params.append('chapter', chapter.toString());
    if (difficulty) params.append('difficulty', difficulty);
    if (type) params.append('problem_type', type);
    const response = await api.get(`/api/learning/problems?${params}`);
    return response.data;
  },

  getProblem: async (problemId: number) => {
    const response = await api.get(`/api/learning/problems/${problemId}`);
    return response.data;
  },
};

// Forum API
export const forumApi = {
  getPosts: async (page: number = 1, limit: number = 20, tag?: string, search?: string) => {
    const params = new URLSearchParams({ page: page.toString(), limit: limit.toString() });
    if (tag) params.append('tag', tag);
    if (search) params.append('search', search);
    const response = await api.get(`/api/forum/posts?${params}`);
    return response.data;
  },

  getPost: async (postId: number) => {
    const response = await api.get(`/api/forum/posts/${postId}`);
    return response.data;
  },

  createPost: async (title: string, content: string, tags: string[] = []) => {
    const response = await api.post('/api/forum/posts', { title, content, tags });
    return response.data;
  },

  createAnswer: async (postId: number, content: string) => {
    const response = await api.post(`/api/forum/posts/${postId}/answers`, { content });
    return response.data;
  },

  upvotePost: async (postId: number) => {
    const response = await api.post(`/api/forum/posts/${postId}/upvote`);
    return response.data;
  },

  acceptAnswer: async (answerId: number) => {
    const response = await api.post(`/api/forum/answers/${answerId}/accept`);
    return response.data;
  },

  getTags: async () => {
    const response = await api.get('/api/forum/tags');
    return response.data;
  },
};

// Auth API
export const authApi = {
  register: async (email: string, username: string, password: string) => {
    const response = await api.post('/api/auth/register', { email, username, password });
    return response.data;
  },

  login: async (username: string, password: string) => {
    const formData = new FormData();
    formData.append('username', username);
    formData.append('password', password);
    const response = await api.post('/api/auth/token', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
    if (response.data.access_token) {
      localStorage.setItem('token', response.data.access_token);
    }
    return response.data;
  },

  logout: () => {
    localStorage.removeItem('token');
  },

  getMe: async () => {
    const response = await api.get('/api/auth/me');
    return response.data;
  },
};

export default api;
