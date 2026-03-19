/**
 * 功能：96孔板布局页面
 * 作用：根据项目引物组合和浓度生成96孔板布局，支持从项目引物和手动输入两种模式
 * 创建时间：2026-02-26
 * 最后修改：2026-02-27
 */
"use client";

import { useState, useMemo, useCallback } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { Grid3X3, Download, Plus, X } from "lucide-react";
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
import {
  Tooltip,
  TooltipTrigger,
  TooltipContent,
  TooltipProvider,
} from "@/components/ui/tooltip";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  api,
  type ProjectSummary,
  type PlateDetail,
  type PlateData,
  type WellInfo,
} from "@/lib/api";

const ROW_LABELS = ["A", "B", "C", "D", "E", "F", "G", "H"] as const;
const COL_LABELS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] as const;

const CONCENTRATION_OPTIONS = [
  { label: "10^5", value: "10^5" },
  { label: "10^6", value: "10^6" },
  { label: "10^7", value: "10^7" },
  { label: "10^8", value: "10^8" },
] as const;

const WELL_COLOR_PALETTE = [
  "bg-blue-300",
  "bg-green-300",
  "bg-amber-300",
  "bg-rose-300",
  "bg-purple-300",
  "bg-cyan-300",
  "bg-orange-300",
  "bg-teal-300",
  "bg-pink-300",
  "bg-lime-300",
  "bg-indigo-300",
  "bg-yellow-300",
  "bg-red-300",
  "bg-emerald-300",
  "bg-violet-300",
  "bg-fuchsia-300",
] as const;


interface ReagentRow {
  name: string;
  perReaction: number;
  totalVolume: number;
}

function buildColorMap(plates: PlateData[]): Map<string, string> {
  const colorMap = new Map<string, string>();
  let colorIndex = 0;

  for (const plate of plates) {
    for (const well of Object.values(plate.wells)) {
      if (!colorMap.has(well.combination_name)) {
        colorMap.set(
          well.combination_name,
          WELL_COLOR_PALETTE[colorIndex % WELL_COLOR_PALETTE.length]
        );
        colorIndex++;
      }
    }
  }

  return colorMap;
}

function computeReagentTable(totalWells: number): ReagentRow[] {
  const MASTER_MIX_PER_RXN = 10;
  const FORWARD_PRIMER_PER_RXN = 0.5;
  const REVERSE_PRIMER_PER_RXN = 0.5;
  const PROBE_PER_RXN = 0.25;
  const TEMPLATE_PER_RXN = 5;
  const WATER_PER_RXN = 3.75;

  return [
    {
      name: "2x Master Mix",
      perReaction: MASTER_MIX_PER_RXN,
      totalVolume: MASTER_MIX_PER_RXN * totalWells,
    },
    {
      name: "Forward Primer (10 uM)",
      perReaction: FORWARD_PRIMER_PER_RXN,
      totalVolume: FORWARD_PRIMER_PER_RXN * totalWells,
    },
    {
      name: "Reverse Primer (10 uM)",
      perReaction: REVERSE_PRIMER_PER_RXN,
      totalVolume: REVERSE_PRIMER_PER_RXN * totalWells,
    },
    {
      name: "Probe (10 uM)",
      perReaction: PROBE_PER_RXN,
      totalVolume: PROBE_PER_RXN * totalWells,
    },
    {
      name: "Template DNA",
      perReaction: TEMPLATE_PER_RXN,
      totalVolume: TEMPLATE_PER_RXN * totalWells,
    },
    {
      name: "Nuclease-free Water",
      perReaction: WATER_PER_RXN,
      totalVolume: WATER_PER_RXN * totalWells,
    },
  ];
}

function ConcentrationCheckboxGroup({
  selected,
  onChange,
}: {
  selected: string[];
  onChange: (values: string[]) => void;
}) {
  const handleToggle = useCallback(
    (value: string) => {
      if (selected.includes(value)) {
        onChange(selected.filter((v) => v !== value));
      } else {
        onChange([...selected, value]);
      }
    },
    [selected, onChange]
  );

  return (
    <div className="flex flex-wrap gap-3">
      {CONCENTRATION_OPTIONS.map((opt) => (
        <label
          key={opt.value}
          className="flex items-center gap-2 cursor-pointer"
        >
          <input
            type="checkbox"
            checked={selected.includes(opt.value)}
            onChange={() => handleToggle(opt.value)}
            className="h-4 w-4 rounded border-gray-300"
          />
          <span className="text-sm">{opt.label}</span>
        </label>
      ))}
    </div>
  );
}

function PlateGrid({
  plate,
  colorMap,
}: {
  plate: PlateData;
  colorMap: Map<string, string>;
}) {
  return (
    <div className="overflow-x-auto">
      <div
        className="grid gap-1"
        style={{
          gridTemplateColumns: `40px repeat(12, 1fr)`,
          gridTemplateRows: `32px repeat(8, 1fr)`,
        }}
      >
        <div />
        {COL_LABELS.map((col) => (
          <div
            key={col}
            className="flex items-center justify-center text-xs font-medium text-muted-foreground"
          >
            {col}
          </div>
        ))}

        {ROW_LABELS.map((row) => (
          <PlateRow
            key={row}
            row={row}
            wells={plate.wells}
            colorMap={colorMap}
          />
        ))}
      </div>
    </div>
  );
}

function PlateRow({
  row,
  wells,
  colorMap,
}: {
  row: string;
  wells: Record<string, WellInfo>;
  colorMap: Map<string, string>;
}) {
  return (
    <>
      <div className="flex items-center justify-center text-xs font-medium text-muted-foreground">
        {row}
      </div>
      {COL_LABELS.map((col) => {
        const wellKey = `${row}${col}`;
        const wellInfo = wells[wellKey];

        return (
          <WellCell key={wellKey} wellInfo={wellInfo} colorMap={colorMap} />
        );
      })}
    </>
  );
}

function WellCell({
  wellInfo,
  colorMap,
}: {
  wellInfo: WellInfo | undefined;
  colorMap: Map<string, string>;
}) {
  if (!wellInfo) {
    return (
      <div className="h-8 w-full rounded border border-dashed border-gray-200 bg-gray-50" />
    );
  }

  const colorClass =
    colorMap.get(wellInfo.combination_name) ?? "bg-gray-200";

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <div
            className={`h-8 w-full rounded border border-gray-300 cursor-pointer transition-opacity hover:opacity-80 ${colorClass}`}
          />
        </TooltipTrigger>
        <TooltipContent>
          <p className="font-medium">{wellInfo.combination_name}</p>
          <p className="text-xs">
            {wellInfo.concentration} | {wellInfo.sample_name}
          </p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}

function PlateLegend({ colorMap }: { colorMap: Map<string, string> }) {
  const entries = Array.from(colorMap.entries());

  if (entries.length === 0) {
    return null;
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">图例</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="flex flex-wrap gap-3">
          {entries.map(([name, colorClass]) => (
            <div key={name} className="flex items-center gap-2">
              <div
                className={`h-4 w-4 rounded border border-gray-300 ${colorClass}`}
              />
              <span className="text-sm">{name}</span>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

function ReagentTable({ totalWells }: { totalWells: number }) {
  const reagents = useMemo(() => computeReagentTable(totalWells), [totalWells]);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">试剂用量计算</CardTitle>
        <CardDescription>
          基于 {totalWells} 个反应总量计算
        </CardDescription>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>试剂名称</TableHead>
              <TableHead className="text-right">单反应用量 (uL)</TableHead>
              <TableHead className="text-right">总用量 (uL)</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {reagents.map((reagent) => (
              <TableRow key={reagent.name}>
                <TableCell className="font-medium">{reagent.name}</TableCell>
                <TableCell className="text-right">
                  {reagent.perReaction.toFixed(2)}
                </TableCell>
                <TableCell className="text-right">
                  {reagent.totalVolume.toFixed(2)}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}

function ExportTable({ plates }: { plates: PlateData[] }) {
  const rows = useMemo(() => {
    const result: Array<{
      plate: number;
      well: string;
      combination: string;
      concentration: string;
      sample: string;
    }> = [];

    for (const plate of plates) {
      for (const [wellKey, wellInfo] of Object.entries(plate.wells)) {
        result.push({
          plate: plate.plate_number,
          well: wellKey,
          combination: wellInfo.combination_name,
          concentration: wellInfo.concentration,
          sample: wellInfo.sample_name,
        });
      }
    }

    return result;
  }, [plates]);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">导出数据</CardTitle>
        <CardDescription>
          共 {rows.length} 个孔位，分布在 {plates.length} 块板上
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="max-h-80 overflow-y-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>板号</TableHead>
                <TableHead>孔位</TableHead>
                <TableHead>组合</TableHead>
                <TableHead>浓度</TableHead>
                <TableHead>样本</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((row) => (
                <TableRow key={`${row.plate}-${row.well}`}>
                  <TableCell>{row.plate}</TableCell>
                  <TableCell className="font-medium">{row.well}</TableCell>
                  <TableCell>{row.combination}</TableCell>
                  <TableCell>{row.concentration}</TableCell>
                  <TableCell>{row.sample}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </CardContent>
    </Card>
  );
}

type InputMode = "project" | "manual";

function ManualCombinationInput({
  combinations,
  onChange,
}: {
  combinations: string[];
  onChange: (values: string[]) => void;
}) {
  const [inputValue, setInputValue] = useState("");

  const handleAdd = useCallback(() => {
    const trimmed = inputValue.trim();
    if (trimmed && !combinations.includes(trimmed)) {
      onChange([...combinations, trimmed]);
      setInputValue("");
    }
  }, [inputValue, combinations, onChange]);

  const handleRemove = useCallback(
    (index: number) => {
      onChange(combinations.filter((_, i) => i !== index));
    },
    [combinations, onChange]
  );

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === "Enter") {
        e.preventDefault();
        handleAdd();
      }
    },
    [handleAdd]
  );

  return (
    <div className="space-y-3">
      <Label>组合名称</Label>
      <div className="flex gap-2">
        <Input
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="输入组合名称, 按回车添加"
          className="flex-1"
        />
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={handleAdd}
          disabled={!inputValue.trim()}
        >
          <Plus className="size-4" />
          添加
        </Button>
      </div>
      {combinations.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {combinations.map((name, idx) => (
            <Badge
              key={`${name}-${idx}`}
              variant="secondary"
              className="flex items-center gap-1 py-1 px-2"
            >
              {name}
              <button
                type="button"
                onClick={() => handleRemove(idx)}
                className="ml-1 rounded-full hover:bg-gray-300 p-0.5"
                aria-label={`移除 ${name}`}
              >
                <X className="size-3" />
              </button>
            </Badge>
          ))}
        </div>
      )}
      {combinations.length === 0 && (
        <p className="text-xs text-muted-foreground">
          请添加至少一个组合名称 (例如: Combo-1, Set-A, FP-RP-Probe1)
        </p>
      )}
    </div>
  );
}

function InputSection({
  projects,
  isLoadingProjects,
  selectedProjectId,
  onProjectChange,
  concentrations,
  onConcentrationsChange,
  replicates,
  onReplicatesChange,
  onGenerate,
  isGenerating,
  inputMode,
  onInputModeChange,
  manualCombinations,
  onManualCombinationsChange,
  projectPrimerSetCount,
  isLoadingPrimerSets,
}: {
  projects: ProjectSummary[];
  isLoadingProjects: boolean;
  selectedProjectId: string;
  onProjectChange: (value: string) => void;
  concentrations: string[];
  onConcentrationsChange: (values: string[]) => void;
  replicates: number;
  onReplicatesChange: (value: number) => void;
  onGenerate: () => void;
  isGenerating: boolean;
  inputMode: InputMode;
  onInputModeChange: (mode: InputMode) => void;
  manualCombinations: string[];
  onManualCombinationsChange: (values: string[]) => void;
  projectPrimerSetCount: number;
  isLoadingPrimerSets: boolean;
}) {
  const canGenerate =
    concentrations.length > 0 &&
    !!selectedProjectId &&
    (inputMode === "manual"
      ? manualCombinations.length > 0
      : true);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Grid3X3 className="size-5" />
          孔板布局生成器
        </CardTitle>
        <CardDescription>
          配置参数以生成 96 孔板布局方案
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        <div className="flex gap-2">
          <Button
            variant={inputMode === "project" ? "default" : "outline"}
            size="sm"
            onClick={() => onInputModeChange("project")}
          >
            从项目引物生成
          </Button>
          <Button
            variant={inputMode === "manual" ? "default" : "outline"}
            size="sm"
            onClick={() => onInputModeChange("manual")}
          >
            手动输入组合
          </Button>
        </div>

        <div className="grid gap-6 sm:grid-cols-2">
          <ProjectSelector
            projects={projects}
            isLoading={isLoadingProjects}
            value={selectedProjectId}
            onChange={onProjectChange}
          />
          {inputMode === "manual" && (
            <ManualCombinationInput
              combinations={manualCombinations}
              onChange={onManualCombinationsChange}
            />
          )}
          <div className="space-y-2">
            <Label>浓度梯度</Label>
            <ConcentrationCheckboxGroup
              selected={concentrations}
              onChange={onConcentrationsChange}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="replicates-input">重复次数</Label>
            <Input
              id="replicates-input"
              type="number"
              min={1}
              max={12}
              value={replicates}
              onChange={(e) => {
                const val = parseInt(e.target.value, 10);
                if (!isNaN(val) && val >= 1) {
                  onReplicatesChange(val);
                }
              }}
              className="w-32"
            />
          </div>
          <div className="flex items-end">
            <Button
              onClick={onGenerate}
              disabled={!canGenerate || isGenerating}
            >
              <Plus className="size-4" />
              {isGenerating ? "生成中..." : "生成布局"}
            </Button>
          </div>
        </div>

        {inputMode === "project" && (
          <div className="space-y-1">
            <p className="text-xs text-muted-foreground">
              从已选项目中读取引物组合; 若项目下无引物, 请先在引物设计页面完成设计, 或切换到手动输入模式
            </p>
            {selectedProjectId && (
              <p className="text-xs text-muted-foreground">
                {isLoadingPrimerSets
                  ? "正在加载项目引物组合..."
                  : `当前项目可用于布板的引物组合: ${projectPrimerSetCount} 套`}
              </p>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function ProjectSelector({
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

export default function PlatesPage() {
  const [inputMode, setInputMode] = useState<InputMode>("manual");
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [manualCombinations, setManualCombinations] = useState<string[]>([]);
  const [concentrations, setConcentrations] = useState<string[]>([
    "10^5",
    "10^6",
    "10^7",
    "10^8",
  ]);
  const [replicates, setReplicates] = useState(1);
  const [plateDetail, setPlateDetail] = useState<PlateDetail | null>(null);
  const [showExport, setShowExport] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);

  const { data: projects = [], isLoading: isLoadingProjects } = useQuery({
    queryKey: ["projects"],
    queryFn: () => api.projects.list(),
  });

  const projectPrimerSetsQuery = useQuery({
    queryKey: ["primer-sets", selectedProjectId],
    queryFn: () => api.design.list(selectedProjectId),
    enabled: inputMode === "project" && selectedProjectId !== "",
  });
  const projectPrimerSetCount = projectPrimerSetsQuery.data?.length ?? 0;

  const generateMutation = useMutation({
    mutationFn: (params: { projectId: string; manual?: string[] }) =>
      api.plates.create(params.projectId, {
        concentrations,
        replicates,
        manual_combinations: params.manual,
      }),
    onSuccess: (data) => {
      setPlateDetail(data);
      setShowExport(false);
      setValidationError(null);
    },
  });

  const clearErrors = useCallback(() => {
    setValidationError(null);
    generateMutation.reset();
  }, [generateMutation]);

  const handleProjectChange = useCallback((value: string) => {
    clearErrors();
    setSelectedProjectId(value);
  }, [clearErrors]);

  const handleInputModeChange = useCallback((mode: InputMode) => {
    clearErrors();
    setInputMode(mode);
  }, [clearErrors]);

  const handleConcentrationsChange = useCallback((values: string[]) => {
    clearErrors();
    setConcentrations(values);
  }, [clearErrors]);

  const handleReplicatesChange = useCallback((value: number) => {
    clearErrors();
    setReplicates(value);
  }, [clearErrors]);

  const handleManualCombinationsChange = useCallback((values: string[]) => {
    clearErrors();
    setManualCombinations(values);
  }, [clearErrors]);

  const handleGenerate = useCallback(() => {
    if (!selectedProjectId) {
      setValidationError("请选择项目。");
      return;
    }
    if (concentrations.length === 0) {
      setValidationError("请至少选择一个浓度梯度。");
      return;
    }
    if (inputMode === "manual") {
      if (manualCombinations.length === 0) {
        setValidationError("手动模式下请至少添加一个组合名称。");
        return;
      }
      setValidationError(null);
      generateMutation.mutate({
        projectId: selectedProjectId,
        manual: manualCombinations,
      });
    } else {
      if (projectPrimerSetsQuery.isLoading) {
        setValidationError("正在加载项目引物组合，请稍后再试。");
        return;
      }
      if (projectPrimerSetCount < 1) {
        setValidationError("该项目暂无引物组合，请先在引物设计页面完成设计。");
        return;
      }
      setValidationError(null);
      generateMutation.mutate({ projectId: selectedProjectId });
    }
  }, [
    concentrations.length,
    generateMutation,
    inputMode,
    manualCombinations,
    projectPrimerSetCount,
    projectPrimerSetsQuery.isLoading,
    selectedProjectId,
  ]);

  const colorMap = useMemo(() => {
    if (!plateDetail) {
      return new Map<string, string>();
    }
    return buildColorMap(plateDetail.layout.plates);
  }, [plateDetail]);

  return (
    <div className="container mx-auto max-w-6xl space-y-6 p-6">
      <h1 className="text-2xl font-bold">96 孔板布局</h1>

      <InputSection
        projects={projects}
        isLoadingProjects={isLoadingProjects}
        selectedProjectId={selectedProjectId}
        onProjectChange={handleProjectChange}
        concentrations={concentrations}
        onConcentrationsChange={handleConcentrationsChange}
        replicates={replicates}
        onReplicatesChange={handleReplicatesChange}
        onGenerate={handleGenerate}
        isGenerating={generateMutation.isPending}
        inputMode={inputMode}
        onInputModeChange={handleInputModeChange}
        manualCombinations={manualCombinations}
        onManualCombinationsChange={handleManualCombinationsChange}
        projectPrimerSetCount={projectPrimerSetCount}
        isLoadingPrimerSets={projectPrimerSetsQuery.isLoading}
      />

      {validationError && (
        <Card className="border-destructive">
          <CardContent className="pt-6">
            <p className="text-sm text-destructive">{validationError}</p>
          </CardContent>
        </Card>
      )}

      {generateMutation.isError && (
        <Card className="border-destructive">
          <CardContent className="pt-6">
            <p className="text-sm text-destructive">
              生成孔板布局失败：{" "}
              {generateMutation.error instanceof Error
                ? generateMutation.error.message
                : "Unknown error"}
            </p>
          </CardContent>
        </Card>
      )}

      {plateDetail && (
        <>
          <PlateVisualizationSection
            plateDetail={plateDetail}
            colorMap={colorMap}
            showExport={showExport}
            onToggleExport={() => setShowExport((prev) => !prev)}
          />

          <PlateLegend colorMap={colorMap} />

          {showExport && (
            <ExportTable plates={plateDetail.layout.plates} />
          )}

          <ReagentTable totalWells={plateDetail.layout.total_wells_used} />
        </>
      )}
    </div>
  );
}

function PlateVisualizationSection({
  plateDetail,
  colorMap,
  showExport,
  onToggleExport,
}: {
  plateDetail: PlateDetail;
  colorMap: Map<string, string>;
  showExport: boolean;
  onToggleExport: () => void;
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          <span className="flex items-center gap-2">
            <Grid3X3 className="size-5" />
            孔板可视化
          </span>
          <Button variant="outline" size="sm" onClick={onToggleExport}>
            <Download className="size-4" />
            {showExport ? "隐藏导出" : "导出 Excel"}
          </Button>
        </CardTitle>
        <CardDescription>
          {plateDetail.layout.total_plates} 块板，共使用 {plateDetail.layout.total_wells_used} 个孔位
        </CardDescription>
        {plateDetail.layout.summary.length > 0 && (
          <div className="flex flex-wrap gap-1 pt-1">
            {plateDetail.layout.summary.map((item) => (
              <Badge key={item} variant="secondary">
                {item}
              </Badge>
            ))}
          </div>
        )}
      </CardHeader>
      <CardContent className="space-y-6">
        {plateDetail.layout.plates.map((plate) => (
          <div key={plate.plate_number} className="space-y-2">
            <h3 className="text-sm font-medium">
              第 {plate.plate_number} 板
            </h3>
            <PlateGrid plate={plate} colorMap={colorMap} />
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
