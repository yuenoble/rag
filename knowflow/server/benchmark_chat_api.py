#!/usr/bin/env python3
"""
RAGFlow 聊天接口并发性能测试脚本
测试指标：首 Token 时间 (Time to First Token, TTFT)
"""

import asyncio
import aiohttp
import time
import json
import statistics
import sys
from dataclasses import dataclass
from typing import List, Optional
import uuid


@dataclass
class TestResult:
    """单次请求测试结果"""
    request_id: int
    ttft: Optional[float]  # Time to First Token (秒)
    total_time: Optional[float]  # 总响应时间 (秒)
    success: bool
    error: Optional[str] = None
    first_token_content: Optional[str] = None


class ChatAPIBenchmark:
    def __init__(
        self,
        base_url: str,
        authorization: str,
        conversation_id: str,
        concurrency: int = 50,
        test_message: str = "你好"
    ):
        self.base_url = base_url
        self.authorization = authorization
        self.conversation_id = conversation_id
        self.concurrency = concurrency
        self.test_message = test_message

    def _build_request_payload(self, request_id: int) -> dict:
        """构建请求体"""
        return {
            "conversation_id": self.conversation_id,
            "messages": [
                {
                    "content": "你好！ 我是你的助理，有什么可以帮到你的吗？",
                    "role": "assistant",
                    "id": str(uuid.uuid4())
                },
                {
                    "content": f"{self.test_message} (请求#{request_id})",
                    "doc_ids": [],
                    "id": str(uuid.uuid4()),
                    "role": "user"
                }
            ]
        }

    def _get_headers(self) -> dict:
        """构建请求头"""
        return {
            "Accept": "text/event-stream",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Authorization": self.authorization,
            "Content-Type": "application/json",
            "Origin": self.base_url,
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        }

    async def _single_request(self, session: aiohttp.ClientSession, request_id: int) -> TestResult:
        """执行单次请求并测量 TTFT"""
        url = f"{self.base_url}/v1/conversation/completion"
        payload = self._build_request_payload(request_id)
        headers = self._get_headers()

        start_time = time.perf_counter()
        ttft = None
        first_token_content = None
        total_time = None

        try:
            async with session.post(url, json=payload, headers=headers, ssl=False) as response:
                if response.status != 200:
                    return TestResult(
                        request_id=request_id,
                        ttft=None,
                        total_time=None,
                        success=False,
                        error=f"HTTP {response.status}"
                    )

                # 读取 SSE 流，等待首个有效 token
                async for line in response.content:
                    line = line.decode('utf-8').strip()

                    if not line:
                        continue

                    # SSE 格式: data: {...}
                    if line.startswith('data:'):
                        data_str = line[5:].strip()
                        if data_str == '[DONE]':
                            break

                        try:
                            data = json.loads(data_str)
                            # 检查是否有实际内容返回
                            # 注意：最后一条消息可能是 data: true (布尔值)
                            if 'data' in data and isinstance(data['data'], dict):
                                answer = data['data'].get('answer', '')
                                if answer and ttft is None:
                                    ttft = time.perf_counter() - start_time
                                    first_token_content = answer[:50]  # 记录前50字符
                        except json.JSONDecodeError:
                            continue

                total_time = time.perf_counter() - start_time

                return TestResult(
                    request_id=request_id,
                    ttft=ttft,
                    total_time=total_time,
                    success=ttft is not None,
                    first_token_content=first_token_content,
                    error=None if ttft else "No token received"
                )

        except asyncio.TimeoutError:
            return TestResult(
                request_id=request_id,
                ttft=None,
                total_time=None,
                success=False,
                error="Timeout"
            )
        except Exception as e:
            return TestResult(
                request_id=request_id,
                ttft=None,
                total_time=None,
                success=False,
                error=str(e)
            )

    async def run_benchmark(self, timeout: int = 120) -> List[TestResult]:
        """运行并发测试"""
        print(f"\n{'='*60}")
        print(f"RAGFlow 聊天接口并发性能测试")
        print(f"{'='*60}")
        print(f"目标地址: {self.base_url}")
        print(f"并发数量: {self.concurrency}")
        print(f"测试消息: {self.test_message}")
        print(f"超时时间: {timeout}秒")
        print(f"{'='*60}\n")

        connector = aiohttp.TCPConnector(limit=self.concurrency + 10)
        timeout_config = aiohttp.ClientTimeout(total=timeout)

        async with aiohttp.ClientSession(connector=connector, timeout=timeout_config) as session:
            print(f"开始发送 {self.concurrency} 个并发请求...\n")

            start_time = time.perf_counter()

            tasks = [
                self._single_request(session, i)
                for i in range(self.concurrency)
            ]

            results = await asyncio.gather(*tasks)

            total_duration = time.perf_counter() - start_time

        return results, total_duration

    def analyze_results(self, results: List[TestResult], total_duration: float):
        """分析并打印测试结果"""
        successful = [r for r in results if r.success]
        failed = [r for r in results if not r.success]

        print(f"\n{'='*60}")
        print("测试结果汇总")
        print(f"{'='*60}")

        print(f"\n【基本统计】")
        print(f"  总请求数: {len(results)}")
        print(f"  成功请求: {len(successful)}")
        print(f"  失败请求: {len(failed)}")
        print(f"  成功率: {len(successful)/len(results)*100:.1f}%")
        print(f"  总测试耗时: {total_duration:.2f}秒")

        if successful:
            ttft_values = [r.ttft for r in successful if r.ttft]
            total_times = [r.total_time for r in successful if r.total_time]

            if ttft_values:
                print(f"\n【首 Token 时间 (TTFT) 统计】")
                print(f"  最小值: {min(ttft_values):.3f}秒")
                print(f"  最大值: {max(ttft_values):.3f}秒")
                print(f"  平均值: {statistics.mean(ttft_values):.3f}秒")
                print(f"  中位数 (P50): {statistics.median(ttft_values):.3f}秒")

                if len(ttft_values) >= 2:
                    print(f"  标准差: {statistics.stdev(ttft_values):.3f}秒")

                # 计算百分位数
                sorted_ttft = sorted(ttft_values)
                p90_idx = int(len(sorted_ttft) * 0.90)
                p95_idx = int(len(sorted_ttft) * 0.95)
                p99_idx = int(len(sorted_ttft) * 0.99)

                print(f"  P90: {sorted_ttft[min(p90_idx, len(sorted_ttft)-1)]:.3f}秒")
                print(f"  P95: {sorted_ttft[min(p95_idx, len(sorted_ttft)-1)]:.3f}秒")
                print(f"  P99: {sorted_ttft[min(p99_idx, len(sorted_ttft)-1)]:.3f}秒")

            if total_times:
                print(f"\n【总响应时间统计】")
                print(f"  最小值: {min(total_times):.3f}秒")
                print(f"  最大值: {max(total_times):.3f}秒")
                print(f"  平均值: {statistics.mean(total_times):.3f}秒")

        if failed:
            print(f"\n【失败请求详情】")
            error_counts = {}
            for r in failed:
                error = r.error or "Unknown"
                error_counts[error] = error_counts.get(error, 0) + 1
            for error, count in error_counts.items():
                print(f"  {error}: {count}次")

        # 生成合同可用的报告
        print(f"\n{'='*60}")
        print("【合同附件数据】")
        print(f"{'='*60}")

        # 初始化返回值
        result_stats = {
            "total_requests": len(results),
            "successful": len(successful),
            "failed": len(failed),
            "success_rate": len(successful)/len(results)*100 if results else 0,
            "ttft_min": None,
            "ttft_max": None,
            "ttft_avg": None,
            "ttft_p50": None,
            "ttft_p95": None,
            "ttft_p99": None,
        }

        if successful:
            ttft_values = [r.ttft for r in successful if r.ttft]
            if ttft_values:
                sorted_ttft = sorted(ttft_values)
                p95_idx = int(len(sorted_ttft) * 0.95)
                p99_idx = int(len(sorted_ttft) * 0.99)

                result_stats.update({
                    "ttft_min": min(ttft_values),
                    "ttft_max": max(ttft_values),
                    "ttft_avg": statistics.mean(ttft_values),
                    "ttft_p50": statistics.median(ttft_values),
                    "ttft_p95": sorted_ttft[min(p95_idx, len(sorted_ttft)-1)],
                    "ttft_p99": sorted_ttft[min(p99_idx, len(sorted_ttft)-1)],
                })

                print(f"""
性能测试报告
============
测试时间: {time.strftime('%Y-%m-%d %H:%M:%S')}
测试接口: {self.base_url}/v1/conversation/completion
测试方法: 并发压力测试

测试参数:
- 并发请求数: {self.concurrency}
- 超时设置: 120秒

测试结果:
- 请求成功率: {len(successful)/len(results)*100:.1f}%
- 首Token平均响应时间(TTFT): {statistics.mean(ttft_values):.3f}秒
- 首Token最小响应时间: {min(ttft_values):.3f}秒
- 首Token最大响应时间: {max(ttft_values):.3f}秒
- 首Token P50: {statistics.median(ttft_values):.3f}秒
- 首Token P95: {sorted_ttft[min(p95_idx, len(sorted_ttft)-1)]:.3f}秒
- 首Token P99: {sorted_ttft[min(p99_idx, len(sorted_ttft)-1)]:.3f}秒

结论: 在 {self.concurrency} 并发条件下，系统首Token响应时间
平均为 {statistics.mean(ttft_values):.3f} 秒，95%的请求在
{sorted_ttft[min(p95_idx, len(sorted_ttft)-1)]:.3f} 秒内返回首Token。
""")
            else:
                print("测试失败，无有效 TTFT 数据")
        else:
            print("测试失败，无有效数据")

        return result_stats


async def main():
    # 配置参数
    BASE_URL = "http://8.134.177.47:15002"
    AUTHORIZATION = "IjdkYTIxYmU2ZDRlOTExZjBhOTIwZWExMTdjMjkxNjAyIg.aTf5Rg.kWi6nZ6H8h4q0sgoLloB72o2yD4"
    CONVERSATION_ID = "633a9c37123a4a9d914a3a3d71dab95b"
    CONCURRENCY = 50
    TEST_MESSAGE = "第三题是什么"

    # 支持命令行参数
    if len(sys.argv) > 1:
        CONCURRENCY = int(sys.argv[1])
    if len(sys.argv) > 2:
        TEST_MESSAGE = sys.argv[2]

    benchmark = ChatAPIBenchmark(
        base_url=BASE_URL,
        authorization=AUTHORIZATION,
        conversation_id=CONVERSATION_ID,
        concurrency=CONCURRENCY,
        test_message=TEST_MESSAGE
    )

    results, total_duration = await benchmark.run_benchmark(timeout=120)
    stats = benchmark.analyze_results(results, total_duration)

    return stats


if __name__ == "__main__":
    asyncio.run(main())
