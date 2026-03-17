#!/usr/bin/env python3
"""
Minimal simulator for understanding static batching vs continuous batching.

This focuses on decode scheduling, which is where continuous batching matters
most in online LLM serving. We assume:

- each request arrives at a different time
- each decode step generates exactly one token per active request
- the GPU can handle at most `batch_size` active requests per step

The key difference:

- static batching: once a batch starts, no new request can join until the whole
  batch drains, even if some slots become idle
- continuous batching: after every decode step, finished requests leave and new
  waiting requests can immediately fill the free slots

Run:
    python3 docs/continuous_batching_demo.py
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Deque, Iterable, List, Optional


@dataclass(frozen=True)
class RequestSpec:
    # 请求的“配置”。它描述一个请求是什么，但不记录运行中的状态。
    req_id: str
    # arrival_time 用离散时间表示。t=0、t=1、t=2... 每一步代表一次 decode iteration。
    arrival_time: int
    # 这个请求总共要生成多少个 token。
    output_tokens: int


@dataclass
class RequestState:
    # spec 是静态信息；下面几个字段是运行过程中不断变化的状态。
    spec: RequestSpec
    generated_tokens: int = 0
    first_token_time: Optional[int] = None
    finish_time: Optional[int] = None

    @property
    def req_id(self) -> str:
        return self.spec.req_id

    @property
    def arrival_time(self) -> int:
        return self.spec.arrival_time

    @property
    def output_tokens(self) -> int:
        return self.spec.output_tokens

    @property
    def done(self) -> bool:
        return self.generated_tokens >= self.output_tokens

    def decode_one_token(self, current_time: int) -> None:
        # 模拟“一次 decode step”。
        # 在真实 LLM serving 里，一轮 decode 会让每个 active request 往前生成 1 个 token。
        if self.done:
            return

        self.generated_tokens += 1
        # 我们约定：在 t 时刻执行 decode，这一轮的结果在 t+1 时刻可见。
        end_of_step = current_time + 1
        if self.first_token_time is None:
            self.first_token_time = end_of_step
        if self.done:
            self.finish_time = end_of_step


def clone_requests(requests: Iterable[RequestSpec]) -> List[RequestState]:
    # 两种策略都用同一组请求，但各自维护一份独立状态，避免相互污染。
    return [RequestState(spec=r) for r in requests]


def format_slot(state: Optional[RequestState]) -> str:
    # None 表示这个 batch slot 空了。
    if state is None:
        return "-"
    return f"{state.req_id}:{state.generated_tokens}/{state.output_tokens}"


def summarize(name: str, states: List[RequestState]) -> None:
    # 最后完成时间就是这个实验的总耗时。
    total_time = max((s.finish_time or 0) for s in states)
    total_tokens = sum(s.output_tokens for s in states)
    throughput = total_tokens / total_time if total_time else 0.0

    print(f"\n{name} summary")
    print("-" * len(f"{name} summary"))
    print(f"total time      : {total_time} ticks")
    print(f"total tokens    : {total_tokens}")
    print(f"throughput      : {throughput:.2f} tokens/tick")
    print("per-request view:")
    for state in sorted(states, key=lambda s: s.arrival_time):
        # TTFT = first token time - arrival time
        # latency = request finish time - arrival time
        ttft = (state.first_token_time or 0) - state.arrival_time
        latency = (state.finish_time or 0) - state.arrival_time
        print(
            f"  {state.req_id}: arrival={state.arrival_time}, "
            f"first_token={state.first_token_time}, finish={state.finish_time}, "
            f"TTFT={ttft}, latency={latency}"
        )


def simulate_static_batching(
    requests: Iterable[RequestSpec],
    batch_size: int,
) -> None:
    states = clone_requests(requests)
    # future: 还没到达系统的请求，按 arrival_time 排序。
    future: Deque[RequestState] = deque(sorted(states, key=lambda s: s.arrival_time))
    # waiting: 已经到达，但还没拿到 GPU slot 的请求。
    waiting: Deque[RequestState] = deque()
    # batch: 当前固定 batch。这里故意允许 None，表示“这个槽位空了但不能补新人”。
    batch: List[Optional[RequestState]] = []
    time = 0

    print("\n=== Static batching ===")
    print(
        "Rule: a batch is fixed once launched. Finished requests leave idle holes, "
        "but new requests still cannot join until the whole batch drains.\n"
    )

    while True:
        # 先把“当前时刻之前已经到达”的请求搬到 waiting queue。
        while future and future[0].arrival_time <= time:
            state = future.popleft()
            waiting.append(state)
            print(
                f"t={time:<2} arrival  -> {state.req_id} "
                f"(needs {state.output_tokens} tokens)"
            )

        if not batch and waiting:
            # 静态 batch 的关键点：
            # 只有当前 batch 完全空了，才会从 waiting 里重新拉起下一批。
            batch = [waiting.popleft() for _ in range(min(batch_size, len(waiting)))]
            print(
                f"t={time:<2} launch   -> fixed batch "
                f"[{', '.join(s.req_id for s in batch if s is not None)}]"
            )

        if batch:
            slots_before = ", ".join(format_slot(s) for s in batch)
            for state in batch:
                if state is not None:
                    state.decode_one_token(time)
            # 这里是静态 batch 低效的来源：
            # 某个请求完成后，我们把它的位置标成 None，但不会立刻用 waiting 中的新请求补进来。
            batch = [None if s is not None and s.done else s for s in batch]
            slots_after = ", ".join(format_slot(s) for s in batch)
            print(
                f"t={time:<2} decode   -> before [{slots_before}] | "
                f"after [{slots_after}] | waiting={[s.req_id for s in waiting]}"
            )

            if all(slot is None for slot in batch):
                # 整批全部结束，系统才能发下一班车。
                print(f"t={time + 1:<2} drain    -> batch fully drained, next batch may launch")
                batch = []

        if not future and not waiting and not batch:
            break

        # 时间推进到下一轮 decode。
        time += 1

    summarize("Static batching", states)


def fill_free_slots(
    active: List[RequestState],
    waiting: Deque[RequestState],
    batch_size: int,
) -> None:
    # continuous batching 的核心动作：
    # 每一轮开始前，只要 active 没满，就立刻从 waiting 补位。
    while len(active) < batch_size and waiting:
        active.append(waiting.popleft())


def simulate_continuous_batching(
    requests: Iterable[RequestSpec],
    batch_size: int,
) -> None:
    states = clone_requests(requests)
    future: Deque[RequestState] = deque(sorted(states, key=lambda s: s.arrival_time))
    waiting: Deque[RequestState] = deque()
    # active 里只保存“当前还活着、正在参与 decode”的请求，没有 None 空洞。
    active: List[RequestState] = []
    time = 0

    print("\n=== Continuous batching ===")
    print(
        "Rule: after every decode step, finished requests leave and waiting "
        "requests can immediately fill the freed slots.\n"
    )

    while True:
        # 和静态 batch 一样，先处理到达事件。
        while future and future[0].arrival_time <= time:
            state = future.popleft()
            waiting.append(state)
            print(
                f"t={time:<2} arrival  -> {state.req_id} "
                f"(needs {state.output_tokens} tokens)"
            )

        # 这一步就是 continuous batching 和 static batching 的分水岭。
        # 任何一个 decode step 开始前，我们都尝试把空出来的 slot 重新填满。
        fill_free_slots(active, waiting, batch_size)
        if active:
            print(
                f"t={time:<2} admit    -> active={[s.req_id for s in active]} "
                f"waiting={[s.req_id for s in waiting]}"
            )

        if active:
            slots_before = ", ".join(format_slot(s) for s in active)
            for state in active:
                state.decode_one_token(time)
            # decode 完后，已经完成的请求立刻离开 active。
            # 下一轮 time+1 再开始时，新的 waiting 请求就能马上补进来。
            active = [s for s in active if not s.done]
            slots_after = ", ".join(format_slot(s) for s in active) or "-"
            print(
                f"t={time:<2} decode   -> before [{slots_before}] | after [{slots_after}]"
            )

        if not future and not waiting and not active:
            break

        time += 1

    summarize("Continuous batching", states)


def main() -> None:
    # 这个例子故意混合了：
    # - 早到的长请求 A
    # - 早到的短请求 B
    # - 中途陆续到达的新请求 C/D/E
    #
    # 这样可以清楚看到：
    # 1. 静态 batch 里，B 很快结束后会留下空洞
    # 2. continuous batching 里，C/D/E 可以更快补进来
    requests = [
        RequestSpec(req_id="A", arrival_time=0, output_tokens=6),
        RequestSpec(req_id="B", arrival_time=0, output_tokens=2),
        RequestSpec(req_id="C", arrival_time=1, output_tokens=4),
        RequestSpec(req_id="D", arrival_time=2, output_tokens=2),
        RequestSpec(req_id="E", arrival_time=4, output_tokens=3),
    ]
    batch_size = 3

    print("Continuous batching toy simulator")
    print("=================================")
    print("Request stream:")
    for req in requests:
        print(
            f"  {req.req_id}: arrival={req.arrival_time}, "
            f"output_tokens={req.output_tokens}"
        )
    print(f"batch_size={batch_size}")
    print(
        "\nInterpretation: one tick = one decode iteration on the GPU. "
        "Each active request gets one more token per tick."
    )
    print(
        "Read the logs like this: arrival = request enters queue, "
        "admit/launch = request gets GPU slots, decode = one generation step."
    )

    simulate_static_batching(requests, batch_size)
    simulate_continuous_batching(requests, batch_size)

    print("\nWhat to notice")
    print("--------------")
    print("1. Static batching leaves holes after short requests finish.")
    print("2. Continuous batching fills those holes with queued requests immediately.")
    print("3. Late arrivals get much better TTFT in continuous batching.")
    print("4. Total completion time also drops because the GPU stays busy.")


if __name__ == "__main__":
    main()
