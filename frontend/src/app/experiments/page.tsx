/**
 * 功能：实验结果分析页面
 * 作用：上传实验结果文件，展示分析数据表格及Ct值趋势图表
 * 创建时间：2026-02-26
 * 最后修改：2026-02-26
 */
"use client";

import { useState, useMemo, useCallback, useRef } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { TestTubes, Upload, BarChart3, Download } from "lucide-react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
  Legend as RechartsLegend,
  ResponsiveContainer,
} from "recharts";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableHeader,
  TableBody,
  TableHead,
  TableRow,
  TableCell,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import {
  api,
  type ProjectSummary,
  type ExperimentDetail,
  type AnalysisResult,
  type CombinationAnalysis,
} from "@/lib/api";

const LINE_COLORS = [
  "#2563eb",
  "#16a34a",
  "#ea580c",
  "#9333ea",
  "#dc2626",
] as const;

const MAX_CHART_LINES = 5;

const CONCENTRATION_LABELS: Record<string, string> = {
  "1e5": "10^5",
  "1e6": "10^6",
  "1e7": "10^7",
  "1e8": "10^8",
};

function formatConcentrationLabel(key: string): string {
  return CONCENTRATION_LABELS[key] ?? key;
}

function getScoreBadgeVariant(
  score: number
): "default" | "secondary" | "destructive" {
  const HIGH_SCORE_THRESHOLD = 80;
  const MEDIUM_SCORE_THRESHOLD = 50;

  if (score >= HIGH_SCORE_THRESHOLD) {
    return "default";
  }
  if (score >= MEDIUM_SCORE_THRESHOLD) {
    return "secondary";
  }
  return "destructive";
}

function sortCombinationsByScore(
  combinations: CombinationAnalysis[]
): CombinationAnalysis[] {
  return [...combinations].sort((a, b) => b.score - a.score);
}

function buildChartData(
  combinations: CombinationAnalysis[]
): Array<Record<string, string | number | null>> {
  const concentrationKeys = new Set<string>();

  for (const combo of combinations) {
    for (const key of Object.keys(combo.ct_values)) {
      concentrationKeys.add(key);
    }
  }

  const sortedKeys = Array.from(concentrationKeys).sort();

  return sortedKeys.map((concKey) => {
    const point: Record<string, string | number | null> = {
      concentration: formatConcentrationLabel(concKey),
    };

    for (const combo of combinations) {
      point[combo.combination_name] = combo.ct_values[concKey] ?? null;
    }

    return point;
  });
}

function UploadSection({
  projects,
  isLoadingProjects,
  selectedProjectId,
  onProjectChange,
  experimentName,
  onExperimentNameChange,
  runDate,
  onRunDateChange,
  selectedFile,
  onFileSelect,
  onSubmit,
  isSubmitting,
}: {
  projects: ProjectSummary[];
  isLoadingProjects: boolean;
  selectedProjectId: string;
  onProjectChange: (value: string) => void;
  experimentName: string;
  onExperimentNameChange: (value: string) => void;
  runDate: string;
  onRunDateChange: (value: string) => void;
  selectedFile: File | null;
  onFileSelect: (file: File | null) => void;
  onSubmit: () => void;
  isSubmitting: boolean;
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <TestTubes className="size-5" />
          上传实验结果
        </CardTitle>
        <CardDescription>
          创建实验并上传 qPCR 结果数据
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="grid gap-6 sm:grid-cols-2">
          <ProjectDropdown
            projects={projects}
            isLoading={isLoadingProjects}
            value={selectedProjectId}
            onChange={onProjectChange}
          />
          <div className="space-y-2">
            <Label htmlFor="experiment-name">实验名称</Label>
            <Input
              id="experiment-name"
              placeholder="例如 qPCR Run 001"
              value={experimentName}
              onChange={(e) => onExperimentNameChange(e.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="run-date">实验日期</Label>
            <Input
              id="run-date"
              type="date"
              value={runDate}
              onChange={(e) => onRunDateChange(e.target.value)}
            />
          </div>
          <FileDropZone
            selectedFile={selectedFile}
            onFileSelect={onFileSelect}
          />
          <div className="flex items-end sm:col-span-2">
            <Button
              onClick={onSubmit}
              disabled={
                !selectedProjectId ||
                !experimentName ||
                !selectedFile ||
                isSubmitting
              }
            >
              <Upload className="size-4" />
              {isSubmitting ? "上传中..." : "创建并上传"}
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function ProjectDropdown({
  projects,
  isLoading,
  value,
  onChange,
}: {
  projects: ProjectSummary[];
  isLoading: boolean;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <div className="space-y-2">
      <Label>项目</Label>
      <Select value={value} onValueChange={onChange} disabled={isLoading}>
        <SelectTrigger className="w-full">
          <SelectValue
            placeholder={isLoading ? "加载中..." : "选择项目"}
          />
        </SelectTrigger>
        <SelectContent>
          {projects.map((project) => (
            <SelectItem key={project.id} value={project.id}>
              {project.name}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}

function FileDropZone({
  selectedFile,
  onFileSelect,
}: {
  selectedFile: File | null;
  onFileSelect: (file: File | null) => void;
}) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isDragOver, setIsDragOver] = useState(false);

  const handleDrop = useCallback(
    (e: React.DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setIsDragOver(false);
      const droppedFile = e.dataTransfer.files[0];
      if (droppedFile) {
        onFileSelect(droppedFile);
      }
    },
    [onFileSelect]
  );

  const handleDragOver = useCallback(
    (e: React.DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setIsDragOver(true);
    },
    []
  );

  const handleDragLeave = useCallback(() => {
    setIsDragOver(false);
  }, []);

  const handleClick = useCallback(() => {
    fileInputRef.current?.click();
  }, []);

  const handleFileChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0] ?? null;
      onFileSelect(file);
    },
    [onFileSelect]
  );

  return (
    <div className="space-y-2">
      <Label>结果文件</Label>
      <div
        role="button"
        tabIndex={0}
        aria-label="拖放文件到此处或点击选择"
        className={`flex min-h-[80px] cursor-pointer flex-col items-center justify-center rounded-md border-2 border-dashed p-4 transition-colors ${
          isDragOver
            ? "border-primary bg-primary/5"
            : "border-muted-foreground/25 hover:border-muted-foreground/50"
        }`}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={handleClick}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            handleClick();
          }
        }}
      >
        <Upload className="mb-2 size-5 text-muted-foreground" />
        {selectedFile ? (
          <p className="text-sm font-medium">{selectedFile.name}</p>
        ) : (
          <p className="text-sm text-muted-foreground">
            拖放文件到此处或点击选择
          </p>
        )}
        <input
          ref={fileInputRef}
          type="file"
          accept=".csv,.xlsx,.xls,.tsv"
          className="hidden"
          onChange={handleFileChange}
        />
      </div>
    </div>
  );
}

function AnalysisSummary({
  analysis,
}: {
  analysis: AnalysisResult;
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <BarChart3 className="size-5" />
          分析摘要
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-sm leading-relaxed">{analysis.summary}</p>
        {analysis.best_combinations.length > 0 && (
          <div className="space-y-2">
            <p className="text-sm font-medium">最佳组合：</p>
            <div className="flex flex-wrap gap-2">
              {analysis.best_combinations.map((name) => (
                <Badge key={name} variant="default">
                  {name}
                </Badge>
              ))}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function AnalysisTable({
  combinations,
  bestCombinations,
}: {
  combinations: CombinationAnalysis[];
  bestCombinations: string[];
}) {
  const sorted = useMemo(
    () => sortCombinationsByScore(combinations),
    [combinations]
  );

  const concentrationKeys = useMemo(() => {
    const keys = new Set<string>();
    for (const combo of combinations) {
      for (const key of Object.keys(combo.ct_values)) {
        keys.add(key);
      }
    }
    return Array.from(keys).sort();
  }, [combinations]);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Download className="size-5" />
          详细结果
        </CardTitle>
        <CardDescription>
          按评分排序（从高到低）
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>组合名称</TableHead>
                {concentrationKeys.map((key) => (
                  <TableHead key={key} className="text-right">
                    Ct ({formatConcentrationLabel(key)})
                  </TableHead>
                ))}
                <TableHead className="text-right">扩增效率 (%)</TableHead>
                <TableHead className="text-right">R2</TableHead>
                <TableHead className="text-right">评分</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {sorted.map((combo) => (
                <AnalysisTableRow
                  key={combo.combination_name}
                  combo={combo}
                  concentrationKeys={concentrationKeys}
                  isBest={bestCombinations.includes(combo.combination_name)}
                />
              ))}
            </TableBody>
          </Table>
        </div>
      </CardContent>
    </Card>
  );
}

function AnalysisTableRow({
  combo,
  concentrationKeys,
  isBest,
}: {
  combo: CombinationAnalysis;
  concentrationKeys: string[];
  isBest: boolean;
}) {
  const EFFICIENCY_PERCENT = 100;

  return (
    <TableRow className={isBest ? "bg-green-50 dark:bg-green-950/20" : ""}>
      <TableCell className="font-medium">
        {combo.combination_name}
        {isBest && (
          <Badge variant="default" className="ml-2 bg-green-600">
            Best
          </Badge>
        )}
      </TableCell>
      {concentrationKeys.map((key) => (
        <TableCell key={key} className="text-right">
          {combo.ct_values[key] != null
            ? (combo.ct_values[key] as number).toFixed(2)
            : "-"}
        </TableCell>
      ))}
      <TableCell className="text-right">
        {(combo.amplification_efficiency * EFFICIENCY_PERCENT).toFixed(1)}
      </TableCell>
      <TableCell className="text-right">
        {combo.r_squared.toFixed(4)}
      </TableCell>
      <TableCell className="text-right">
        <Badge variant={getScoreBadgeVariant(combo.score)}>
          {combo.score.toFixed(1)}
        </Badge>
      </TableCell>
    </TableRow>
  );
}

function CtChart({
  combinations,
}: {
  combinations: CombinationAnalysis[];
}) {
  const topCombinations = useMemo(() => {
    const sorted = sortCombinationsByScore(combinations);
    return sorted.slice(0, MAX_CHART_LINES);
  }, [combinations]);

  const chartData = useMemo(
    () => buildChartData(topCombinations),
    [topCombinations]
  );

  if (topCombinations.length === 0) {
    return null;
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <BarChart3 className="size-5" />
          Ct 值 vs 浓度 (Top {topCombinations.length})
        </CardTitle>
        <CardDescription>
          标准曲线：不同模板浓度下的 Ct 值变化
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="h-[400px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart
              data={chartData}
              margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis
                dataKey="concentration"
                label={{
                  value: "浓度",
                  position: "insideBottom",
                  offset: -5,
                }}
              />
              <YAxis
                label={{
                  value: "Ct 值",
                  angle: -90,
                  position: "insideLeft",
                }}
              />
              <RechartsTooltip />
              <RechartsLegend />
              {topCombinations.map((combo, index) => (
                <Line
                  key={combo.combination_name}
                  type="monotone"
                  dataKey={combo.combination_name}
                  stroke={LINE_COLORS[index % LINE_COLORS.length]}
                  strokeWidth={2}
                  dot={{ r: 4 }}
                  activeDot={{ r: 6 }}
                  connectNulls
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}

export default function ExperimentsPage() {
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [experimentName, setExperimentName] = useState("");
  const [runDate, setRunDate] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [activeExperiment, setActiveExperiment] =
    useState<ExperimentDetail | null>(null);
  const [analysisResult, setAnalysisResult] =
    useState<AnalysisResult | null>(null);

  const { data: projects = [], isLoading: isLoadingProjects } = useQuery({
    queryKey: ["projects"],
    queryFn: () => api.projects.list(),
  });

  const createAndUploadMutation = useMutation({
    mutationFn: async () => {
      if (!selectedProjectId || !selectedFile) {
        throw new Error("Project and file are required");
      }

      const experiment = await api.experiments.create(selectedProjectId, {
        name: experimentName,
        run_date: runDate || undefined,
      });

      await api.experiments.uploadResults(experiment.id, selectedFile);

      const analysis = await api.experiments.analyze(experiment.id);

      return { experiment, analysis };
    },
    onSuccess: ({ experiment, analysis }) => {
      setActiveExperiment(experiment);
      setAnalysisResult(analysis);
    },
  });

  const handleSubmit = useCallback(() => {
    createAndUploadMutation.mutate();
  }, [createAndUploadMutation]);

  return (
    <div className="container mx-auto max-w-6xl space-y-6 p-6">
      <h1 className="text-2xl font-bold">实验结果分析</h1>

      <UploadSection
        projects={projects}
        isLoadingProjects={isLoadingProjects}
        selectedProjectId={selectedProjectId}
        onProjectChange={setSelectedProjectId}
        experimentName={experimentName}
        onExperimentNameChange={setExperimentName}
        runDate={runDate}
        onRunDateChange={setRunDate}
        selectedFile={selectedFile}
        onFileSelect={setSelectedFile}
        onSubmit={handleSubmit}
        isSubmitting={createAndUploadMutation.isPending}
      />

      {createAndUploadMutation.isError && (
        <Card className="border-destructive">
          <CardContent className="pt-6">
            <p className="text-sm text-destructive">
              创建实验失败：{" "}
              {createAndUploadMutation.error instanceof Error
                ? createAndUploadMutation.error.message
                : "Unknown error"}
            </p>
          </CardContent>
        </Card>
      )}

      {activeExperiment && analysisResult && (
        <AnalysisResultsSection
          experiment={activeExperiment}
          analysis={analysisResult}
        />
      )}
    </div>
  );
}

function AnalysisResultsSection({
  experiment,
  analysis,
}: {
  experiment: ExperimentDetail;
  analysis: AnalysisResult;
}) {
  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <h2 className="text-xl font-semibold">{experiment.name}</h2>
        <Badge variant="secondary">
          {experiment.run_date || experiment.created_at.split("T")[0]}
        </Badge>
        <Badge variant="outline">
          {experiment.result_count} 条结果
        </Badge>
      </div>

      <AnalysisSummary analysis={analysis} />

      <CtChart combinations={analysis.combinations} />

      <AnalysisTable
        combinations={analysis.combinations}
        bestCombinations={analysis.best_combinations}
      />
    </div>
  );
}
