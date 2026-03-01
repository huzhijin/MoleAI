/**
 * 功能：API 请求客户端
 * 作用：封装后端 API 调用，提供类型安全的请求方法
 * 创建时间：2026-02-26
 * 最后修改：2026-02-26
 */

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";

interface ApiResponse<T> {
  data: T;
  meta?: { timestamp: string };
}

interface ApiError {
  error: {
    code: string;
    message: string;
    details?: unknown[];
  };
}

async function request<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const res = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!res.ok) {
    const errorBody = await res.json().catch(() => null);
    const detail = errorBody?.detail;
    const nestedError = typeof detail === "object" && detail !== null ? detail?.error : null;
    const directError = errorBody?.error;
    const message =
      nestedError?.message ||
      directError?.message ||
      (typeof detail === "string" ? detail : null) ||
      `HTTP ${res.status}`;
    throw new Error(message);
  }

  const json = (await res.json()) as ApiResponse<T>;
  return json.data;
}

export const api = {
  projects: {
    list: () => request<ProjectSummary[]>("/projects"),
    get: (id: string) => request<ProjectDetail>(`/projects/${id}`),
    create: (data: ProjectCreate) =>
      request<ProjectDetail>("/projects", {
        method: "POST",
        body: JSON.stringify(data),
      }),
    update: (id: string, data: Partial<ProjectCreate>) =>
      request<ProjectDetail>(`/projects/${id}`, {
        method: "PUT",
        body: JSON.stringify(data),
      }),
    delete: (id: string) =>
      request<null>(`/projects/${id}`, { method: "DELETE" }),
  },

  sequences: {
    list: (projectId: string) =>
      request<SequenceSummary[]>(`/projects/${projectId}/sequences`),
    fetch: (projectId: string, data: SequenceFetchRequest) =>
      request<{ fetched_count: number; pathogen: string; gene: string }>(
        `/projects/${projectId}/sequences/fetch`,
        { method: "POST", body: JSON.stringify(data) }
      ),
    preprocess: (projectId: string, params?: PreprocessParams) =>
      request<PreprocessStats>(
        `/projects/${projectId}/sequences/preprocess`,
        { method: "POST", body: JSON.stringify(params || {}) }
      ),
  },

  design: {
    run: (projectId: string, params?: DesignParams) =>
      request<PrimerSetDetail[]>(`/projects/${projectId}/design`, {
        method: "POST",
        body: JSON.stringify(params || {}),
      }),
    list: (projectId: string) =>
      request<PrimerSetDetail[]>(`/projects/${projectId}/primer-sets`),
    updateStatus: (setId: string, status: string) =>
      request<PrimerSetDetail>(`/primer-sets/${setId}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      }),
  },

  plates: {
    create: (projectId: string, data: PlateCreateRequest) =>
      request<PlateDetail>(`/projects/${projectId}/plates`, {
        method: "POST",
        body: JSON.stringify(data),
      }),
    list: (projectId: string) =>
      request<PlateSummary[]>(`/projects/${projectId}/plates`),
    get: (plateId: string) => request<PlateDetail>(`/plates/${plateId}`),
  },

  experiments: {
    create: (projectId: string, data: ExperimentCreate) =>
      request<ExperimentDetail>(`/projects/${projectId}/experiments`, {
        method: "POST",
        body: JSON.stringify(data),
      }),
    list: (projectId: string) =>
      request<ExperimentDetail[]>(`/projects/${projectId}/experiments`),
    analyze: (experimentId: string) =>
      request<AnalysisResult>(`/experiments/${experimentId}/analysis`),
    uploadResults: async (experimentId: string, file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      const url = `${API_BASE}/experiments/${experimentId}/results/upload`;
      const res = await fetch(url, { method: "POST", body: formData });
      if (!res.ok) throw new Error(`Upload failed: ${res.status}`);
      const json = await res.json();
      return json.data as { uploaded_count: number };
    },
  },

  knowledge: {
    upload: async (file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      const url = `${API_BASE}/knowledge/upload`;
      const res = await fetch(url, { method: "POST", body: formData });
      if (!res.ok) throw new Error(`Upload failed: ${res.status}`);
      const json = await res.json();
      return json.data as { uploaded_count: number };
    },
    query: (query: string, pathogen?: string, gene?: string) =>
      request<KnowledgeResult[]>("/knowledge/query", {
        method: "POST",
        body: JSON.stringify({ query, pathogen, gene }),
      }),
    list: () => request<KnowledgeEntry[]>("/knowledge/entries"),
    delete: (id: string) =>
      request<null>(`/knowledge/entries/${id}`, { method: "DELETE" }),
  },

  llm: {
    presets: () => request<LlmPreset[]>("/llm/presets"),
    configs: () => request<LlmConfigItem[]>("/llm/configs"),
    activeConfig: () => request<LlmConfigItem | null>("/llm/configs/active"),
    create: (data: LlmConfigCreate) =>
      request<LlmConfigItem>("/llm/configs", {
        method: "POST",
        body: JSON.stringify(data),
      }),
    update: (id: string, data: Partial<LlmConfigUpdate>) =>
      request<LlmConfigItem>(`/llm/configs/${id}`, {
        method: "PUT",
        body: JSON.stringify(data),
      }),
    delete: (id: string) =>
      request<null>(`/llm/configs/${id}`, { method: "DELETE" }),
    activate: (id: string) =>
      request<LlmConfigItem>(`/llm/configs/${id}/activate`, {
        method: "POST",
      }),
    test: (data: LlmTestRequest) =>
      request<LlmTestResponse>("/llm/test", {
        method: "POST",
        body: JSON.stringify(data),
      }),
  },
};

export interface ProjectCreate {
  name: string;
  pathogen_name: string;
  gene_name: string;
  description?: string;
}

export interface ProjectSummary {
  id: string;
  name: string;
  pathogen_name: string;
  gene_name: string;
  description: string;
  created_at: string;
}

export interface ProjectDetail extends ProjectSummary {
  updated_at: string;
  sequence_count: number;
  primer_set_count: number;
}

export interface SequenceSummary {
  id: string;
  accession: string;
  organism: string;
  gene_name: string;
  sequence_length: number;
  orientation: string;
  is_valid: boolean;
  source: string;
}

export interface SequenceFetchRequest {
  pathogen: string;
  gene: string;
  max_results?: number;
}

export interface PreprocessParams {
  min_length?: number;
  max_length?: number;
  max_ambiguous_pct?: number;
}

export interface PreprocessStats {
  initial_count: number;
  length_filtered: number;
  ambiguous_filtered: number;
  duplicates_removed: number;
  final_count: number;
}

export interface DesignParams {
  amplicon_min?: number;
  amplicon_max?: number;
  tm_min?: number;
  tm_max?: number;
  probe_label?: string;
  num_sets?: number;
}

export interface PrimerInfo {
  name: string;
  sequence: string;
  tm: number;
  gc: number;
  length: number;
}

export interface ProbeInfo extends PrimerInfo {
  label: string;
}

export interface PrimerSetDetail {
  id: string;
  project_id: string;
  name: string;
  forward_primer: PrimerInfo;
  reverse_primer: PrimerInfo;
  probe: ProbeInfo;
  amplicon_length: number;
  design_rationale: string;
  score: number;
  status: string;
  created_at: string;
}

export interface PlateCreateRequest {
  primer_set_ids?: string[];
  concentrations?: string[];
  replicates?: number;
  name?: string;
  manual_combinations?: string[];
}

export interface PlateSummary {
  id: string;
  name: string;
  plate_type: string;
  created_at: string;
}

export interface PlateDetail extends PlateSummary {
  layout: {
    plates: PlateData[];
    total_plates: number;
    total_wells_used: number;
    summary: string[];
  };
}

export interface PlateData {
  plate_number: number;
  wells: Record<string, WellInfo>;
}

export interface WellInfo {
  combination_name: string;
  concentration: string;
  sample_name: string;
}

export interface ExperimentCreate {
  name: string;
  run_date?: string;
  protocol_notes?: string;
  plate_layout_id?: string;
}

export interface ExperimentDetail {
  id: string;
  project_id: string;
  name: string;
  run_date: string;
  protocol_notes: string;
  conclusion: string;
  plate_layout_id: string | null;
  result_count: number;
  created_at: string;
}

export interface AnalysisResult {
  combinations: CombinationAnalysis[];
  best_combinations: string[];
  summary: string;
}

export interface CombinationAnalysis {
  combination_name: string;
  ct_values: Record<string, number | null>;
  amplification_efficiency: number;
  r_squared: number;
  is_linear: boolean;
  mean_ct: number;
  score: number;
}

export interface KnowledgeEntry {
  id: string;
  pathogen: string;
  gene: string;
  entry_type: string;
  content: string;
  created_at: string;
}

export interface KnowledgeResult {
  entry_id: string;
  pathogen: string;
  gene: string;
  entry_type: string;
  content: string;
  score: number;
}

export interface LlmPreset {
  name: string;
  provider: string;
  base_url: string;
  models: string[];
  description: string;
  free_tier: boolean;
  allow_custom_model?: boolean;
}

export interface LlmConfigItem {
  id: string;
  name: string;
  provider: string;
  base_url: string;
  api_key_preview: string;
  model_name: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface LlmConfigCreate {
  name: string;
  provider: string;
  base_url: string;
  api_key: string;
  model_name: string;
}

export interface LlmConfigUpdate {
  name: string | null;
  provider: string | null;
  base_url: string | null;
  api_key: string | null;
  model_name: string | null;
  is_active: boolean | null;
}

export interface LlmTestRequest {
  provider: string;
  base_url: string;
  api_key: string;
  model_name: string;
}

export interface LlmTestResponse {
  success: boolean;
  message: string;
  response_preview: string;
}
