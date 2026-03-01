/**
 * 功能：知识库管理页面
 * 作用：上传知识文件、管理知识条目、搜索查询知识库
 * 创建时间：2026-02-26
 * 最后修改：2026-02-26
 */
"use client";

import { useCallback, useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Database, Upload, Search, Trash2, FileSpreadsheet } from "lucide-react";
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
import { api, type KnowledgeEntry, type KnowledgeResult } from "@/lib/api";

const ACCEPTED_FILE_TYPES = ".xlsx,.xls,.csv";
const CONTENT_TRUNCATE_LENGTH = 80;

function truncateContent(content: string): string {
  if (content.length <= CONTENT_TRUNCATE_LENGTH) {
    return content;
  }
  return content.slice(0, CONTENT_TRUNCATE_LENGTH) + "...";
}

function formatDate(dateString: string): string {
  const date = new Date(dateString);
  return date.toLocaleDateString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });
}

interface UploadState {
  isDragOver: boolean;
  selectedFile: File | null;
  uploadedCount: number | null;
}

interface SearchFormState {
  query: string;
  pathogen: string;
  gene: string;
}

function UploadSection({
  onUploadComplete,
}: {
  onUploadComplete: () => void;
}) {
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [state, setState] = useState<UploadState>({
    isDragOver: false,
    selectedFile: null,
    uploadedCount: null,
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => api.knowledge.upload(file),
    onSuccess: (data) => {
      setState((prev) => ({
        ...prev,
        uploadedCount: data.uploaded_count,
        selectedFile: null,
      }));
      queryClient.invalidateQueries({ queryKey: ["knowledge-entries"] });
      onUploadComplete();
    },
  });

  const handleDragOver = useCallback((e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setState((prev) => ({ ...prev, isDragOver: true }));
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setState((prev) => ({ ...prev, isDragOver: false }));
  }, []);

  const handleDrop = useCallback((e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setState((prev) => ({ ...prev, isDragOver: false }));

    const file = e.dataTransfer.files[0];
    if (!file) {
      return;
    }

    const extension = file.name.split(".").pop()?.toLowerCase() ?? "";
    const validExtensions = ["xlsx", "xls", "csv"];
    if (!validExtensions.includes(extension)) {
      return;
    }

    setState((prev) => ({ ...prev, selectedFile: file, uploadedCount: null }));
  }, []);

  const handleFileChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (!file) {
        return;
      }
      setState((prev) => ({ ...prev, selectedFile: file, uploadedCount: null }));
    },
    []
  );

  const handleUpload = useCallback(() => {
    if (!state.selectedFile) {
      return;
    }
    uploadMutation.mutate(state.selectedFile);
  }, [state.selectedFile, uploadMutation]);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Upload className="size-5" aria-hidden="true" />
          上传知识文件
        </CardTitle>
        <CardDescription>
          支持 .xlsx, .xls, .csv 格式的知识文件
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div
          role="button"
          tabIndex={0}
          aria-label="点击或拖放文件上传"
          className={`flex min-h-[160px] cursor-pointer flex-col items-center justify-center gap-3 rounded-lg border-2 border-dashed p-8 transition-colors ${
            state.isDragOver
              ? "border-primary bg-primary/5"
              : "border-muted-foreground/25 hover:border-primary/50"
          }`}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              fileInputRef.current?.click();
            }
          }}
        >
          <FileSpreadsheet className="text-muted-foreground size-10" aria-hidden="true" />
          <div className="text-center">
            <p className="text-sm font-medium">
              拖放文件到此处，或点击选择文件
            </p>
            <p className="text-muted-foreground mt-1 text-xs">
              支持 .xlsx, .xls, .csv 格式
            </p>
          </div>
          <input
            ref={fileInputRef}
            type="file"
            accept={ACCEPTED_FILE_TYPES}
            onChange={handleFileChange}
            className="hidden"
            aria-hidden="true"
          />
        </div>

        {state.selectedFile && (
          <div className="flex items-center gap-3">
            <FileSpreadsheet className="text-muted-foreground size-5" aria-hidden="true" />
            <span className="text-sm">{state.selectedFile.name}</span>
            <span className="text-muted-foreground text-xs">
              ({(state.selectedFile.size / 1024).toFixed(1)} KB)
            </span>
          </div>
        )}

        <div className="flex items-center gap-4">
          <Button
            onClick={handleUpload}
            disabled={!state.selectedFile || uploadMutation.isPending}
          >
            {uploadMutation.isPending ? (
              <span className="flex items-center gap-2">
                <span className="size-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
                上传中...
              </span>
            ) : (
              <>
                <Upload className="size-4" aria-hidden="true" />
                上传到知识库
              </>
            )}
          </Button>

          {state.uploadedCount !== null && (
            <span className="text-muted-foreground text-sm">
              成功导入 {state.uploadedCount} 条知识条目
            </span>
          )}

          {uploadMutation.isError && (
            <span className="text-destructive text-sm">
              上传失败: {uploadMutation.error.message}
            </span>
          )}
        </div>
      </CardContent>
    </Card>
  );
}

function EntriesTable({
  entries,
  isLoading,
  onDelete,
  isDeletingId,
}: {
  entries: KnowledgeEntry[];
  isLoading: boolean;
  onDelete: (id: string) => void;
  isDeletingId: string | null;
}) {
  if (isLoading) {
    return (
      <Card>
        <CardContent className="py-8 text-center">
          <p className="text-muted-foreground">加载中...</p>
        </CardContent>
      </Card>
    );
  }

  if (entries.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Database className="size-5" aria-hidden="true" />
            知识条目
          </CardTitle>
        </CardHeader>
        <CardContent className="py-8 text-center">
          <p className="text-muted-foreground">暂无知识条目，请先上传文件</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Database className="size-5" aria-hidden="true" />
          知识条目
        </CardTitle>
        <CardDescription>共 {entries.length} 条知识记录</CardDescription>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>病原体</TableHead>
              <TableHead>基因</TableHead>
              <TableHead>类型</TableHead>
              <TableHead className="min-w-[200px]">内容</TableHead>
              <TableHead>日期</TableHead>
              <TableHead className="w-[80px]">操作</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {entries.map((entry) => (
              <TableRow key={entry.id}>
                <TableCell>{entry.pathogen}</TableCell>
                <TableCell>{entry.gene}</TableCell>
                <TableCell>
                  <Badge variant="secondary">{entry.entry_type}</Badge>
                </TableCell>
                <TableCell
                  className="max-w-[300px] truncate text-sm"
                  title={entry.content}
                >
                  {truncateContent(entry.content)}
                </TableCell>
                <TableCell className="text-muted-foreground text-sm">
                  {formatDate(entry.created_at)}
                </TableCell>
                <TableCell>
                  <Button
                    variant="ghost"
                    size="icon-sm"
                    onClick={() => onDelete(entry.id)}
                    disabled={isDeletingId === entry.id}
                    aria-label={`删除条目 ${entry.pathogen} - ${entry.gene}`}
                  >
                    <Trash2 className="text-destructive size-4" aria-hidden="true" />
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}

function SearchSection() {
  const [form, setForm] = useState<SearchFormState>({
    query: "",
    pathogen: "",
    gene: "",
  });
  const [results, setResults] = useState<KnowledgeResult[] | null>(null);

  const searchMutation = useMutation({
    mutationFn: (params: SearchFormState) =>
      api.knowledge.query(
        params.query,
        params.pathogen.trim() || undefined,
        params.gene.trim() || undefined
      ),
    onSuccess: (data) => {
      setResults(data);
    },
  });

  const handleSearch = useCallback(() => {
    if (form.query.trim() === "") {
      return;
    }
    searchMutation.mutate(form);
  }, [form, searchMutation]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent<HTMLInputElement>) => {
      if (e.key === "Enter") {
        handleSearch();
      }
    },
    [handleSearch]
  );

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Search className="size-5" aria-hidden="true" />
          知识搜索
        </CardTitle>
        <CardDescription>
          搜索知识库中的相关内容，可选过滤病原体和基因
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div className="space-y-2 md:col-span-3">
            <Label htmlFor="search-query">搜索关键词</Label>
            <Input
              id="search-query"
              placeholder="输入搜索内容..."
              value={form.query}
              onChange={(e) =>
                setForm((prev) => ({ ...prev, query: e.target.value }))
              }
              onKeyDown={handleKeyDown}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="filter-pathogen">病原体 (可选)</Label>
            <Input
              id="filter-pathogen"
              placeholder="过滤病原体"
              value={form.pathogen}
              onChange={(e) =>
                setForm((prev) => ({ ...prev, pathogen: e.target.value }))
              }
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="filter-gene">基因 (可选)</Label>
            <Input
              id="filter-gene"
              placeholder="过滤基因"
              value={form.gene}
              onChange={(e) =>
                setForm((prev) => ({ ...prev, gene: e.target.value }))
              }
            />
          </div>

          <div className="flex items-end">
            <Button
              onClick={handleSearch}
              disabled={form.query.trim() === "" || searchMutation.isPending}
              className="w-full"
            >
              {searchMutation.isPending ? (
                <span className="flex items-center gap-2">
                  <span className="size-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
                  搜索中...
                </span>
              ) : (
                <>
                  <Search className="size-4" aria-hidden="true" />
                  搜索
                </>
              )}
            </Button>
          </div>
        </div>

        {searchMutation.isError && (
          <p className="text-destructive text-sm">
            搜索失败: {searchMutation.error.message}
          </p>
        )}

        {results !== null && (
          <div className="space-y-3">
            <h3 className="text-sm font-medium">
              搜索结果 ({results.length} 条)
            </h3>

            {results.length === 0 ? (
              <p className="text-muted-foreground text-sm">未找到相关内容</p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>病原体</TableHead>
                    <TableHead>基因</TableHead>
                    <TableHead>类型</TableHead>
                    <TableHead className="min-w-[200px]">内容</TableHead>
                    <TableHead>相关度</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {results.map((result) => (
                    <TableRow key={result.entry_id}>
                      <TableCell>{result.pathogen}</TableCell>
                      <TableCell>{result.gene}</TableCell>
                      <TableCell>
                        <Badge variant="secondary">{result.entry_type}</Badge>
                      </TableCell>
                      <TableCell
                        className="max-w-[300px] truncate text-sm"
                        title={result.content}
                      >
                        {truncateContent(result.content)}
                      </TableCell>
                      <TableCell>
                        <Badge
                          variant={result.score >= 0.7 ? "default" : "outline"}
                        >
                          {(result.score * 100).toFixed(0)}%
                        </Badge>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export default function KnowledgePage() {
  const queryClient = useQueryClient();
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const entriesQuery = useQuery({
    queryKey: ["knowledge-entries"],
    queryFn: () => api.knowledge.list(),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.knowledge.delete(id),
    onMutate: (id) => {
      setDeletingId(id);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["knowledge-entries"] });
    },
    onSettled: () => {
      setDeletingId(null);
    },
  });

  const handleDelete = useCallback(
    (id: string) => {
      deleteMutation.mutate(id);
    },
    [deleteMutation]
  );

  const handleUploadComplete = useCallback(() => {
    queryClient.invalidateQueries({ queryKey: ["knowledge-entries"] });
  }, [queryClient]);

  const entries = useMemo(
    () => entriesQuery.data ?? [],
    [entriesQuery.data]
  );

  return (
    <div className="container mx-auto max-w-6xl space-y-6 py-8 px-4">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">知识库</h1>
        <p className="text-muted-foreground mt-1">
          管理引物设计知识，上传文件或搜索已有知识
        </p>
      </div>

      {deleteMutation.isError && (
        <Card className="border-destructive">
          <CardContent className="py-4">
            <p className="text-destructive text-sm">
              删除失败: {deleteMutation.error.message}
            </p>
          </CardContent>
        </Card>
      )}

      <UploadSection onUploadComplete={handleUploadComplete} />

      <EntriesTable
        entries={entries}
        isLoading={entriesQuery.isLoading}
        onDelete={handleDelete}
        isDeletingId={deletingId}
      />

      <SearchSection />
    </div>
  );
}
