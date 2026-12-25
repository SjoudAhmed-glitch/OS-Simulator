import inspect
import pandas as pd
import streamlit as st

from paging import create_page_mapping
from fifo import parse_reference_string, fifo_page_replacement
from deadlock import (
    validate_inputs,
    calculate_need,
    safety_algorithm,
    request_resources,
)
from algorithms.priority import priority_scheduling
from algorithms.round_robin import round_robin
from algorithms.sjf import sjf


st.set_page_config(page_title="OS Simulator Dashboard", layout="wide")
st.title("OS Simulator Dashboard")

if "os_stats" not in st.session_state:
    st.session_state["os_stats"] = {}

section = st.sidebar.radio(
    "Choose Module",
    ["CPU Scheduling", "Paging", "FIFO", "Deadlock", "Statistics"],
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
    lower_map = {c.lower().replace("_", " ").strip(): c for c in df.columns}
    for cand in candidates:
        key = cand.lower().replace("_", " ").strip()
        if key in lower_map:
            col = lower_map[key]
            if pd.api.types.is_numeric_dtype(df[col]):
                return col
    return None


def _render_cpu_output(result, algo_name: str):
    parts = result if isinstance(result, tuple) else (result,)
    df_main = None
    extra_parts = []

    for part in parts:
        df_cand = _to_dataframe(part)
        if df_cand is not None and df_main is None and len(df_cand) > 0:
            df_main = df_cand
        else:
            extra_parts.append(part)

    if df_main is not None:
        st.subheader("Scheduling Table")
        st.dataframe(df_main, use_container_width=True)

        wt_col = _find_numeric_col(df_main, ["waiting time", "waiting", "wt", "wait"])
        tat_col = _find_numeric_col(df_main, ["turnaround time", "turnaround", "tat"])
        ct_col = _find_numeric_col(df_main, ["completion time", "completion", "ct"])

        m_cols = st.columns(3)
        avg_wt = float(df_main[wt_col].mean()) if wt_col else None
        avg_tat = float(df_main[tat_col].mean()) if tat_col else None
        avg_ct = float(df_main[ct_col].mean()) if ct_col else None

        m_cols[0].metric("Avg Waiting Time", f"{avg_wt:.2f}" if avg_wt is not None else "N/A")
        m_cols[1].metric("Avg Turnaround Time", f"{avg_tat:.2f}" if avg_tat is not None else "N/A")
        m_cols[2].metric("Avg Completion Time", f"{avg_ct:.2f}" if avg_ct is not None else "N/A")

        st.session_state["os_stats"]["cpu_algo"] = algo_name
        if avg_wt is not None:
            st.session_state["os_stats"]["avg_waiting_time"] = round(avg_wt, 2)
        if avg_tat is not None:
            st.session_state["os_stats"]["avg_turnaround_time"] = round(avg_tat, 2)

        # رسم بياني للمقارنة بين العمليات
        pid_col = _find_numeric_col(df_main, []) or next(
            (c for c in df_main.columns if "pid" in c.lower() or "process" in c.lower()),
            None,
        )
        numeric_cols = [c for c in [wt_col, tat_col, ct_col] if c is not None]
        if numeric_cols:
            st.subheader("Performance Chart")
            chart_df = df_main[numeric_cols].copy()
            if pid_col:
                chart_df.index = df_main[pid_col].astype(str)
            st.bar_chart(chart_df)

    for idx, item in enumerate(extra_parts):
        if isinstance(item, dict):
            # لو كانت الدالة ترجع متوسطات جاهزة داخل dict
            wt_val = item.get("avg_waiting") or item.get("average_waiting_time")
            tat_val = item.get("avg_turnaround") or item.get("average_turnaround_time")
            if wt_val is not None:
                st.session_state["os_stats"]["avg_waiting_time"] = round(float(wt_val), 2)
            if tat_val is not None:
                st.session_state["os_stats"]["avg_turnaround_time"] = round(float(tat_val), 2)
        st.markdown(f"**Extra Output {idx + 1}**")
        st.write(item)


def _render_result(result):
    if isinstance(result, tuple):
        for idx, item in enumerate(result):
            st.markdown(f"**Part {idx + 1}**")
            df_cand = _to_dataframe(item)
            if df_cand is not None:
                st.dataframe(df_cand, use_container_width=True)
            else:
                st.write(item)
    else:
        df_cand = _to_dataframe(result)
        if df_cand is not None:
            st.dataframe(df_cand, use_container_width=True)
        else:
            st.write(result)


def _parse_matrix(text: str):
    rows = []
    for line in text.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        rows.append([int(x.strip()) for x in line.replace(",", " ").split()])
    return rows


if section == "CPU Scheduling":
    st.header("CPU Scheduling")
    algo = st.selectbox("Algorithm", ["SJF", "Priority", "Round Robin"])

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
        pid = row_cols[0].text_input(
            "PID", value=f"P{i+1}", key=f"pid_{i}", label_visibility="collapsed"
        )
        at = row_cols[1].number_input(
            "AT", min_value=0, value=i, key=f"at_{i}", label_visibility="collapsed"
        )
        bt = row_cols[2].number_input(
            "BT", min_value=1, value=4, key=f"bt_{i}", label_visibility="collapsed"
        )
        entry = {"pid": pid.strip() or f"P{i+1}", "arrival": int(at), "burst": int(bt)}
        if algo == "Priority":
            prio = row_cols[3].number_input(
                "Priority", min_value=0, value=i + 1, key=f"pr_{i}", label_visibility="collapsed"
            )
            entry["priority"] = int(prio)
        processes.append(entry)

    quantum = None
    if algo == "Round Robin":
        quantum = int(st.number_input("Time Quantum", min_value=1, value=2))

    if st.button("Run CPU Scheduling"):
        try:
            if algo == "SJF":
                res = sjf(processes)
            elif algo == "Priority":
                res = priority_scheduling(processes)
            else:
                sig = inspect.signature(round_robin)
                if "return_gantt" in sig.parameters:
                    res = round_robin(processes, quantum, return_gantt=True)
                else:
                    res = round_robin(processes, quantum)
            _render_cpu_output(res, algo)
        except Exception as exc:
            st.error(f"Error calling {algo}: {exc}")

elif section == "Paging":
    st.header("Paging")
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

elif section == "FIFO":
    st.header("FIFO Page Replacement")
    ref_text = st.text_input("Reference string", value="7, 0, 1, 2, 0, 3, 0, 4")
    num_frames = int(st.number_input("Number of frames", min_value=1, value=3))

    if st.button("Run FIFO"):
        try:
            ref_list = parse_reference_string(ref_text)
            if not ref_list:
                st.warning("Reference string is empty.")
                st.stop()

            res = fifo_page_replacement(ref_list, num_frames)
            _render_result(res)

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
    alloc_txt = st.text_area("Allocation matrix", value="0 1 0\n2 0 0\n3 0 2")
    max_txt = st.text_area("Maximum matrix", value="7 5 3\n3 2 2\n9 0 2")
    avail_txt = st.text_input("Available vector", value="3 3 2")

    mode = st.radio("Operation", ["Safety Algorithm", "Resource Request"])
    req_process = int(st.number_input("Process index", min_value=0, value=1))
    req_txt = st.text_input("Request vector", value="1 0 2")

    if st.button("Run Deadlock Check"):
        try:
            allocation = _parse_matrix(alloc_txt)
            maximum = _parse_matrix(max_txt)
            available = [int(x.strip()) for x in avail_txt.replace(",", " ").split()]

            valid = validate_inputs(allocation, maximum, available)
            if not valid:
                st.error("Invalid matrices or available vector dimensions.")
                st.stop()

            need = calculate_need(maximum, allocation)
            st.subheader("Need Matrix")
            st.dataframe(pd.DataFrame(need), use_container_width=True)

            if mode == "Safety Algorithm":
                res = safety_algorithm(allocation, maximum, available)
            else:
                request = [int(x.strip()) for x in req_txt.replace(",", " ").split()]
                res = request_resources(req_process, request, allocation, maximum, available)

            is_safe = res[0] if isinstance(res, tuple) and isinstance(res[0], bool) else None
            if is_safe is not None:
                if is_safe:
                    st.success("System State: SAFE")
                else:
                    st.error("System State: UNSAFE / Request Denied")
                st.session_state["os_stats"]["deadlock_safe"] = "Safe" if is_safe else "Unsafe"

            _render_result(res)
        except Exception as exc:
            st.error(f"Error in Deadlock: {exc}")

elif section == "Statistics":
    st.header("Project Statistics Summary")
    stats = st.session_state.get("os_stats", {})

    if not stats:
        st.info("Run at least one module (CPU Scheduling, Paging, FIFO, or Deadlock) to populate live statistics.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Last CPU Algo", stats.get("cpu_algo", "—"))
        c2.metric("Avg Waiting Time", stats.get("avg_waiting_time", "—"))
        c3.metric("FIFO Faults", stats.get("fifo_faults", "—"))
        c4.metric("Deadlock State", stats.get("deadlock_safe", "—"))

        summary_rows = [{"Metric": k, "Value": str(v)} for k, v in stats.items()]
        st.dataframe(pd.DataFrame(summary_rows), use_container_width=True)

        numeric_metrics = {
            k: float(v)
            for k, v in stats.items()
            if isinstance(v, (int, float)) and not isinstance(v, bool)
        }
        if numeric_metrics:
            st.subheader("Numeric Metrics Overview")
            st.bar_chart(pd.DataFrame({"Value": list(numeric_metrics.values())}, index=list(numeric_metrics.keys())))