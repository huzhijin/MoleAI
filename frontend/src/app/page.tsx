/**
 * 功能：Dashboard 首页
 * 作用：展示系统概览、快速统计和入口操作
 * 创建时间：2026-02-26
 * 最后修改：2026-02-26
 */
"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  Dna,
  FlaskConical,
  TestTubes,
  Database,
  ArrowRight,
  Upload,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { api } from "@/lib/api";

export default function DashboardPage() {
  const projects = useQuery({
    queryKey: ["projects"],
    queryFn: api.projects.list,
  });
  const knowledge = useQuery({
    queryKey: ["knowledge"],
    queryFn: api.knowledge.list,
  });

  const projectCount = projects.data?.length ?? 0;
  const knowledgeCount = knowledge.data?.length ?? 0;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">MoleAI</h1>
        <p className="mt-1 text-gray-500">
          分子生物学 AI 平台 - 引物探针设计与实验管理
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="项目数"
          value={projectCount}
          icon={<Dna className="h-5 w-5 text-blue-500" />}
        />
        <StatCard
          title="引物组合"
          value="-"
          icon={<FlaskConical className="h-5 w-5 text-green-500" />}
        />
        <StatCard
          title="实验记录"
          value="-"
          icon={<TestTubes className="h-5 w-5 text-purple-500" />}
        />
        <StatCard
          title="知识条目"
          value={knowledgeCount}
          icon={<Database className="h-5 w-5 text-orange-500" />}
        />
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FlaskConical className="h-5 w-5" />
              快速设计
            </CardTitle>
            <CardDescription>
              输入病原体和基因名称，AI 自动推荐引物探针组合
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Link href="/design">
              <Button className="w-full">
                开始设计
                <ArrowRight className="ml-2 h-4 w-4" />
              </Button>
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Upload className="h-5 w-5" />
              上传数据
            </CardTitle>
            <CardDescription>
              上传实验记录到知识库，系统会学习并优化后续推荐
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Link href="/knowledge">
              <Button variant="outline" className="w-full">
                上传实验数据
                <ArrowRight className="ml-2 h-4 w-4" />
              </Button>
            </Link>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function StatCard({
  title,
  value,
  icon,
}: {
  title: string;
  value: number | string;
  icon: React.ReactNode;
}) {
  return (
    <Card>
      <CardContent className="flex items-center gap-4 pt-6">
        <div className="rounded-lg bg-gray-100 p-3">{icon}</div>
        <div>
          <p className="text-sm text-gray-500">{title}</p>
          <p className="text-2xl font-bold">{value}</p>
        </div>
      </CardContent>
    </Card>
  );
}
