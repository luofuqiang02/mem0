type ProviderConfig = {
  provider?: string;
  config?: {
    model?: string;
    api_key?: string;
    base_url?: string;
    openai_base_url?: string;
    deepseek_base_url?: string;
    anthropic_base_url?: string;
    gemini_base_url?: string;
    embedding_dims?: number;
  };
};

export type EffectiveConfig = {
  llm?: ProviderConfig;
  embedder?: ProviderConfig;
  vector_store?: {
    config?: {
      embedding_model_dims?: number;
    };
  };
};

const BASE_URL_KEYS = [
  "base_url",
  "openai_base_url",
  "deepseek_base_url",
  "anthropic_base_url",
  "gemini_base_url",
] as const;

export const getEffectiveConfig = (data: unknown): EffectiveConfig | null => {
  if (!data || typeof data !== "object") {
    return null;
  }

  const record = data as Record<string, unknown>;
  return (
    (record.effective_config as EffectiveConfig) ||
    (record.config as EffectiveConfig) ||
    (record as EffectiveConfig)
  );
};

export const getProviderBaseUrl = (section?: ProviderConfig): string => {
  const config = section?.config;
  if (!config) {
    return "";
  }

  for (const key of BASE_URL_KEYS) {
    const value = config[key];
    if (typeof value === "string" && value.length > 0) {
      return value;
    }
  }

  return "";
};

export const getEmbeddingDims = (
  config: EffectiveConfig | null,
): string => {
  const fromEmbedder = config?.embedder?.config?.embedding_dims;
  if (fromEmbedder != null) {
    return String(fromEmbedder);
  }

  const fromVectorStore = config?.vector_store?.config?.embedding_model_dims;
  if (fromVectorStore != null) {
    return String(fromVectorStore);
  }

  return "";
};

export const buildProviderConfig = ({
  provider,
  model,
  apiKey,
  baseUrl,
  embeddingDims,
}: {
  provider: string;
  model: string;
  apiKey?: string;
  baseUrl?: string;
  embeddingDims?: string;
}) => {
  if (!provider) {
    return undefined;
  }

  const config: Record<string, string | number | undefined> = {
    model: model || undefined,
    api_key: apiKey || undefined,
    base_url: baseUrl || undefined,
  };

  if (embeddingDims) {
    const parsed = Number.parseInt(embeddingDims, 10);
    if (!Number.isNaN(parsed)) {
      config.embedding_dims = parsed;
    }
  }

  return {
    provider,
    config,
  };
};
