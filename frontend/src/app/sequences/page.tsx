/**
 * 功能：序列预处理工具页面
 * 作用：从 NCBI 获取序列并执行长度过滤、模糊碱基过滤、去重等预处理操作
 * 创建时间：2026-02-26
 * 最后修改：2026-02-26
 */
"use client";

import { useCallback, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileSearch, Download, ArrowRight, Check, X, Loader2 } from "lucide-react";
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
  api,
  type ProjectSummary,
  type SequenceSummary,
  type PreprocessStats,
} from "@/lib/api";

const NEW_PROJECT_VALUE = "__new__";
const DEFAULT_MAX_RESULTS = 50;
const DEFAULT_MIN_LENGTH = 100;
const DEFAULT_MAX_LENGTH = 5000;
const DEFAULT_MAX_AMBIGUOUS_PCT = 5;

interface FetchFormState {
  projectId: string;
  newProjectName: string;
  pathogen: string;
  gene: string;
  maxResults: number;
}

interface PreprocessFormState {
  minLength: number;
  maxLength: number;
  maxAmbiguousPct: number;
}

interface PipelineStepProps {
  label: string;
  count: number;
  isLast?: boolean;
}

function PipelineStep({ label, count, isLast = false }: PipelineStepProps) {
  return (
    <div className="flex items-center gap-3">
      <Card className="min-w-[140px] py-4">
        <CardContent className="flex flex-col items-center gap-1 px-4 py-0">
          <span className="text-2xl font-bold">{count}</span>
          <span className="text-muted-foreground text-xs text-center">{label}</span>
        </CardContent>
      </Card>
      {!isLast && (
        <ArrowRight className="text-muted-foreground size-5 shrink-0" aria-hidden="true" />
      )}
    </div>
  );
}

function FetchSection({
  projects,
  isLoadingProjects,
  onFetch,
  isFetching,
  fetchedCount,
}: {
  projects: ProjectSummary[];
  isLoadingProjects: boolean;
  onFetch: (form: FetchFormState) => void;
  isFetching: boolean;
  fetchedCount: number | null;
}) {
  const [form, setForm] = useState<FetchFormState>({
    projectId: "",
    newProjectName: "",
    pathogen: "",
    gene: "",
    maxResults: DEFAULT_MAX_RESULTS,
  });

  const isNewProject = form.projectId === NEW_PROJECT_VALUE;

  const canSubmit =
    form.pathogen.trim() !== "" &&
    form.gene.trim() !== "" &&
    form.projectId !== "" &&
    (!isNewProject || form.newProjectName.trim() !== "");

  const handleSubmit = useCallback(() => {
    if (!canSubmit) {
      return;
    }
    onFetch(form);
  }, [canSubmit, form, onFetch]);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <FileSearch className="size-5" aria-hidden="true" />
          NCBI 序列获取
        </CardTitle>
        <CardDescription>
          从 NCBI 数据库获取病原体基因序列用于引物设计
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="space-y-2">
            <Label htmlFor="project-select">项目</Label>
            <Select
              value={form.projectId}
              onValueChange={(value) =>
                setForm((prev) => ({ ...prev, projectId: value }))
              }
            >
              <SelectTrigger id="project-select" className="w-full">
                <SelectValue placeholder={isLoadingProjects ? "加载中..." : "选择项目"} />
              </SelectTrigger>
              <SelectContent>
                {projects.map((project) => (
                  <SelectItem key={project.id} value={project.id}>
                    {project.name}
                  </SelectItem>
                ))}
                <SelectItem value={NEW_PROJECT_VALUE}>+ 创建新项目</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {isNewProject && (
            <div className="space-y-2">
              <Label htmlFor="new-project-name">新项目名称</Label>
              <Input
                id="new-project-name"
                placeholder="输入项目名称"
                value={form.newProjectName}
                onChange={(e) =>
                  setForm((prev) => ({ ...prev, newProjectName: e.target.value }))
                }
              />
            </div>
          )}

          <div className="space-y-2">
            <Label htmlFor="pathogen-input">病原体名称</Label>
            <Input
              id="pathogen-input"
              placeholder="例如: 大肠杆菌 或 Escherichia coli"
              value={form.pathogen}
              onChange={(e) =>
                setForm((prev) => ({ ...prev, pathogen: e.target.value }))
              }
            />
            <p className="text-xs text-muted-foreground">
              支持常见中文病原体名自动转换，但更推荐标准英文学名
            </p>
          </div>

          <div className="space-y-2">
            <Label htmlFor="gene-input">基因名称</Label>
            <Input
              id="gene-input"
              placeholder="例如: N gene"
              value={form.gene}
              onChange={(e) =>
                setForm((prev) => ({ ...prev, gene: e.target.value }))
              }
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="max-results-input">最大结果数</Label>
            <Input
              id="max-results-input"
              type="number"
              min={1}
              max={500}
              value={form.maxResults}
              onChange={(e) =>
                setForm((prev) => ({
                  ...prev,
                  maxResults: Number(e.target.value) || DEFAULT_MAX_RESULTS,
                }))
              }
            />
          </div>
        </div>

        <div className="flex items-center gap-4">
          <Button onClick={handleSubmit} disabled={!canSubmit || isFetching}>
            {isFetching ? (
              <Loader2 className="size-4 animate-spin" aria-hidden="true" />
            ) : (
              <Download className="size-4" aria-hidden="true" />
            )}
            {isFetching ? "获取中..." : "从 NCBI 获取"}
          </Button>

          {fetchedCount !== null && (
            <span className="text-muted-foreground text-sm">
              已获取 {fetchedCount} 条序列
            </span>
          )}
        </div>
      </CardContent>
    </Card>
  );
}

function PreprocessSection({
  fetchedCount,
  onPreprocess,
  isPreprocessing,
}: {
  fetchedCount: number;
  onPreprocess: (params: PreprocessFormState) => void;
  isPreprocessing: boolean;
}) {
  const [params, setParams] = useState<PreprocessFormState>({
    minLength: DEFAULT_MIN_LENGTH,
    maxLength: DEFAULT_MAX_LENGTH,
    maxAmbiguousPct: DEFAULT_MAX_AMBIGUOUS_PCT,
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle>预处理参数</CardTitle>
        <CardDescription>
          共获取 {fetchedCount} 条序列，配置过滤参数后执行预处理
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div className="space-y-2">
            <Label htmlFor="min-length-input">最小长度 (bp)</Label>
            <Input
              id="min-length-input"
              type="number"
              min={1}
              value={params.minLength}
              onChange={(e) =>
                setParams((prev) => ({
                  ...prev,
                  minLength: Number(e.target.value) || DEFAULT_MIN_LENGTH,
                }))
              }
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="max-length-input">最大长度 (bp)</Label>
            <Input
              id="max-length-input"
              type="number"
              min={1}
              value={params.maxLength}
              onChange={(e) =>
                setParams((prev) => ({
                  ...prev,
                  maxLength: Number(e.target.value) || DEFAULT_MAX_LENGTH,
                }))
              }
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="ambiguous-pct-input">最大模糊碱基 (%)</Label>
            <Input
              id="ambiguous-pct-input"
              type="number"
              min={0}
              max={100}
              value={params.maxAmbiguousPct}
              onChange={(e) =>
                setParams((prev) => ({
                  ...prev,
                  maxAmbiguousPct: Number(e.target.value) || DEFAULT_MAX_AMBIGUOUS_PCT,
                }))
              }
            />
          </div>
        </div>

        <Button
          onClick={() => onPreprocess(params)}
          disabled={isPreprocessing}
        >
          {isPreprocessing ? (
            <Loader2 className="size-4 animate-spin" aria-hidden="true" />
          ) : (
            <FileSearch className="size-4" aria-hidden="true" />
          )}
          {isPreprocessing ? "处理中..." : "执行预处理"}
        </Button>
      </CardContent>
    </Card>
  );
}

function StatsSection({ stats }: { stats: PreprocessStats }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>预处理统计</CardTitle>
        <CardDescription>序列过滤管道各阶段结果</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="flex flex-wrap items-center gap-3">
          <PipelineStep label="初始数量" count={stats.initial_count} />
          <PipelineStep label="长度过滤后" count={stats.length_filtered} />
          <PipelineStep label="模糊碱基过滤后" count={stats.ambiguous_filtered} />
          <PipelineStep label="去重后" count={stats.duplicates_removed} />
          <PipelineStep label="最终数量" count={stats.final_count} isLast />
        </div>
      </CardContent>
    </Card>
  );
}

function SequenceTable({ sequences }: { sequences: SequenceSummary[] }) {
  if (sequences.length === 0) {
    return (
      <Card>
        <CardContent className="py-8 text-center">
          <p className="text-muted-foreground">暂无序列数据</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>序列列表</CardTitle>
        <CardDescription>共 {sequences.length} 条序列</CardDescription>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Accession</TableHead>
              <TableHead>Organism</TableHead>
              <TableHead>Length (bp)</TableHead>
              <TableHead>Orientation</TableHead>
              <TableHead>Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {sequences.map((seq) => (
              <TableRow key={seq.id}>
                <TableCell className="font-mono text-sm">{seq.accession}</TableCell>
                <TableCell>{seq.organism}</TableCell>
                <TableCell>{seq.sequence_length}</TableCell>
                <TableCell>{seq.orientation}</TableCell>
                <TableCell>
                  {seq.is_valid ? (
                    <Badge className="bg-green-600 text-white">
                      <Check className="size-3" aria-hidden="true" />
                      Valid
                    </Badge>
                  ) : (
                    <Badge variant="destructive">
                      <X className="size-3" aria-hidden="true" />
                      Filtered
                    </Badge>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}

export default function SequencesPage() {
  const queryClient = useQueryClient();
  const [activeProjectId, setActiveProjectId] = useState<string | null>(null);
  const [fetchedCount, setFetchedCount] = useState<number | null>(null);
  const [preprocessStats, setPreprocessStats] = useState<PreprocessStats | null>(null);

  const projectsQuery = useQuery({
    queryKey: ["projects"],
    queryFn: () => api.projects.list(),
  });

  const sequencesQuery = useQuery({
    queryKey: ["sequences", activeProjectId],
    queryFn: () => {
      if (!activeProjectId) {
        throw new Error("No project selected");
      }
      return api.sequences.list(activeProjectId);
    },
    enabled: activeProjectId !== null,
  });

  const createProjectMutation = useMutation({
    mutationFn: (data: { name: string; pathogen: string; gene: string }) =>
      api.projects.create({
        name: data.name,
        pathogen_name: data.pathogen,
        gene_name: data.gene,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
  });

  const fetchMutation = useMutation({
    mutationFn: (params: { projectId: string; pathogen: string; gene: string; maxResults: number }) =>
      api.sequences.fetch(params.projectId, {
        pathogen: params.pathogen,
        gene: params.gene,
        max_results: params.maxResults,
      }),
    onSuccess: (data, variables) => {
      setFetchedCount(data.fetched_count);
      setActiveProjectId(variables.projectId);
      queryClient.invalidateQueries({ queryKey: ["sequences", variables.projectId] });
    },
  });

  const preprocessMutation = useMutation({
    mutationFn: (params: { projectId: string; preprocessParams: PreprocessFormState }) =>
      api.sequences.preprocess(params.projectId, {
        min_length: params.preprocessParams.minLength,
        max_length: params.preprocessParams.maxLength,
        max_ambiguous_pct: params.preprocessParams.maxAmbiguousPct,
      }),
    onSuccess: (data) => {
      setPreprocessStats(data);
      if (activeProjectId) {
        queryClient.invalidateQueries({ queryKey: ["sequences", activeProjectId] });
      }
    },
  });

  const handleFetch = useCallback(
    async (form: FetchFormState) => {
      let projectId = form.projectId;

      if (form.projectId === NEW_PROJECT_VALUE) {
        const project = await createProjectMutation.mutateAsync({
          name: form.newProjectName,
          pathogen: form.pathogen,
          gene: form.gene,
        });
        projectId = project.id;
      }

      setActiveProjectId(projectId);
      setPreprocessStats(null);
      fetchMutation.mutate({
        projectId,
        pathogen: form.pathogen,
        gene: form.gene,
        maxResults: form.maxResults,
      });
    },
    [createProjectMutation, fetchMutation]
  );

  const handlePreprocess = useCallback(
    (params: PreprocessFormState) => {
      if (!activeProjectId) {
        return;
      }
      preprocessMutation.mutate({
        projectId: activeProjectId,
        preprocessParams: params,
      });
    },
    [activeProjectId, preprocessMutation]
  );

  const projects = useMemo(
    () => projectsQuery.data ?? [],
    [projectsQuery.data]
  );

  const sequences = useMemo(
    () => sequencesQuery.data ?? [],
    [sequencesQuery.data]
  );

  const errorMessage =
    fetchMutation.error?.message ??
    preprocessMutation.error?.message ??
    createProjectMutation.error?.message ??
    null;

  return (
    <div className="container mx-auto max-w-6xl space-y-6 py-8 px-4">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">序列预处理</h1>
        <p className="text-muted-foreground mt-1">
          从 NCBI 获取序列并执行质量过滤与预处理
        </p>
      </div>

      {errorMessage && (
        <Card className="border-destructive">
          <CardContent className="py-4">
            <p className="text-destructive text-sm">{errorMessage}</p>
          </CardContent>
        </Card>
      )}

      <FetchSection
        projects={projects}
        isLoadingProjects={projectsQuery.isLoading}
        onFetch={handleFetch}
        isFetching={fetchMutation.isPending || createProjectMutation.isPending}
        fetchedCount={fetchedCount}
      />

      {fetchedCount !== null && fetchedCount > 0 && (
        <PreprocessSection
          fetchedCount={fetchedCount}
          onPreprocess={handlePreprocess}
          isPreprocessing={preprocessMutation.isPending}
        />
      )}

      {preprocessStats && <StatsSection stats={preprocessStats} />}

      {activeProjectId && (
        <SequenceTable sequences={sequences} />
      )}
    </div>
  );
}
