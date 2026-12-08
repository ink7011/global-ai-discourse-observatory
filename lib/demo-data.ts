import type { Keyword, RegionalData, SourceType } from "./types.ts";

type Seed = [string, string, string[], number, number, number, string[], string[], [number, number, number, number]];

const cnSeeds: Seed[] = [
  ["open-source", "Open Source", ["开源", "开放源代码"], 186, 342, 28, ["DeepSeek", "Alibaba / Qwen", "Zhipu AI"], ["DeepSeek-V3", "Qwen3", "GLM"], [28, 56, 34, 68]],
  ["reasoning", "Reasoning", ["推理", "推理能力"], 164, 281, 25, ["DeepSeek", "Moonshot AI", "ByteDance / Seed"], ["DeepSeek-R1", "Kimi", "Seed"], [24, 52, 36, 52]],
  ["agents", "AI Agents", ["智能体", "AI Agent"], 148, 263, 23, ["Alibaba / Qwen", "Zhipu AI", "ByteDance / Seed"], ["Qwen", "GLM", "Seed"], [22, 48, 36, 42]],
  ["coding", "Coding", ["代码生成", "编程"], 126, 218, 22, ["DeepSeek", "Moonshot AI", "MiniMax"], ["DeepSeek", "Kimi", "MiniMax"], [20, 42, 20, 44]],
  ["multimodal", "Multimodal", ["多模态"], 112, 185, 20, ["Alibaba / Qwen", "ByteDance / Seed", "Tencent / Hunyuan"], ["Qwen", "Seed", "Hunyuan"], [18, 36, 26, 32]],
  ["inference", "Inference", ["推理部署", "推理计算"], 98, 153, 18, ["DeepSeek", "Xiaomi / MiMo", "Baidu / ERNIE"], ["DeepSeek", "MiMo", "ERNIE"], [14, 24, 20, 40]],
  ["long-context", "Long Context", ["长上下文", "长文本"], 87, 146, 17, ["Moonshot AI", "Zhipu AI", "Alibaba / Qwen"], ["Kimi", "GLM", "Qwen"], [16, 28, 17, 26]],
  ["benchmark", "Benchmark & Evaluation", ["基准测试", "模型评测"], 76, 126, 16, ["DeepSeek", "StepFun", "Zhipu AI"], ["DeepSeek", "Step", "GLM"], [12, 28, 18, 18]],
  ["fine-tuning", "Fine-tuning", ["微调", "SFT"], 68, 104, 15, ["Alibaba / Qwen", "DeepSeek", "Zhipu AI"], ["Qwen", "DeepSeek", "GLM"], [10, 18, 12, 28]],
  ["model-release", "Product Launches", ["模型发布", "新版本"], 62, 97, 18, ["MiniMax", "Xiaomi / MiMo", "StepFun"], ["MiniMax", "MiMo", "Step"], [12, 28, 14, 8]],
  ["efficiency", "Training Efficiency", ["训练效率", "降本增效"], 56, 82, 12, ["DeepSeek", "ByteDance / Seed"], ["DeepSeek", "Seed"], [8, 24, 12, 12]],
  ["safety", "Safety & Alignment", ["安全对齐", "模型安全"], 48, 71, 13, ["Baidu / ERNIE", "Tencent / Hunyuan"], ["ERNIE", "Hunyuan"], [8, 20, 14, 6]],
  ["deployment", "Deployment", ["本地部署", "私有化部署"], 43, 66, 12, ["Alibaba / Qwen", "DeepSeek"], ["Qwen", "DeepSeek"], [8, 16, 8, 11]],
  ["enterprise", "Enterprise Adoption", ["企业应用", "产业落地"], 38, 54, 11, ["Tencent / Hunyuan", "Baidu / ERNIE"], ["Hunyuan", "ERNIE"], [6, 22, 6, 4]],
  ["knowledge", "Knowledge Retrieval", ["知识检索", "检索增强"], 34, 51, 10, ["Zhipu AI", "Alibaba / Qwen"], ["GLM", "Qwen"], [6, 12, 6, 10]],
  ["distillation", "Distillation", ["知识蒸馏", "模型蒸馏"], 29, 43, 9, ["DeepSeek", "Alibaba / Qwen"], ["DeepSeek", "Qwen"], [4, 10, 5, 10]],
  ["edge", "On-device AI", ["端侧模型", "端侧智能"], 24, 37, 8, ["Xiaomi / MiMo", "Alibaba / Qwen"], ["MiMo", "Qwen"], [4, 10, 4, 6]],
  ["context-engineering", "Context Engineering", ["上下文工程"], 21, 30, 7, ["Moonshot AI", "Zhipu AI"], ["Kimi", "GLM"], [4, 8, 3, 6]],
  ["tool-use", "Tool Use", ["工具调用"], 18, 29, 7, ["Zhipu AI", "MiniMax"], ["GLM", "MiniMax"], [3, 6, 3, 6]],
  ["open-weights", "Open Weights", ["开放权重"], 15, 22, 6, ["DeepSeek", "Alibaba / Qwen"], ["DeepSeek", "Qwen"], [3, 4, 4, 4]],
];

const globalSeeds: Seed[] = [
  ["agents", "AI Agents", ["AI agent", "agentic workflows"], 201, 389, 31, ["OpenAI", "Anthropic", "Google DeepMind"], ["GPT", "Claude", "Gemini"], [42, 50, 42, 67]],
  ["reasoning", "Reasoning", ["reasoning models", "test-time compute"], 181, 324, 29, ["OpenAI", "Google DeepMind", "xAI"], ["GPT", "Gemini", "Grok"], [36, 54, 38, 53]],
  ["coding", "Coding", ["code generation", "agentic coding"], 169, 302, 28, ["Anthropic", "OpenAI", "Mistral AI"], ["Claude", "GPT", "Mistral"], [38, 42, 24, 65]],
  ["open-source", "Open Source", ["open source models", "open weights"], 147, 251, 26, ["Meta AI", "Mistral AI", "Google DeepMind"], ["Llama", "Mistral", "Gemma"], [26, 44, 26, 51]],
  ["safety", "Safety & Alignment", ["AI safety", "alignment"], 133, 238, 25, ["Anthropic", "OpenAI", "Google DeepMind"], ["Claude", "GPT", "Gemini"], [24, 52, 39, 18]],
  ["multimodal", "Multimodal", ["multimodal models", "vision language"], 119, 193, 24, ["Google DeepMind", "Meta AI", "xAI"], ["Gemini", "Llama", "Grok"], [22, 44, 23, 30]],
  ["inference", "Inference", ["inference compute", "model serving"], 107, 178, 22, ["NVIDIA", "Cohere", "Mistral AI"], ["Nemotron", "Command", "Mistral"], [18, 34, 15, 40]],
  ["benchmark", "Benchmark & Evaluation", ["model evaluation", "benchmarks"], 94, 158, 21, ["OpenAI", "Anthropic", "Google DeepMind"], ["GPT", "Claude", "Gemini"], [18, 42, 18, 16]],
  ["long-context", "Long Context", ["context window", "long context"], 82, 129, 19, ["Google DeepMind", "Anthropic", "Cohere"], ["Gemini", "Claude", "Command"], [16, 30, 16, 20]],
  ["fine-tuning", "Fine-tuning", ["fine tuning", "post-training"], 72, 113, 18, ["Meta AI", "Mistral AI", "Cohere"], ["Llama", "Mistral", "Command"], [14, 20, 14, 24]],
  ["model-release", "Product Launches", ["model release", "new model"], 66, 108, 20, ["OpenAI", "xAI", "Mistral AI"], ["GPT", "Grok", "Mistral"], [16, 28, 16, 6]],
  ["deployment", "Deployment", ["private deployment", "model deployment"], 59, 87, 16, ["Cohere", "Amazon Nova", "AI21 Labs"], ["Command", "Nova", "Jamba"], [10, 22, 11, 16]],
  ["enterprise", "Enterprise Adoption", ["enterprise AI", "business adoption"], 52, 83, 15, ["Cohere", "Amazon Nova", "OpenAI"], ["Command", "Nova", "GPT"], [10, 28, 10, 4]],
  ["efficiency", "Training Efficiency", ["training efficiency", "compute efficiency"], 46, 71, 13, ["Reflection AI", "Sakana AI", "Reka AI"], ["Reflection", "Sakana", "Reka"], [8, 18, 10, 10]],
  ["tool-use", "Tool Use", ["function calling", "tool calling"], 41, 67, 14, ["Anthropic", "OpenAI", "Google DeepMind"], ["Claude", "GPT", "Gemini"], [8, 12, 7, 14]],
  ["context-engineering", "Context Engineering", ["context management"], 35, 52, 11, ["Anthropic", "OpenAI"], ["Claude", "GPT"], [6, 10, 5, 14]],
  ["distillation", "Distillation", ["model distillation"], 30, 45, 10, ["Google DeepMind", "Mistral AI"], ["Gemini", "Mistral"], [6, 12, 4, 8]],
  ["knowledge", "Knowledge Retrieval", ["retrieval augmented generation", "RAG"], 27, 41, 9, ["Cohere", "AI21 Labs"], ["Command", "Jamba"], [5, 8, 5, 9]],
  ["open-weights", "Open Weights", ["open-weight models"], 23, 36, 8, ["Meta AI", "Mistral AI"], ["Llama", "Mistral"], [4, 6, 5, 8]],
  ["edge", "On-device AI", ["edge models", "local models"], 19, 29, 7, ["Google DeepMind", "Meta AI"], ["Gemma", "Llama"], [4, 6, 3, 6]],
];

const sourceTypes: SourceType[] = ["social", "media", "official", "community"];

function buildRegion(region: "cn" | "global", seeds: Seed[], documents: number): RegionalData {
  return {
    region,
    documents,
    minimumSample: 10,
    comparisonMinimumSample: 10,
    comparisonStatus: "available",
    keywords: seeds.map(([id, canonical, aliases, documentCount, mentionCount, sourceCount, companies, models, values]) => {
      const distribution = Object.fromEntries(sourceTypes.map((type, index) => [type, values[index]])) as Keyword["distribution"];
      const evidence = Array.from({ length: documentCount }, (_, index) => {
        const sourceIndex = index % 4;
        return { id: `demo-${region}-${id}-${index}`, title: `Illustrative evidence ${index + 1} — not a collected document`, source: `DEMO ${sourceTypes[sourceIndex]} source`, sourceType: sourceTypes[sourceIndex], publishedAt: "2026-12-08T00:00:00Z", url: null, demo: true as const };
      });
      return { id, canonical, chinese: region === "cn" ? aliases[0] : undefined, aliases, documentCount, mentionCount, sourceCount, companies, models, distribution, evidence, demo: true as const };
    }),
  };
}

export const regionalData = {
  cn: buildRegion("cn", cnSeeds, 1284),
  global: buildRegion("global", globalSeeds, 1647),
};

export const demoMetadata = {
  mode: "demo" as const,
  observationDate: "2026-12-08",
  fixtureUpdatedAt: "2026-12-08T08:00:00+08:00",
  realCollection: false,
  activeSources: 0,
  integratedSources: 0,
};
