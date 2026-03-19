/**
 * 功能：引物探针设计页面
 * 作用：用户输入病原体和基因名称，通过AI推荐引物探针组合，展示设计结果
 * 创建时间：2026-02-26
 * 最后修改：2026-02-26
 */
"use client";

import { useState, useCallback } from "react";
import { useMutation } from "@tanstack/react-query";
import {
  FlaskConical,
  Loader2,
  Check,
  ChevronDown,
  ChevronUp,
  Download,
  Settings2,
  Play,
  CheckCircle2,
  Circle,
  XCircle,
  ThumbsUp,
  ThumbsDown,
  Dna,
  Search,
  Cpu,
  Sparkles,
} from "lucide-react";

import { api } from "@/lib/api";
import type { PrimerSetDetail, DesignParams } from "@/lib/api";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";

/* -------------------------------------------------------------------------- */
/*                                   Types                                    */
/* -------------------------------------------------------------------------- */

type StepStatus = "pending" | "running" | "done" | "error";

interface WorkflowStep {
  id: string;
  label: string;
  status: StepStatus;
  icon: React.ReactNode;
  errorMessage?: string;
}

interface FormState {
  pathogen: string;
  gene: string;
  ampliconMin: number;
  ampliconMax: number;
  tmMin: number;
  tmMax: number;
  probeLabel: string;
  numSets: number;
}

const DEFAULT_FORM_STATE: FormState = {
  pathogen: "",
  gene: "",
  ampliconMin: 80,
  ampliconMax: 200,
  tmMin: 55,
  tmMax: 65,
  probeLabel: "CY5",
  numSets: 5,
};

const PROBE_LABEL_OPTIONS = ["CY5", "VIC", "FAM"] as const;

const STEP_DEFINITIONS = [
  { id: "fetch", label: "正在从 NCBI 获取序列...", icon: <Search className="size-4" /> },
  { id: "preprocess", label: "正在预处理序列...", icon: <Cpu className="size-4" /> },
  { id: "design", label: "AI 正在设计引物探针组合...", icon: <Sparkles className="size-4" /> },
  { id: "complete", label: "设计完成!", icon: <CheckCircle2 className="size-4" /> },
] as const;

/* -------------------------------------------------------------------------- */
/*                            Step Status Icon                                */
/* -------------------------------------------------------------------------- */

function StepStatusIcon({ status }: { status: StepStatus }) {
  switch (status) {
    case "running":
      return <Loader2 className="size-4 animate-spin text-primary" />;
    case "done":
      return <Check className="size-4 text-green-600" />;
    case "error":
      return <XCircle className="size-4 text-destructive" />;
    default:
      return <Circle className="size-4 text-muted-foreground" />;
  }
}

/* -------------------------------------------------------------------------- */
/*                             Score Badge                                    */
/* -------------------------------------------------------------------------- */

function ScoreBadge({ score }: { score: number }) {
  const normalized = score <= 1 ? score * 100 : score;
  const rounded = Math.round(normalized);

  if (rounded >= 80) {
    return (
      <Badge className="bg-green-100 text-green-800 hover:bg-green-100 dark:bg-green-900/30 dark:text-green-400">
        {rounded}
      </Badge>
    );
  }
  if (rounded >= 60) {
    return (
      <Badge className="bg-yellow-100 text-yellow-800 hover:bg-yellow-100 dark:bg-yellow-900/30 dark:text-yellow-400">
        {rounded}
      </Badge>
    );
  }
  return (
    <Badge className="bg-red-100 text-red-800 hover:bg-red-100 dark:bg-red-900/30 dark:text-red-400">
      {rounded}
    </Badge>
  );
}

/* -------------------------------------------------------------------------- */
/*                          Primer Detail Cell                                */
/* -------------------------------------------------------------------------- */

function PrimerDetailCell({
  sequence,
  tm,
  gc,
}: {
  sequence: string;
  tm: number;
  gc: number;
}) {
  return (
    <div className="space-y-1">
      <p className="font-mono text-xs leading-relaxed break-all">{sequence}</p>
      <div className="flex items-center gap-2 text-xs text-muted-foreground">
        <span>Tm: {tm.toFixed(1)} C</span>
        <span className="text-border">|</span>
        <span>GC: {gc.toFixed(1)}%</span>
      </div>
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/*                          Advanced Options Panel                            */
/* -------------------------------------------------------------------------- */

function AdvancedOptions({
  form,
  onUpdate,
}: {
  form: FormState;
  onUpdate: (patch: Partial<FormState>) => void;
}) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded-lg border bg-muted/30">
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        className="flex w-full items-center justify-between px-4 py-3 text-sm font-medium hover:bg-muted/50 transition-colors"
        aria-expanded={expanded}
      >
        <span className="flex items-center gap-2">
          <Settings2 className="size-4 text-muted-foreground" />
          高级选项
        </span>
        {expanded ? (
          <ChevronUp className="size-4 text-muted-foreground" />
        ) : (
          <ChevronDown className="size-4 text-muted-foreground" />
        )}
      </button>

      {expanded && (
        <div className="grid gap-4 border-t px-4 py-4 sm:grid-cols-2">
          <div className="space-y-2">
            <Label htmlFor="amplicon-min">扩增子最小长度 (bp)</Label>
            <Input
              id="amplicon-min"
              type="number"
              min={50}
              max={500}
              value={form.ampliconMin}
              onChange={(e) => onUpdate({ ampliconMin: Number(e.target.value) })}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="amplicon-max">扩增子最大长度 (bp)</Label>
            <Input
              id="amplicon-max"
              type="number"
              min={50}
              max={500}
              value={form.ampliconMax}
              onChange={(e) => onUpdate({ ampliconMax: Number(e.target.value) })}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="tm-min">Tm 最低值 (C)</Label>
            <Input
              id="tm-min"
              type="number"
              min={40}
              max={80}
              value={form.tmMin}
              onChange={(e) => onUpdate({ tmMin: Number(e.target.value) })}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="tm-max">Tm 最高值 (C)</Label>
            <Input
              id="tm-max"
              type="number"
              min={40}
              max={80}
              value={form.tmMax}
              onChange={(e) => onUpdate({ tmMax: Number(e.target.value) })}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="probe-label">探针标记</Label>
            <Select
              value={form.probeLabel}
              onValueChange={(value) => onUpdate({ probeLabel: value })}
            >
              <SelectTrigger id="probe-label" className="w-full">
                <SelectValue placeholder="选择探针标记" />
              </SelectTrigger>
              <SelectContent>
                {PROBE_LABEL_OPTIONS.map((label) => (
                  <SelectItem key={label} value={label}>
                    {label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-2">
            <Label htmlFor="num-sets">生成组数</Label>
            <Input
              id="num-sets"
              type="number"
              min={1}
              max={20}
              value={form.numSets}
              onChange={(e) => onUpdate({ numSets: Number(e.target.value) })}
            />
          </div>
        </div>
      )}
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/*                           Progress Section                                 */
/* -------------------------------------------------------------------------- */

function DesignProgress({ steps }: { steps: WorkflowStep[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          <Dna className="size-5" />
          设计进度
        </CardTitle>
        <CardDescription>
          引物设计流程各阶段进度跟踪
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ol className="relative space-y-4">
          {steps.map((step, index) => (
            <li key={step.id} className="flex items-start gap-3">
              <div className="flex flex-col items-center">
                <div
                  className={cn(
                    "flex size-8 items-center justify-center rounded-full border-2 transition-colors",
                    step.status === "done" && "border-green-500 bg-green-50 dark:bg-green-950",
                    step.status === "running" && "border-primary bg-primary/5",
                    step.status === "error" && "border-destructive bg-destructive/5",
                    step.status === "pending" && "border-muted-foreground/30 bg-muted/50"
                  )}
                >
                  <StepStatusIcon status={step.status} />
                </div>
                {index < steps.length - 1 && (
                  <div
                    className={cn(
                      "mt-1 h-6 w-0.5 rounded-full transition-colors",
                      step.status === "done"
                        ? "bg-green-500"
                        : "bg-muted-foreground/20"
                    )}
                  />
                )}
              </div>
              <div className="pt-1">
                <p
                  className={cn(
                    "text-sm font-medium transition-colors",
                    step.status === "done" && "text-green-700 dark:text-green-400",
                    step.status === "running" && "text-foreground",
                    step.status === "error" && "text-destructive",
                    step.status === "pending" && "text-muted-foreground"
                  )}
                >
                  {step.label}
                </p>
                {step.status === "error" && step.errorMessage && (
                  <p className="mt-0.5 text-xs text-destructive">
                    {step.errorMessage}
                  </p>
                )}
              </div>
            </li>
          ))}
        </ol>
      </CardContent>
    </Card>
  );
}

/* -------------------------------------------------------------------------- */
/*                         Expandable Row Content                             */
/* -------------------------------------------------------------------------- */

function DesignRationale({ text }: { text: string }) {
  return (
    <TableRow>
      <TableCell colSpan={8} className="bg-muted/30 px-6 py-4">
        <div className="space-y-1">
          <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide">
            设计依据
          </p>
          <p className="text-sm leading-relaxed">{text}</p>
        </div>
      </TableCell>
    </TableRow>
  );
}

/* -------------------------------------------------------------------------- */
/*                            Results Table                                   */
/* -------------------------------------------------------------------------- */

function ResultsTable({
  results,
  onUpdateStatus,
  isUpdating,
}: {
  results: PrimerSetDetail[];
  onUpdateStatus: (setId: string, status: string) => void;
  isUpdating: boolean;
}) {
  const [expandedRows, setExpandedRows] = useState<Set<string>>(new Set());

  const toggleRow = useCallback((id: string) => {
    setExpandedRows((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }, []);

  const handleExportCsv = useCallback(() => {
    const headers = [
      "Rank",
      "Name",
      "Forward Primer Seq",
      "Forward Tm",
      "Forward GC%",
      "Reverse Primer Seq",
      "Reverse Tm",
      "Reverse GC%",
      "Probe Seq",
      "Probe Tm",
      "Probe GC%",
      "Probe Label",
      "Amplicon Length",
      "Score",
      "Status",
    ];

    const rows = results.map((set, index) => [
      index + 1,
      set.name,
      set.forward_primer.sequence,
      set.forward_primer.tm.toFixed(1),
      set.forward_primer.gc.toFixed(1),
      set.reverse_primer.sequence,
      set.reverse_primer.tm.toFixed(1),
      set.reverse_primer.gc.toFixed(1),
      set.probe.sequence,
      set.probe.tm.toFixed(1),
      set.probe.gc.toFixed(1),
      set.probe.label,
      set.amplicon_length,
      Math.round(set.score <= 1 ? set.score * 100 : set.score),
      set.status,
    ]);

    const csvContent = [headers, ...rows]
      .map((row) => row.map((cell) => `"${cell}"`).join(","))
      .join("\n");

    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "primer-design-results.csv";
    link.click();
    URL.revokeObjectURL(url);
  }, [results]);

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="flex items-center gap-2 text-base">
              <FlaskConical className="size-5" />
              设计结果
            </CardTitle>
            <CardDescription className="mt-1">
              已生成 {results.length} 套引物探针组合
            </CardDescription>
          </div>
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleExportCsv}
                  aria-label="导出结果为 CSV"
                >
                  <Download className="size-4" />
                  导出 CSV
                </Button>
              </TooltipTrigger>
              <TooltipContent>下载结果为 CSV 文件</TooltipContent>
            </Tooltip>
          </TooltipProvider>
        </div>
      </CardHeader>
      <CardContent className="px-0">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-12 pl-6">#</TableHead>
              <TableHead>名称</TableHead>
              <TableHead>正向引物</TableHead>
              <TableHead>反向引物</TableHead>
              <TableHead>探针</TableHead>
              <TableHead className="text-center">扩增子</TableHead>
              <TableHead className="text-center">评分</TableHead>
              <TableHead className="pr-6 text-right">操作</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {results.map((set, index) => (
              <ResultsTableRow
                key={set.id}
                set={set}
                rank={index + 1}
                isExpanded={expandedRows.has(set.id)}
                onToggle={() => toggleRow(set.id)}
                onUpdateStatus={onUpdateStatus}
                isUpdating={isUpdating}
              />
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}

/* -------------------------------------------------------------------------- */
/*                          Results Table Row                                 */
/* -------------------------------------------------------------------------- */

function ResultsTableRow({
  set,
  rank,
  isExpanded,
  onToggle,
  onUpdateStatus,
  isUpdating,
}: {
  set: PrimerSetDetail;
  rank: number;
  isExpanded: boolean;
  onToggle: () => void;
  onUpdateStatus: (setId: string, status: string) => void;
  isUpdating: boolean;
}) {
  return (
    <>
      <TableRow
        className="cursor-pointer"
        onClick={onToggle}
        aria-expanded={isExpanded}
      >
        <TableCell className="pl-6 font-medium">{rank}</TableCell>
        <TableCell>
          <div className="flex items-center gap-2">
            <span className="font-medium">{set.name}</span>
            {isExpanded ? (
              <ChevronUp className="size-3.5 text-muted-foreground" />
            ) : (
              <ChevronDown className="size-3.5 text-muted-foreground" />
            )}
          </div>
        </TableCell>
        <TableCell>
          <PrimerDetailCell
            sequence={set.forward_primer.sequence}
            tm={set.forward_primer.tm}
            gc={set.forward_primer.gc}
          />
        </TableCell>
        <TableCell>
          <PrimerDetailCell
            sequence={set.reverse_primer.sequence}
            tm={set.reverse_primer.tm}
            gc={set.reverse_primer.gc}
          />
        </TableCell>
        <TableCell>
          <div className="space-y-1">
            <p className="font-mono text-xs leading-relaxed break-all">
              {set.probe.sequence}
            </p>
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <Badge variant="outline" className="text-[10px] px-1.5 py-0">
                {set.probe.label}
              </Badge>
              <span>Tm: {set.probe.tm.toFixed(1)} C</span>
              <span className="text-border">|</span>
              <span>GC: {set.probe.gc.toFixed(1)}%</span>
            </div>
          </div>
        </TableCell>
        <TableCell className="text-center">
          <span className="text-sm font-medium">{set.amplicon_length} bp</span>
        </TableCell>
        <TableCell className="text-center">
          <ScoreBadge score={set.score} />
        </TableCell>
        <TableCell className="pr-6 text-right">
          <div
            className="flex items-center justify-end gap-1"
            onClick={(e) => e.stopPropagation()}
          >
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    variant={set.status === "selected" ? "default" : "ghost"}
                    size="sm"
                    disabled={isUpdating || set.status === "selected"}
                    onClick={() => onUpdateStatus(set.id, "selected")}
                    aria-label={`选用引物组合 ${set.name}`}
                  >
                    <ThumbsUp className="size-3.5" />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>选用该组合</TooltipContent>
              </Tooltip>
            </TooltipProvider>
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    variant={set.status === "rejected" ? "destructive" : "ghost"}
                    size="sm"
                    disabled={isUpdating || set.status === "rejected"}
                    onClick={() => onUpdateStatus(set.id, "rejected")}
                    aria-label={`淘汰引物组合 ${set.name}`}
                  >
                    <ThumbsDown className="size-3.5" />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>淘汰该组合</TooltipContent>
              </Tooltip>
            </TooltipProvider>
          </div>
        </TableCell>
      </TableRow>
      {isExpanded && <DesignRationale text={set.design_rationale} />}
    </>
  );
}

/* -------------------------------------------------------------------------- */
/*                              Main Page                                     */
/* -------------------------------------------------------------------------- */

export default function DesignPage() {
  const [form, setForm] = useState<FormState>(DEFAULT_FORM_STATE);
  const [results, setResults] = useState<PrimerSetDetail[]>([]);
  const [steps, setSteps] = useState<WorkflowStep[]>([]);
  const [isWorkflowRunning, setIsWorkflowRunning] = useState(false);

  const updateForm = useCallback((patch: Partial<FormState>) => {
    setForm((prev) => ({ ...prev, ...patch }));
  }, []);

  const updateStepStatus = useCallback(
    (stepId: string, status: StepStatus, errorMessage?: string) => {
      setSteps((prev) =>
        prev.map((s) =>
          s.id === stepId ? { ...s, status, errorMessage } : s
        )
      );
    },
    []
  );

  const initializeSteps = useCallback((): WorkflowStep[] => {
    return STEP_DEFINITIONS.map((def) => ({
      id: def.id,
      label: def.label,
      status: "pending" as StepStatus,
      icon: def.icon,
    }));
  }, []);

  const validateForm = useCallback((): string | null => {
    if (!form.pathogen.trim()) {
      return "请输入病原体名称";
    }
    if (!form.gene.trim()) {
      return "请输入基因名称";
    }
    if (form.ampliconMin >= form.ampliconMax) {
      return "扩增子最小长度必须小于最大长度";
    }
    if (form.tmMin >= form.tmMax) {
      return "Tm 最低值必须小于最高值";
    }
    if (form.numSets < 1 || form.numSets > 20) {
      return "生成组数必须在 1 到 20 之间";
    }
    return null;
  }, [form]);

  /* ---- Status update mutation ---- */
  const statusMutation = useMutation({
    mutationFn: ({ setId, status }: { setId: string; status: string }) =>
      api.design.updateStatus(setId, status),
    onSuccess: (updatedSet) => {
      setResults((prev) =>
        prev.map((s) => (s.id === updatedSet.id ? updatedSet : s))
      );
    },
  });

  const handleUpdateStatus = useCallback(
    (setId: string, status: string) => {
      statusMutation.mutate({ setId, status });
    },
    [statusMutation]
  );

  /* ---- Design workflow mutation ---- */
  const workflowMutation = useMutation({
    mutationFn: async (): Promise<PrimerSetDetail[]> => {
      const designParams: DesignParams = {
        amplicon_min: form.ampliconMin,
        amplicon_max: form.ampliconMax,
        tm_min: form.tmMin,
        tm_max: form.tmMax,
        probe_label: form.probeLabel,
        num_sets: form.numSets,
      };

      /* Step 1: Create project */
      const project = await api.projects.create({
        name: `${form.pathogen}-${form.gene}-${Date.now()}`,
        pathogen_name: form.pathogen.trim(),
        gene_name: form.gene.trim(),
        description: `Auto-generated design project for ${form.pathogen} ${form.gene}`,
      });

      /* Step 2: Fetch sequences */
      updateStepStatus("fetch", "running");
      const fetchResult = await api.sequences.fetch(project.id, {
        pathogen: form.pathogen.trim(),
        gene: form.gene.trim(),
      });
      if (fetchResult.fetched_count < 1) {
        throw new Error(
          "未从 NCBI 获取到任何序列，请检查病原体/基因名称拼写，优先使用标准学名。"
        );
      }
      updateStepStatus("fetch", "done");

      /* Step 3: Preprocess */
      updateStepStatus("preprocess", "running");
      const preprocessStats = await api.sequences.preprocess(project.id);
      if (preprocessStats.final_count < 1) {
        throw new Error(
          "预处理后没有保留任何有效序列，请放宽过滤条件或更换目标。"
        );
      }
      updateStepStatus("preprocess", "done");

      /* Step 4: Run AI design */
      updateStepStatus("design", "running");
      const primerSets = await api.design.run(project.id, designParams);
      if (primerSets.length < 1) {
        throw new Error("AI 未生成任何引物组合，无法继续后续流程。");
      }
      updateStepStatus("design", "done");

      /* Step 5: Complete */
      updateStepStatus("complete", "done");

      return primerSets;
    },
    onSuccess: (data) => {
      setResults(data);
      setIsWorkflowRunning(false);
    },
    onError: (error: unknown) => {
      setIsWorkflowRunning(false);
      const message =
        error instanceof Error ? error.message : "Unknown error occurred";

      setSteps((prev) => {
        const runningIdx = prev.findIndex((s) => s.status === "running");
        if (runningIdx >= 0) {
          return prev.map((s, i) =>
            i === runningIdx ? { ...s, status: "error" as StepStatus, errorMessage: message } : s
          );
        }
        return prev;
      });
    },
  });

  const handleStartDesign = useCallback(() => {
    const validationError = validateForm();
    if (validationError) {
      return;
    }

    setResults([]);
    const freshSteps = initializeSteps();
    setSteps(freshSteps);
    setIsWorkflowRunning(true);
    workflowMutation.mutate();
  }, [validateForm, initializeSteps, workflowMutation]);

  const validationError = validateForm();
  const isFormEmpty = !form.pathogen.trim() || !form.gene.trim();

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
      {/* Page Header */}
      <div className="mb-8">
        <div className="flex items-center gap-3 mb-2">
          <div className="flex size-10 items-center justify-center rounded-lg bg-primary/10">
            <FlaskConical className="size-5 text-primary" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight">
            引物设计
          </h1>
        </div>
        <p className="text-muted-foreground">
          输入病原体和基因名称，AI 自动生成 qPCR 引物探针组合方案
        </p>
      </div>

      {/* Section 1: Input Form */}
      <Card className="mb-6">
        <CardHeader>
          <CardTitle className="text-base">目标配置</CardTitle>
          <CardDescription>
            指定引物设计的病原体和目标基因
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="pathogen-name">病原体名称</Label>
              <Input
                id="pathogen-name"
                placeholder="例如 大肠杆菌 或 Escherichia coli"
                value={form.pathogen}
                onChange={(e) => updateForm({ pathogen: e.target.value })}
                disabled={isWorkflowRunning}
              />
              <p className="text-xs text-muted-foreground">
                支持常见中文名自动转换为学名，但更推荐直接填写标准英文学名
              </p>
            </div>
            <div className="space-y-2">
              <Label htmlFor="gene-name">基因名称</Label>
              <Input
                id="gene-name"
                placeholder="例如 rpoB"
                value={form.gene}
                onChange={(e) => updateForm({ gene: e.target.value })}
                disabled={isWorkflowRunning}
              />
            </div>
          </div>

          <AdvancedOptions form={form} onUpdate={updateForm} />

          <div className="flex items-center gap-4">
            <Button
              size="lg"
              disabled={isWorkflowRunning || isFormEmpty}
              onClick={handleStartDesign}
              className="min-w-[160px]"
            >
              {isWorkflowRunning ? (
                <>
                  <Loader2 className="size-4 animate-spin" />
                  设计中...
                </>
              ) : (
                <>
                  <Play className="size-4" />
                  开始设计
                </>
              )}
            </Button>
            {!isWorkflowRunning && validationError && !isFormEmpty && (
              <p className="text-sm text-destructive">{validationError}</p>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Section 2: Progress */}
      {steps.length > 0 && (
        <div className="mb-6">
          <DesignProgress steps={steps} />
        </div>
      )}

      {/* Section 3: Results */}
      {results.length > 0 && (
        <ResultsTable
          results={results}
          onUpdateStatus={handleUpdateStatus}
          isUpdating={statusMutation.isPending}
        />
      )}

      {/* Empty state when no workflow has run yet */}
      {steps.length === 0 && results.length === 0 && (
        <Card className="border-dashed">
          <CardContent className="flex flex-col items-center justify-center py-16 text-center">
            <div className="flex size-14 items-center justify-center rounded-full bg-muted mb-4">
              <Dna className="size-7 text-muted-foreground" />
            </div>
            <h3 className="text-lg font-semibold mb-1">暂无设计结果</h3>
            <p className="max-w-sm text-sm text-muted-foreground">
              在上方配置目标病原体和基因，点击「开始设计」生成引物探针组合方案
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
