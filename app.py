import inspect
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from paging import create_page_mapping
from fifo import parse_reference_string, fifo_page_replacement
from deadlock import (
    calculate_need,
    safety_algorithm,
    request_resources,
)
from algorithms.priority import priority_scheduling
from algorithms.round_robin import round_robin
from algorithms.sjf import sjf


st.set_page_config(page_title="OS Simulator Dashboard", layout="wide")
st.title("OS Simulator Dashboard")

# keep the inputs when the user switches between modules
for k in list(st.session_state.keys()):
    if str(k).startswith(("pid_", "at_", "bt_", "pr_")):
        st.session_state[k] = st.session_state[k]

if "os_stats" not in st.session_state:
    st.session_state["os_stats"] = {}

section = st.sidebar.radio(
    "Choose Module",
    ["CPU Scheduling", "Memory Management", "Deadlock", "Statistics"],
)


def _to_dataframe(obj):
    if isinstance(obj, pd.DataFrame):
        return obj
    if isinstance(obj, list) and obj and isinstance(obj[0], dict):
        return pd.DataFrame(obj)
    if isinstance(obj, dict):
        # إذا كانت القيم قوائم متساوية الطول نعرضها كجدول
        if obj and all(isinstance(v, list) for v in obj.values()):
            lengths = {len(v) for v in obj.values()}
            if len(lengths) == 1:
                return pd.DataFrame(obj)
        return pd.DataFrame([obj])
    return None


def _find_numeric_col(df: pd.DataFrame, candidates):
    lower_map = {str(c).lower().replace("_", " ").strip(): c for c in df.columns}
    for cand in candidates:
        key = cand.lower().replace("_", " ").strip()
        if key in lower_map:
            col = lower_map[key]
            if pd.api.types.is_numeric_dtype(df[col]):
                return col
    return None


def fcfs(processes):
    """First Come First Served (non-preemptive)."""
    time, rows = 0, []
    for p in sorted(processes, key=lambda x: x["arrival"]):
        time = max(time, p["arrival"]) + p["burst"]
        tat = time - p["arrival"]
        rows.append({**p, "completion": time, "turnaround": tat, "waiting": tat - p["burst"]})
    return rows


def _as_segment(item):
    """(pid, start, end) from a tuple or dict, otherwise None."""
    if isinstance(item, (list, tuple)) and len(item) == 3:
        pid, start, end = item
    elif isinstance(item, dict):
        d = {str(k).lower(): v for k, v in item.items()}
        pid = d.get("pid", d.get("process"))
        start = d.get("start", d.get("start_time"))
        end = d.get("end", d.get("end_time", d.get("finish")))
    else:
        return None
    if pid is None or not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
        return None
    return (str(pid), start, end)


def _split_result(result):
    """Separate the process table, the Gantt segments and any other output."""
    parts = list(result) if isinstance(result, tuple) else [result]
    # dict that wraps the table / gantt inside it
    flat = []
    for part in parts:
        if isinstance(part, dict) and any(
            isinstance(v, list) and v and isinstance(v[0], (dict, tuple, list)) for v in part.values()
        ):
            rest = {}
            for k, v in part.items():
                if isinstance(v, list):
                    flat.append(v)
                else:
                    rest[k] = v
            if rest:
                flat.append(rest)
        else:
            flat.append(part)

    table, gantt, extra = None, None, []
    for part in flat:
        segments = [_as_segment(x) for x in part] if isinstance(part, list) else []
        if gantt is None and segments and all(segments):
            gantt = segments
            continue
        df = _to_dataframe(part)
        if table is None and df is not None and _find_numeric_col(
            df, ["waiting time", "waiting", "wt", "wait", "completion time", "completion", "ct"]
        ) is not None:
            table = df
        else:
            extra.append(part)
    return table, gantt, extra


def _round_robin_segments(processes, quantum):
    pending = sorted(processes, key=lambda p: p["arrival"])
    left = {p["pid"]: p["burst"] for p in processes}
    queue, segments, time = [], [], 0
    while pending or queue:
        if not queue:
            time = max(time, pending[0]["arrival"])
        while pending and pending[0]["arrival"] <= time:
            queue.append(pending.pop(0)["pid"])
        pid = queue.pop(0)
        run = min(quantum, left[pid])
        segments.append((pid, time, time + run))
        time += run
        left[pid] -= run
        while pending and pending[0]["arrival"] <= time:
            queue.append(pending.pop(0)["pid"])
        if left[pid]:
            queue.append(pid)
    return segments


def _derive_gantt(table, processes, algo, quantum):
    """Build the Gantt chart when the module does not return one.

    Returns None if it cannot be built consistently with the module's results.
    """
    pid_col = next((c for c in table.columns if str(c).lower() in ("pid", "process", "process id")), None)
    ct_col = _find_numeric_col(table, ["completion time", "completion", "ct"])
    if pid_col is None or ct_col is None:
        return None
    completion = {str(r[pid_col]): r[ct_col] for _, r in table.iterrows()}

    if algo == "Round Robin":
        segments = _round_robin_segments(processes, quantum)
        ends = {pid: end for pid, _, end in segments}
        return segments if ends == completion else None

    segments, last_end = [], 0
    for p in sorted(processes, key=lambda x: completion.get(x["pid"], 0)):
        if p["pid"] not in completion:
            return None
        end = completion[p["pid"]]
        start = end - p["burst"]
        if start < p["arrival"] or start < last_end:  # preemptive schedule
            return None
        segments.append((p["pid"], start, end))
        last_end = end
    return segments


def _plot_gantt(segments):
    total = max(end for _, _, end in segments)
    pids = sorted({pid for pid, _, _ in segments})
    colors = {pid: plt.cm.tab20(i % 20) for i, pid in enumerate(pids)}
    fig, ax = plt.subplots(figsize=(12, 2.2))
    last_end = 0
    for pid, start, end in sorted(segments, key=lambda s: s[1]):
        if start > last_end:
            ax.barh(0, start - last_end, left=last_end, color="lightgray", edgecolor="black")
            ax.text((last_end + start) / 2, 0, "Idle", ha="center", va="center", fontsize=8)
        ax.barh(0, end - start, left=start, color=colors[pid], edgecolor="black")
        ax.text((start + end) / 2, 0, pid, ha="center", va="center", fontsize=9)
        last_end = end
    ticks = sorted({0, total} | {s for _, s, _ in segments} | {e for _, _, e in segments})
    ax.set_xticks(ticks)
    ax.tick_params(axis="x", labelsize=8, labelrotation=90 if len(ticks) > 25 else 0)
    ax.set_yticks([])
    ax.set_xlim(0, total)
    ax.set_xlabel("Time")
    st.pyplot(fig)
    plt.close(fig)


def _render_cpu_output(result, algo_name: str, processes, quantum):
    df_main, gantt, extra_parts = _split_result(result)

    if df_main is None:
        st.warning("The scheduling function returned no recognizable process table.")
        _render_result(result)
        return

    st.subheader("Scheduling Table")
    st.dataframe(df_main, hide_index=True)

    wt_col = _find_numeric_col(df_main, ["waiting time", "waiting", "wt", "wait"])
    tat_col = _find_numeric_col(df_main, ["turnaround time", "turnaround", "tat"])
    ct_col = _find_numeric_col(df_main, ["completion time", "completion", "ct"])

    avg_wt = float(df_main[wt_col].mean()) if wt_col else None
    avg_tat = float(df_main[tat_col].mean()) if tat_col else None
    avg_ct = float(df_main[ct_col].mean()) if ct_col else None

    m_cols = st.columns(3)
    m_cols[0].metric("Avg Waiting Time", f"{avg_wt:.2f}" if avg_wt is not None else "N/A")
    m_cols[1].metric("Avg Turnaround Time", f"{avg_tat:.2f}" if avg_tat is not None else "N/A")
    m_cols[2].metric("Avg Completion Time", f"{avg_ct:.2f}" if avg_ct is not None else "N/A")

    stats = st.session_state["os_stats"]
    stats["cpu_algo"] = algo_name
    if avg_wt is not None:
        stats["avg_waiting_time"] = round(avg_wt, 2)
    if avg_tat is not None:
        stats["avg_turnaround_time"] = round(avg_tat, 2)
    if avg_wt is not None and avg_tat is not None:
        st.session_state.setdefault("cpu_runs", {})[algo_name] = {
            "Avg Waiting": round(avg_wt, 2),
            "Avg Turnaround": round(avg_tat, 2),
        }

    st.subheader("Gantt Chart")
    gantt = gantt or _derive_gantt(df_main, processes, algo_name, quantum)
    if gantt:
        _plot_gantt(gantt)
    else:
        st.info("Gantt chart unavailable: the scheduling function must return (pid, start, end) segments.")

    numeric_cols = [c for c in [wt_col, tat_col, ct_col] if c is not None]
    if numeric_cols:
        st.subheader("Performance Chart")
        chart_df = df_main[numeric_cols].copy()
        pid_col = next(
            (c for c in df_main.columns if "pid" in str(c).lower() or "process" in str(c).lower()), None
        )
        if pid_col:
            chart_df.index = df_main[pid_col].astype(str)
        st.bar_chart(chart_df, stack=False)

    for item in extra_parts:
        st.write(item)


def _render_result(result):
    if isinstance(result, tuple):
        for idx, item in enumerate(result):
            st.markdown(f"**Part {idx + 1}**")
            df_cand = _to_dataframe(item)
            if df_cand is not None:
                st.dataframe(df_cand)
            else:
                st.write(item)
    else:
        df_cand = _to_dataframe(result)
        if df_cand is not None:
            st.dataframe(df_cand)
        else:
            st.write(result)


def _parse_vector(text: str):
    return [int(x) for x in text.replace(",", " ").split()]


def _parse_matrix(text: str):
    return [_parse_vector(line) for line in text.strip().splitlines() if line.strip()]


def _check_banker_inputs(allocation, maximum, available):
    """Return an error message, or None if the inputs are valid."""
    if not allocation or not maximum or not available:
        return "Allocation, Maximum and Available must not be empty."
    if len(allocation) != len(maximum):
        return "Allocation and Maximum must have the same number of processes."
    if any(len(row) != len(available) for row in allocation + maximum):
        return "Every row must have the same number of resources as the Available vector."
    if any(v < 0 for row in allocation + maximum + [available] for v in row):
        return "Values cannot be negative."
    for i, (a_row, m_row) in enumerate(zip(allocation, maximum)):
        if any(a > m for a, m in zip(a_row, m_row)):
            return f"P{i}: Allocation exceeds Maximum."
    return None


if section == "CPU Scheduling":
    st.header("CPU Scheduling")
    algo = st.selectbox("Algorithm", ["FCFS", "SJF", "Priority", "Round Robin"])

    n = st.number_input("Number of processes", min_value=1, max_value=15, value=3)
    processes = []
    cols_header = st.columns(4 if algo == "Priority" else 3)
    cols_header[0].markdown("**PID**")
    cols_header[1].markdown("**Arrival Time**")
    cols_header[2].markdown("**Burst Time**")
    if algo == "Priority":
        cols_header[3].markdown("**Priority**")

    for i in range(int(n)):
        row_cols = st.columns(4 if algo == "Priority" else 3)
        st.session_state.setdefault(f"pid_{i}", f"P{i+1}")
        st.session_state.setdefault(f"at_{i}", i)
        st.session_state.setdefault(f"bt_{i}", 4)
        st.session_state.setdefault(f"pr_{i}", i + 1)
        pid = row_cols[0].text_input(
            "PID", key=f"pid_{i}", label_visibility="collapsed"
        )
        at = row_cols[1].number_input(
            "AT", min_value=0, key=f"at_{i}", label_visibility="collapsed"
        )
        bt = row_cols[2].number_input(
            "BT", min_value=1, key=f"bt_{i}", label_visibility="collapsed"
        )
        entry = {"pid": pid.strip() or f"P{i+1}", "arrival": int(at), "burst": int(bt)}
        if algo == "Priority":
            prio = row_cols[3].number_input(
                "Priority", min_value=0, key=f"pr_{i}", label_visibility="collapsed"
            )
            entry["priority"] = int(prio)
        processes.append(entry)

    quantum = None
    if algo == "Round Robin":
        quantum = int(st.number_input("Time Quantum", min_value=1, value=2))

    if st.button("Run CPU Scheduling"):
        if len({p["pid"] for p in processes}) != len(processes):
            st.error("Each process must have a unique PID.")
            st.stop()
        try:
            # copies, so that a module cannot modify the original input
            data = [dict(p) for p in processes]
            if algo == "FCFS":
                res = fcfs(data)
            elif algo == "SJF":
                res = sjf(data)
            elif algo == "Priority":
                res = priority_scheduling(data)
            else:
                sig = inspect.signature(round_robin)
                if "return_gantt" in sig.parameters:
                    res = round_robin(data, quantum, return_gantt=True)
                else:
                    res = round_robin(data, quantum)
            _render_cpu_output(res, algo, processes, quantum)
        except Exception as exc:
            st.error(f"Error calling {algo}: {exc}")

elif section == "Memory Management":
    st.header("Memory Management")
    tab_paging, tab_fifo = st.tabs(["Paging & Page Table", "Demand Paging (FIFO)"])

    with tab_paging:
        c1, c2, c3 = st.columns(3)
        num_pages = int(c1.number_input("Number of pages", min_value=1, value=8))
        num_frames = int(c2.number_input("Number of frames", min_value=1, value=4))
        page_size = int(c3.number_input("Page size", min_value=1, value=1024))

        if st.button("Create Page Mapping"):
            try:
                res = create_page_mapping(num_pages, num_frames, page_size)
                m1, m2, m3 = st.columns(3)
                m1.metric("Pages", num_pages)
                m2.metric("Frames", num_frames)
                m3.metric("Frame Utilization", f"{min(num_pages / num_frames * 100, 100):.1f}%")
                st.session_state["os_stats"]["paging_pages"] = num_pages
                st.session_state["os_stats"]["paging_frames"] = num_frames
                _render_result(res)
            except Exception as exc:
                st.error(f"Error in create_page_mapping: {exc}")

    with tab_fifo:
        ref_text = st.text_input("Reference string", value="7, 0, 1, 2, 0, 3, 0, 4")
        num_frames = int(st.number_input("Number of frames", min_value=1, value=3, key="fifo_frames"))

        if st.button("Run FIFO"):
            try:
                ref_list = parse_reference_string(ref_text)
                if not ref_list:
                    st.warning("Reference string is empty.")
                else:
                    res = fifo_page_replacement(ref_list, num_frames)
                    st.dataframe(res["trace"], hide_index=True)

                    # محاولة استخراج عدد الأخطاء والـ hits إن وُجدت في dict أو tuple
                    faults = None
                    hits = None
                    candidates = list(res) if isinstance(res, tuple) else [res]
                    for item in candidates:
                        if isinstance(item, dict):
                            for k, v in item.items():
                                kl = str(k).lower()
                                if "fault" in kl and isinstance(v, (int, float)):
                                    faults = int(v)
                                if "hit" in kl and "ratio" not in kl and isinstance(v, (int, float)):
                                    hits = int(v)

                    if faults is not None:
                        total_refs = len(ref_list)
                        calc_hits = hits if hits is not None else max(total_refs - faults, 0)
                        hit_ratio = (calc_hits / total_refs) * 100 if total_refs else 0.0

                        c1, c2, c3 = st.columns(3)
                        c1.metric("Page Faults", faults)
                        c2.metric("Page Hits", calc_hits)
                        c3.metric("Hit Ratio", f"{hit_ratio:.1f}%")

                        st.session_state["os_stats"]["fifo_faults"] = faults
                        st.session_state["os_stats"]["fifo_hit_ratio"] = round(hit_ratio, 1)

                        st.bar_chart(pd.DataFrame({"Count": [calc_hits, faults]}, index=["Hits", "Faults"]))
            except Exception as exc:
                st.error(f"Error in FIFO: {exc}")

elif section == "Deadlock":
    st.header("Deadlock (Banker's Algorithm)")
    alloc_txt = st.text_area("Allocation matrix", value="0 1 0\n2 0 0\n3 0 2\n2 1 1\n0 0 2")
    max_txt = st.text_area("Maximum matrix", value="7 5 3\n3 2 2\n9 0 2\n2 2 2\n4 3 3")
    avail_txt = st.text_input("Available vector", value="3 3 2")

    mode = st.radio("Operation", ["Safety Algorithm", "Resource Request"])
    if mode == "Resource Request":
        req_process = int(st.number_input("Process index", min_value=0, value=1))
        req_txt = st.text_input("Request vector", value="1 0 2")

    if st.button("Run Deadlock Check"):
        try:
            allocation = _parse_matrix(alloc_txt)
            maximum = _parse_matrix(max_txt)
            available = _parse_vector(avail_txt)

            error = _check_banker_inputs(allocation, maximum, available)

            request = None
            if error is None and mode == "Resource Request":
                request = _parse_vector(req_txt)
                if req_process >= len(allocation):
                    error = f"Process index must be between 0 and {len(allocation) - 1}."
                elif len(request) != len(available) or any(v < 0 for v in request):
                    error = f"Request must contain {len(available)} non-negative values."

            if error:
                st.error(error)
                st.stop()

            st.subheader("Need Matrix")
            need_df = pd.DataFrame(
                calculate_need(maximum, allocation),
                index=[f"P{i}" for i in range(len(allocation))],
                columns=[f"R{j}" for j in range(len(available))],
            )
            st.dataframe(need_df)

            if request is None:
                res = safety_algorithm(allocation, maximum, available)
                if res["is_safe"]:
                    st.success("System State: SAFE")
                    st.info("Safe Sequence: " + " → ".join(res["safe_sequence"]))
                else:
                    st.error("System State: UNSAFE")
                st.session_state["os_stats"]["deadlock_safe"] = (
                    "Safe" if res["is_safe"] else "Unsafe"
                )
            else:
                res = request_resources(req_process, request, allocation, maximum, available)
                if res["accepted"]:
                    st.success(res["reason"])
                    st.info("Safe Sequence: " + " → ".join(res["safe_sequence"]))
                else:
                    st.error(res["reason"])
        except Exception as exc:
            st.error(f"Error in Deadlock: {exc}")

elif section == "Statistics":
    st.header("Project Statistics Summary")
    stats = st.session_state.get("os_stats", {})

    if not stats:
        st.info("Run at least one module (CPU Scheduling, Memory Management, or Deadlock) to populate live statistics.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Last CPU Algo", stats.get("cpu_algo", "—"))
        c2.metric("Avg Waiting Time", stats.get("avg_waiting_time", "—"))
        c3.metric("FIFO Faults", stats.get("fifo_faults", "—"))
        c4.metric("Deadlock State", stats.get("deadlock_safe", "—"))

        summary_rows = [{"Metric": k, "Value": str(v)} for k, v in stats.items()]
        st.dataframe(pd.DataFrame(summary_rows), hide_index=True)

        cpu_runs = st.session_state.get("cpu_runs", {})
        if cpu_runs:
            st.subheader("CPU Algorithms Comparison")
            st.caption("Last run of each algorithm. Use the same processes for a fair comparison.")
            st.bar_chart(pd.DataFrame.from_dict(cpu_runs, orient="index"), stack=False)