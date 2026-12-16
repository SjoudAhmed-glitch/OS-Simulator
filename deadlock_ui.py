
import streamlit as st
import pandas as pd
import numpy as np

from deadlock import (
    calculate_need,
    safety_algorithm,
    request_resources
)


# -----------------------------
# Page Configuration
# -----------------------------

st.set_page_config(
    page_title="OS Deadlock Simulator",
    page_icon="💻",
    layout="wide"
)

st.title("💻 OS Deadlock Management Simulator")
st.markdown(
    "### Banker's Algorithm - Resource Allocation & Safety Detection"
)

st.write(
    "This simulator checks system safety, calculates the Need Matrix, "
    "finds a Safe Sequence, and evaluates resource requests."
)

st.divider()


# -----------------------------
# Default Example
# -----------------------------

default_allocation = [
    [0, 1, 0],
    [2, 0, 0],
    [3, 0, 2],
    [2, 1, 1],
    [0, 0, 2]
]

default_maximum = [
    [7, 5, 3],
    [3, 2, 2],
    [9, 0, 2],
    [2, 2, 2],
    [4, 3, 3]
]

default_available = [3, 3, 2]


# -----------------------------
# Helper Function
# -----------------------------

def create_matrix(base, processes, resources):

    data = [
        [0 for _ in range(resources)]
        for _ in range(processes)
    ]

    for i in range(min(processes, len(base))):
        for j in range(min(resources, len(base[0]))):
            data[i][j] = base[i][j]

    return pd.DataFrame(
        data,
        index=[f"P{i}" for i in range(processes)],
        columns=[f"R{j}" for j in range(resources)]
    )


# -----------------------------
# System Configuration
# -----------------------------

st.header("1. System Configuration")

col1, col2 = st.columns(2)

with col1:
    processes = st.number_input(
        "Number of Processes",
        min_value=1,
        max_value=10,
        value=5,
        step=1
    )

with col2:
    resources = st.number_input(
        "Number of Resource Types",
        min_value=1,
        max_value=5,
        value=3,
        step=1
    )

processes = int(processes)
resources = int(resources)

resource_names = [f"R{i}" for i in range(resources)]

st.divider()


# -----------------------------
# Allocation Matrix
# -----------------------------

st.header("2. Allocation Matrix")

st.caption(
    "Enter the resources currently allocated to each process."
)

allocation_df = st.data_editor(
    create_matrix(default_allocation, processes, resources),
    key=f"allocation_{processes}_{resources}",
    num_rows="fixed",
    column_config={
        col: st.column_config.NumberColumn(
            col,
            min_value=0,
            step=1
        )
        for col in resource_names
    },
    use_container_width=True
)


# -----------------------------
# Maximum Matrix
# -----------------------------

st.header("3. Maximum Matrix")

st.caption(
    "Enter the maximum resources required by each process."
)

maximum_df = st.data_editor(
    create_matrix(default_maximum, processes, resources),
    key=f"maximum_{processes}_{resources}",
    num_rows="fixed",
    column_config={
        col: st.column_config.NumberColumn(
            col,
            min_value=0,
            step=1
        )
        for col in resource_names
    },
    use_container_width=True
)


# -----------------------------
# Available Resources
# -----------------------------

st.header("4. Available Resources")

available_cols = st.columns(resources)

available = []

for j in range(resources):

    default_value = (
        default_available[j]
        if j < len(default_available)
        else 0
    )

    with available_cols[j]:

        value = st.number_input(
            resource_names[j],
            min_value=0,
            value=default_value,
            step=1,
            key=f"available_{processes}_{resources}_{j}"
        )

        available.append(int(value))


# -----------------------------
# Convert DataFrames
# -----------------------------

allocation = allocation_df.to_numpy(dtype=int)

maximum = maximum_df.to_numpy(dtype=int)


# -----------------------------
# Safety Analysis
# -----------------------------

st.divider()

st.header("5. System Safety Analysis")

if st.button(
    "🔍 Analyze System",
    type="primary",
    use_container_width=True
):

    try:

        result = safety_algorithm(
            allocation,
            maximum,
            available
        )

        st.subheader("Need Matrix")

        need_df = pd.DataFrame(
            result["need"],
            index=[f"P{i}" for i in range(processes)],
            columns=resource_names
        )

        st.dataframe(
            need_df,
            use_container_width=True
        )

        st.subheader("System Status")

        if result["is_safe"]:

            st.success(
                "SAFE STATE: The system can complete all processes."
            )

            st.subheader("Safe Sequence")

            st.success(
                " → ".join(result["safe_sequence"])
            )

        else:

            st.error(
                "UNSAFE STATE: No safe sequence exists for all processes."
            )

            st.warning(
                "Some processes cannot finish with the currently "
                "available resources."
            )

            st.write(
                "Processes that could finish:",
                ", ".join(result["safe_sequence"]) or "None"
            )

        st.subheader("Final Available Resources")

        st.write(result["work"].tolist())

        st.session_state["system_result"] = result

    except (ValueError, TypeError) as error:

        st.error(f"Input Error: {error}")


# -----------------------------
# Resource Request
# -----------------------------

st.divider()

st.header("6. Resource Request")

st.write(
    "Test a new resource request and check whether it can be accepted "
    "without making the system unsafe."
)

selected_process = st.selectbox(
    "Select Process",
    [f"P{i}" for i in range(processes)]
)

st.subheader("Requested Resources")

request_cols = st.columns(resources)

request = []

for j in range(resources):

    with request_cols[j]:

        value = st.number_input(
            resource_names[j],
            min_value=0,
            value=0,
            step=1,
            key=f"request_{processes}_{resources}_{j}"
        )

        request.append(int(value))


if st.button(
    "Check Resource Request",
    use_container_width=True
):

    try:

        process_number = int(selected_process[1:])

        result = request_resources(
            process_number,
            request,
            allocation,
            maximum,
            available
        )

        st.subheader("Request Decision")

        if result["accepted"]:

            st.success("REQUEST ACCEPTED")

            st.write(result["reason"])

            st.subheader("Updated Allocation Matrix")

            updated_allocation = pd.DataFrame(
                result["allocation"],
                index=[f"P{i}" for i in range(processes)],
                columns=resource_names
            )

            st.dataframe(
                updated_allocation,
                use_container_width=True
            )

            st.subheader("Updated Available Resources")

            st.write(result["available"].tolist())

            st.subheader("Updated Need Matrix")

            updated_need = pd.DataFrame(
                result["need"],
                index=[f"P{i}" for i in range(processes)],
                columns=resource_names
            )

            st.dataframe(
                updated_need,
                use_container_width=True
            )

            st.subheader("Safe Sequence")

            st.success(
                " → ".join(result["safe_sequence"])
            )

        else:

            st.error("REQUEST REJECTED")

            st.write(result["reason"])

            st.info(
                "The original system allocation remains unchanged."
            )

            if "safe_sequence" in result:
                st.write(
                    "Possible completed processes:",
                    ", ".join(result["safe_sequence"]) or "None"
                )

    except (ValueError, TypeError) as error:

        st.error(f"Request Error: {error}")


# -----------------------------
# Project Information
# -----------------------------

st.divider()

st.caption(
    "Operating Systems Project | Deadlock Management "
    "| Python, NumPy, Pandas & Streamlit"
)
