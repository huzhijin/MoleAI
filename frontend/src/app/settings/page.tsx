/**
 * 功能：LLM 供应商配置页面
 * 作用：管理 LLM 供应商，支持内置预设和自定义 OpenAI 兼容格式
 * 创建时间：2026-02-26
 * 最后修改：2026-02-27
 */
"use client";

import { useCallback, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Settings,
  Plus,
  Trash2,
  Check,
  Zap,
  Radio,
  Loader2,
  CircleAlert,
  CircleCheck,
  Pencil,
} from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  api,
  type LlmPreset,
  type LlmConfigItem,
  type LlmConfigCreate,
  type LlmConfigUpdate,
  type LlmTestResponse,
} from "@/lib/api";

const CUSTOM_PRESET_VALUE = "__custom__";

interface FormState {
  presetName: string;
  name: string;
  provider: string;
  baseUrl: string;
  apiKey: string;
  modelName: string;
}

const INITIAL_FORM: FormState = {
  presetName: "",
  name: "",
  provider: "openai_compatible",
  baseUrl: "",
  apiKey: "",
  modelName: "",
};

function PresetSelector({
  presets,
  value,
  onChange,
}: {
  presets: LlmPreset[];
  value: string;
  onChange: (preset: LlmPreset | null, value: string) => void;
}) {
  return (
    <div className="space-y-2">
      <Label>供应商预设</Label>
      <Select
        value={value}
        onValueChange={(val) => {
          if (val === CUSTOM_PRESET_VALUE) {
            onChange(null, val);
            return;
          }
          const preset = presets.find((p) => p.name === val);
          onChange(preset ?? null, val);
        }}
      >
        <SelectTrigger className="w-full">
          <SelectValue placeholder="选择供应商预设..." />
        </SelectTrigger>
        <SelectContent>
          {presets.map((preset) => (
            <SelectItem key={preset.name} value={preset.name}>
              <span className="flex items-center gap-2">
                {preset.name}
                {preset.free_tier && (
                  <Badge variant="secondary" className="text-xs">
                    免费
                  </Badge>
                )}
              </span>
            </SelectItem>
          ))}
          <SelectItem value={CUSTOM_PRESET_VALUE}>
            自定义 OpenAI 兼容接口
          </SelectItem>
        </SelectContent>
      </Select>
    </div>
  );
}

function ModelSelector({
  presets,
  presetName,
  value,
  onChange,
}: {
  presets: LlmPreset[];
  presetName: string;
  value: string;
  onChange: (val: string) => void;
}) {
  const preset = presets.find((p) => p.name === presetName);
  const models = preset?.models ?? [];
  const [customMode, setCustomMode] = useState(false);

  if (models.length === 0 || customMode) {
    return (
      <div className="space-y-2">
        <Label htmlFor="model-input">模型名称</Label>
        <Input
          id="model-input"
          placeholder="输入模型名称, 如 kimi-latest, gemini-2.5-pro"
          value={value}
          onChange={(e) => onChange(e.target.value)}
        />
        {models.length > 0 && (
          <button
            type="button"
            className="text-xs text-primary hover:underline"
            onClick={() => setCustomMode(false)}
          >
            从预设列表选择
          </button>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <Label>模型</Label>
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger className="w-full">
          <SelectValue placeholder="选择模型..." />
        </SelectTrigger>
        <SelectContent>
          {models.map((model) => (
            <SelectItem key={model} value={model}>
              {model}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <button
        type="button"
        className="text-xs text-primary hover:underline"
        onClick={() => setCustomMode(true)}
      >
        列表没有想要的模型? 手动输入
      </button>
    </div>
  );
}

function TestResult({ result }: { result: LlmTestResponse | null }) {
  if (!result) {
    return null;
  }

  return (
    <div
      className={`flex items-start gap-2 rounded-md border p-3 text-sm ${
        result.success
          ? "border-green-300 bg-green-50 text-green-800 dark:border-green-800 dark:bg-green-950 dark:text-green-300"
          : "border-red-300 bg-red-50 text-red-800 dark:border-red-800 dark:bg-red-950 dark:text-red-300"
      }`}
    >
      {result.success ? (
        <CircleCheck className="mt-0.5 size-4 shrink-0" />
      ) : (
        <CircleAlert className="mt-0.5 size-4 shrink-0" />
      )}
      <div>
        <p className="font-medium">{result.message}</p>
        {result.response_preview && (
          <p className="mt-1 text-xs opacity-80">{result.response_preview}</p>
        )}
      </div>
    </div>
  );
}

function AddConfigForm({
  presets,
  onSuccess,
}: {
  presets: LlmPreset[];
  onSuccess: () => void;
}) {
  const [form, setForm] = useState<FormState>(INITIAL_FORM);
  const [testResult, setTestResult] = useState<LlmTestResponse | null>(null);

  const queryClient = useQueryClient();

  const createMutation = useMutation({
    mutationFn: (data: LlmConfigCreate) => api.llm.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["llm-configs"] });
      setForm(INITIAL_FORM);
      setTestResult(null);
      onSuccess();
    },
  });

  const testMutation = useMutation({
    mutationFn: () =>
      api.llm.test({
        provider: form.provider,
        base_url: form.baseUrl,
        api_key: form.apiKey,
        model_name: form.modelName,
      }),
    onSuccess: (data) => {
      setTestResult(data);
    },
  });

  const handlePresetChange = useCallback(
    (preset: LlmPreset | null, value: string) => {
      if (!preset) {
        setForm((prev) => ({
          ...prev,
          presetName: value,
          provider: "openai_compatible",
          baseUrl: "",
          modelName: "",
          name: "Custom",
        }));
        return;
      }
      setForm((prev) => ({
        ...prev,
        presetName: value,
        name: preset.name,
        provider: preset.provider,
        baseUrl: preset.base_url,
        modelName: preset.models[0] ?? "",
      }));
      setTestResult(null);
    },
    []
  );

  const isAnthropicProvider = form.provider === "anthropic";

  const canTest =
    (isAnthropicProvider || form.baseUrl.trim() !== "") &&
    form.apiKey.trim() !== "" &&
    form.modelName.trim() !== "";

  const canSave = canTest && form.name.trim() !== "";

  const handleSave = useCallback(() => {
    if (!canSave) return;
    createMutation.mutate({
      name: form.name,
      provider: form.provider,
      base_url: form.baseUrl,
      api_key: form.apiKey,
      model_name: form.modelName,
    });
  }, [canSave, form, createMutation]);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Plus className="size-5" />
          添加模型配置
        </CardTitle>
        <CardDescription>
          选择内置供应商或配置自定义 OpenAI 兼容接口
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <PresetSelector
            presets={presets}
            value={form.presetName}
            onChange={handlePresetChange}
          />

          <div className="space-y-2">
            <Label htmlFor="config-name">显示名称</Label>
            <Input
              id="config-name"
              placeholder="例如 我的 DeepSeek"
              value={form.name}
              onChange={(e) =>
                setForm((prev) => ({ ...prev, name: e.target.value }))
              }
            />
          </div>

          {!isAnthropicProvider && (
            <div className="space-y-2">
              <Label htmlFor="base-url">API 地址</Label>
              <Input
                id="base-url"
                placeholder="https://api.example.com/v1"
                value={form.baseUrl}
                onChange={(e) =>
                  setForm((prev) => ({ ...prev, baseUrl: e.target.value }))
                }
              />
            </div>
          )}

          <div className="space-y-2">
            <Label htmlFor="api-key">API 密钥</Label>
            <Input
              id="api-key"
              type="password"
              placeholder="sk-..."
              value={form.apiKey}
              onChange={(e) =>
                setForm((prev) => ({ ...prev, apiKey: e.target.value }))
              }
            />
          </div>

          <ModelSelector
            presets={presets}
            presetName={form.presetName}
            value={form.modelName}
            onChange={(val) =>
              setForm((prev) => ({ ...prev, modelName: val }))
            }
          />
        </div>

        <TestResult result={testResult} />

        {createMutation.isError && (
          <p className="text-destructive text-sm">
            保存失败: {createMutation.error.message}
          </p>
        )}

        <div className="flex items-center gap-3">
          <Button
            variant="outline"
            onClick={() => testMutation.mutate()}
            disabled={!canTest || testMutation.isPending}
          >
            {testMutation.isPending ? (
              <Loader2 className="size-4 animate-spin" />
            ) : (
              <Zap className="size-4" />
            )}
            {testMutation.isPending ? "测试中..." : "测试连接"}
          </Button>

          <Button
            onClick={handleSave}
            disabled={!canSave || createMutation.isPending}
          >
            {createMutation.isPending ? (
              <Loader2 className="size-4 animate-spin" />
            ) : (
              <Plus className="size-4" />
            )}
            {createMutation.isPending ? "保存中..." : "保存配置"}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}

function EditConfigDialog({
  config,
  presets,
  open,
  onOpenChange,
}: {
  config: LlmConfigItem;
  presets: LlmPreset[];
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const [form, setForm] = useState<FormState>({
    presetName: "",
    name: config.name,
    provider: config.provider,
    baseUrl: config.base_url,
    apiKey: "",
    modelName: config.model_name,
  });
  const [testResult, setTestResult] = useState<LlmTestResponse | null>(null);

  const queryClient = useQueryClient();

  const updateMutation = useMutation({
    mutationFn: (data: Partial<LlmConfigUpdate>) =>
      api.llm.update(config.id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["llm-configs"] });
      onOpenChange(false);
    },
  });

  const testMutation = useMutation({
    mutationFn: () =>
      api.llm.test({
        provider: form.provider,
        base_url: form.baseUrl,
        api_key: form.apiKey || "placeholder-unchanged",
        model_name: form.modelName,
      }),
    onSuccess: (data) => {
      setTestResult(data);
    },
  });

  const isAnthropicProvider = form.provider === "anthropic";

  const canTest =
    (isAnthropicProvider || form.baseUrl.trim() !== "") &&
    form.modelName.trim() !== "";

  const canSave = form.name.trim() !== "";

  const handleSave = useCallback(() => {
    if (!canSave) return;
    const payload: Partial<LlmConfigUpdate> = {
      name: form.name,
      provider: form.provider,
      base_url: form.baseUrl,
      model_name: form.modelName,
    };
    if (form.apiKey.trim() !== "") {
      payload.api_key = form.apiKey;
    }
    updateMutation.mutate(payload);
  }, [canSave, form, updateMutation]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Pencil className="size-5" />
            编辑模型配置
          </DialogTitle>
          <DialogDescription>
            修改 {config.name} 的配置信息
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-4 pt-2">
          <div className="space-y-2">
            <Label htmlFor="edit-name">显示名称</Label>
            <Input
              id="edit-name"
              value={form.name}
              onChange={(e) =>
                setForm((prev) => ({ ...prev, name: e.target.value }))
              }
            />
          </div>

          <div className="space-y-2">
            <Label>供应商类型</Label>
            <Select
              value={form.provider}
              onValueChange={(val) =>
                setForm((prev) => ({ ...prev, provider: val }))
              }
            >
              <SelectTrigger className="w-full">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="openai_compatible">
                  OpenAI 兼容格式
                </SelectItem>
                <SelectItem value="anthropic">Anthropic</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {!isAnthropicProvider && (
            <div className="space-y-2">
              <Label htmlFor="edit-base-url">API 地址</Label>
              <Input
                id="edit-base-url"
                placeholder="https://api.example.com/v1"
                value={form.baseUrl}
                onChange={(e) =>
                  setForm((prev) => ({ ...prev, baseUrl: e.target.value }))
                }
              />
            </div>
          )}

          <div className="space-y-2">
            <Label htmlFor="edit-api-key">API 密钥</Label>
            <Input
              id="edit-api-key"
              type="password"
              placeholder={`当前: ${config.api_key_preview} (留空则不修改)`}
              value={form.apiKey}
              onChange={(e) =>
                setForm((prev) => ({ ...prev, apiKey: e.target.value }))
              }
            />
          </div>

          <ModelSelector
            presets={presets}
            presetName={form.presetName}
            value={form.modelName}
            onChange={(val) =>
              setForm((prev) => ({ ...prev, modelName: val }))
            }
          />

          <TestResult result={testResult} />

          {updateMutation.isError && (
            <p className="text-destructive text-sm">
              保存失败: {updateMutation.error.message}
            </p>
          )}

          <div className="flex items-center gap-3 pt-2">
            <Button
              variant="outline"
              onClick={() => testMutation.mutate()}
              disabled={!canTest || testMutation.isPending}
            >
              {testMutation.isPending ? (
                <Loader2 className="size-4 animate-spin" />
              ) : (
                <Zap className="size-4" />
              )}
              {testMutation.isPending ? "测试中..." : "测试连接"}
            </Button>

            <Button
              onClick={handleSave}
              disabled={!canSave || updateMutation.isPending}
            >
              {updateMutation.isPending ? (
                <Loader2 className="size-4 animate-spin" />
              ) : (
                <Check className="size-4" />
              )}
              {updateMutation.isPending ? "保存中..." : "保存修改"}
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}

function ConfigTable({
  configs,
  presets,
  isLoading,
}: {
  configs: LlmConfigItem[];
  presets: LlmPreset[];
  isLoading: boolean;
}) {
  const queryClient = useQueryClient();
  const [editingConfig, setEditingConfig] = useState<LlmConfigItem | null>(
    null
  );

  const activateMutation = useMutation({
    mutationFn: (id: string) => api.llm.activate(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["llm-configs"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.llm.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["llm-configs"] });
    },
  });

  if (isLoading) {
    return (
      <Card>
        <CardContent className="py-8 text-center">
          <p className="text-muted-foreground">加载配置中...</p>
        </CardContent>
      </Card>
    );
  }

  if (configs.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Radio className="size-5" />
            已配置模型
          </CardTitle>
        </CardHeader>
        <CardContent className="py-8 text-center">
          <p className="text-muted-foreground">
            尚未配置任何模型，请在下方添加以启用 AI 引物设计功能
          </p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Radio className="size-5" />
          已配置模型
        </CardTitle>
        <CardDescription>
          共 {configs.length} 个配置，当前激活的模型将用于引物设计
        </CardDescription>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>状态</TableHead>
              <TableHead>名称</TableHead>
              <TableHead>供应商</TableHead>
              <TableHead>模型</TableHead>
              <TableHead>API 密钥</TableHead>
              <TableHead className="w-[160px]">操作</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {configs.map((config) => (
              <ConfigRow
                key={config.id}
                config={config}
                onActivate={() => activateMutation.mutate(config.id)}
                onDelete={() => deleteMutation.mutate(config.id)}
                onEdit={() => setEditingConfig(config)}
                isActivating={activateMutation.isPending}
                isDeleting={deleteMutation.isPending}
              />
            ))}
          </TableBody>
        </Table>

        {editingConfig && (
          <EditConfigDialog
            config={editingConfig}
            presets={presets}
            open={!!editingConfig}
            onOpenChange={(open) => {
              if (!open) setEditingConfig(null);
            }}
          />
        )}
      </CardContent>
    </Card>
  );
}

function ConfigRow({
  config,
  onActivate,
  onDelete,
  onEdit,
  isActivating,
  isDeleting,
}: {
  config: LlmConfigItem;
  onActivate: () => void;
  onDelete: () => void;
  onEdit: () => void;
  isActivating: boolean;
  isDeleting: boolean;
}) {
  return (
    <TableRow className={config.is_active ? "bg-green-50 dark:bg-green-950/20" : ""}>
      <TableCell>
        {config.is_active ? (
          <Badge className="bg-green-600 text-white">
            <Check className="mr-1 size-3" />
            使用中
          </Badge>
        ) : (
          <Badge variant="outline">未启用</Badge>
        )}
      </TableCell>
      <TableCell className="font-medium">{config.name}</TableCell>
      <TableCell>
        <Badge variant="secondary">{config.provider}</Badge>
      </TableCell>
      <TableCell className="font-mono text-sm">{config.model_name}</TableCell>
      <TableCell className="font-mono text-xs text-muted-foreground">
        {config.api_key_preview}
      </TableCell>
      <TableCell>
        <div className="flex items-center gap-1">
          {!config.is_active && (
            <Button
              variant="outline"
              size="sm"
              onClick={onActivate}
              disabled={isActivating}
              aria-label={`Activate ${config.name}`}
            >
              <Zap className="size-3" />
              启用
            </Button>
          )}
          <Button
            variant="ghost"
            size="sm"
            onClick={onEdit}
            aria-label={`Edit ${config.name}`}
          >
            <Pencil className="size-4" />
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={onDelete}
            disabled={isDeleting}
            aria-label={`Delete ${config.name}`}
          >
            <Trash2 className="text-destructive size-4" />
          </Button>
        </div>
      </TableCell>
    </TableRow>
  );
}

function PresetsGuide({ presets }: { presets: LlmPreset[] }) {
  const providerPresets = useMemo(
    () => presets.filter((p) => p.models.length > 0),
    [presets]
  );

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">支持的供应商</CardTitle>
        <CardDescription>
          内置常用供应商预设，支持所有 OpenAI 兼容格式的 API 接口
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {providerPresets.map((preset) => (
            <div
              key={preset.name}
              className="rounded-lg border p-3 text-sm"
            >
              <div className="flex items-center gap-2">
                <span className="font-medium">{preset.name}</span>
                {preset.free_tier && (
                  <Badge variant="secondary" className="text-xs">
                    有免费额度
                  </Badge>
                )}
              </div>
              <p className="text-muted-foreground mt-1 text-xs">
                {preset.description}
              </p>
              <div className="mt-2 flex flex-wrap gap-1">
                {preset.models.slice(0, 3).map((m) => (
                  <Badge key={m} variant="outline" className="text-xs">
                    {m}
                  </Badge>
                ))}
                {preset.models.length > 3 && (
                  <Badge variant="outline" className="text-xs">
                    +{preset.models.length - 3}
                  </Badge>
                )}
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

export default function SettingsPage() {
  const [showForm, setShowForm] = useState(true);

  const { data: presets = [] } = useQuery({
    queryKey: ["llm-presets"],
    queryFn: () => api.llm.presets(),
  });

  const { data: configs = [], isLoading: isLoadingConfigs } = useQuery({
    queryKey: ["llm-configs"],
    queryFn: () => api.llm.configs(),
  });

  const handleAddSuccess = useCallback(() => {
    setShowForm(false);
    setTimeout(() => setShowForm(true), 100);
  }, []);

  return (
    <div className="container mx-auto max-w-6xl space-y-6 py-8 px-4">
      <div>
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
          <Settings className="size-8" />
          模型配置
        </h1>
        <p className="text-muted-foreground mt-1">
          配置 AI 模型供应商，用于引物探针设计
        </p>
      </div>

      <ConfigTable configs={configs} presets={presets} isLoading={isLoadingConfigs} />

      {showForm && (
        <AddConfigForm presets={presets} onSuccess={handleAddSuccess} />
      )}

      <PresetsGuide presets={presets} />
    </div>
  );
}
