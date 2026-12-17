import sys
from algorithms.sjf import sjf
from algorithms.priority import priority_scheduling
from algorithms.round_robin import round_robin
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QTableWidget,
    QTableWidgetItem, QComboBox, QHeaderView,
    QScrollArea
)
from PySide6.QtCore import Qt

class CPUSchedulingApp(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("CPU Scheduling Simulator")
        self.setMinimumSize(1000, 650)

        # إضافة Scroll Area لمنع تداخل العناصر على الشاشات الصغيرة
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; }")
        self.setCentralWidget(scroll)

        main = QWidget()
        scroll.setWidget(main)

        layout = QVBoxLayout(main)
        layout.setSpacing(10)
        layout.setContentsMargins(25, 15, 25, 15)

        title = QLabel("CPU SCHEDULING SIMULATOR")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            font-size: 26px;
            font-weight: bold;
            color: #38BDF8;
            padding: 8px;
        """)
        layout.addWidget(title)

        subtitle = QLabel("Manage Processes and Analyze CPU Performance")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #CBD5E1; font-size: 13px;")
        layout.addWidget(subtitle)

        form_title = QLabel("Process Management")
        form_title.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: white;"
        )
        layout.addWidget(form_title)

        inputs = QHBoxLayout()

        self.pid = QLineEdit()
        self.pid.setPlaceholderText("Process ID")

        self.arrival = QLineEdit()
        self.arrival.setPlaceholderText("Arrival Time")

        self.burst = QLineEdit()
        self.burst.setPlaceholderText("Burst Time")

        self.priority = QLineEdit()
        self.priority.setPlaceholderText("Priority")
        self.quantum = QLineEdit()
        self.quantum.setPlaceholderText("Time Quantum")

        for field in [self.pid, self.arrival, self.burst, self.priority, self.quantum]:
            field.setMinimumHeight(38)
            inputs.addWidget(field)

        layout.addLayout(inputs)

        buttons = QHBoxLayout()

        add_button = QPushButton("Add Process")
        add_button.clicked.connect(self.add_process)

        delete_button = QPushButton("Delete Selected")
        delete_button.clicked.connect(self.delete_process)

        buttons.addWidget(add_button)
        buttons.addWidget(delete_button)

        layout.addLayout(buttons)

        table_title = QLabel("Processes Table")
        table_title.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: white;"
        )
        layout.addWidget(table_title)

        self.table = QTableWidget()
        self.table.setMinimumHeight(140)
        self.table.verticalHeader().setDefaultSectionSize(32)
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([
            "Process ID", "Arrival Time",
            "Burst Time", "Priority"
        ])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        layout.addWidget(self.table, 1)

        algorithm_title = QLabel("Scheduling Algorithm")
        algorithm_title.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: white;"
        )
        layout.addWidget(algorithm_title)

        self.algorithm = QComboBox()
        self.algorithm.addItems([
            "FCFS",
            "SJF",
            "Priority",
            "Round Robin"
        ])
        self.algorithm.setMinimumHeight(38)
        layout.addWidget(self.algorithm)

        self.run_button = QPushButton("Run Simulation")
        self.run_button.setMinimumHeight(40)
        self.run_button.clicked.connect(self.show_results)
        layout.addWidget(self.run_button)

        results_title = QLabel("Scheduling Results")
        results_title.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: #38BDF8;"
        )
        layout.addWidget(results_title)

        self.results_table = QTableWidget()
        self.results_table.setMinimumHeight(140)
        self.results_table.verticalHeader().setDefaultSectionSize(32)
        self.results_table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.results_table.setColumnCount(5)
        self.results_table.setHorizontalHeaderLabels([
            "Process ID",
            "Completion Time",
            "Turnaround Time",
            "Waiting Time",
            "Algorithm"
        ])
        self.results_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        layout.addWidget(self.results_table, 1)

        self.average_label = QLabel("Average Waiting Time: -- | Average Turnaround Time: --")
        self.average_label.setStyleSheet(
            "font-size: 14px; color: white; padding: 6px;"
        )
        layout.addWidget(self.average_label)

        self.gantt_title = QLabel("Gantt Chart")
        self.gantt_title.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: #38BDF8;"
        )
        layout.addWidget(self.gantt_title)

        self.gantt_container = QWidget()
        self.gantt_layout = QHBoxLayout(self.gantt_container)
        self.gantt_layout.setSpacing(3)
        self.gantt_layout.setContentsMargins(5, 5, 5, 5)

        layout.addWidget(self.gantt_container)


        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #101827;
            }

            QLineEdit, QComboBox {
                background-color: #1E293B;
                color: white;
                border: 1px solid #475569;
                border-radius: 7px;
                padding: 6px;
                font-size: 14px;
            }
            QComboBox QAbstractItemView {
    background-color: #1E293B;
    color: white;
    selection-background-color: #0284C7;
    selection-color: white;
}
            


            QPushButton {
                background-color: #0284C7;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 10px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #0369A1;
            }

            QTableWidget {
                background-color: #1E293B;
                color: white;
                gridline-color: #475569;
                border: 1px solid #475569;
            }

            QHeaderView::section {
                background-color: #334155;
                color: white;
                padding: 6px;
                font-weight: bold;
            }

            QLabel {
                color: white;
            }
        """)

    def add_process(self):
        values = [
            self.pid.text().strip(),
            self.arrival.text().strip(),
            self.burst.text().strip(),
            self.priority.text().strip()
        ]

        if not all(values):
            self.average_label.setText("Please fill in all process fields!")
            return

        try:
            arrival = int(values[1])
            burst = int(values[2])
            priority = int(values[3])

            if arrival < 0:
                self.average_label.setText("Arrival Time cannot be negative!")
                return

            if burst <= 0:
                self.average_label.setText("Burst Time must be greater than zero!")
                return

            if priority < 0:
                self.average_label.setText("Priority cannot be negative!")
                return

            for row in range(self.table.rowCount()):
                item = self.table.item(row, 0)
                if item and item.text() == values[0]:
                    self.average_label.setText("Process ID already exists!")
                    return

            row = self.table.rowCount()
            self.table.insertRow(row)

            self.table.setItem(row, 0, QTableWidgetItem(values[0]))
            self.table.setItem(row, 1, QTableWidgetItem(str(arrival)))
            self.table.setItem(row, 2, QTableWidgetItem(str(burst)))
            self.table.setItem(row, 3, QTableWidgetItem(str(priority)))

            self.average_label.setText("")

            self.pid.clear()
            self.arrival.clear()
            self.burst.clear()
            self.priority.clear()

        except ValueError:
            self.average_label.setText(
                "Please enter valid numeric values for Arrival, Burst, and Priority!"
            )


    def delete_process(self):
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)

    def run_fcfs(self):
        processes = []

        for row in range(self.table.rowCount()):
            pid = self.table.item(row, 0).text()
            arrival = int(self.table.item(row, 1).text())
            burst = int(self.table.item(row, 2).text())

            processes.append({
                "pid": pid,
                "arrival": arrival,
                "burst": burst
            })

        processes.sort(key=lambda p: p["arrival"])

        current_time = 0
        results = []

        for process in processes:
            start_time = max(current_time, process["arrival"])
            completion = start_time + process["burst"]
            turnaround = completion - process["arrival"]
            waiting = turnaround - process["burst"]

            results.append({
                "pid": process["pid"],
                "start": start_time,
                "waiting": waiting,
                "turnaround": turnaround,
                "completion": completion
            })

            current_time = completion

        return results

    def run_sjf(self):
        processes = []

        for row in range(self.table.rowCount()):
            pid = self.table.item(row, 0).text()
            arrival = int(self.table.item(row, 1).text())
            burst = int(self.table.item(row, 2).text())

            processes.append({
                "pid": pid,
                "arrival": arrival,
                "burst": burst
            })

        return sjf(processes)

    def run_priority(self):
        processes = []

        for row in range(self.table.rowCount()):
            pid = self.table.item(row, 0).text()
            arrival = int(self.table.item(row, 1).text())
            burst = int(self.table.item(row, 2).text())
            priority = int(self.table.item(row, 3).text())

            processes.append({
                "pid": pid,
                "arrival": arrival,
                "burst": burst,
                "priority": priority
            })

        return priority_scheduling(processes)


    def run_round_robin(self):
        processes = []

        for row in range(self.table.rowCount()):
            pid = self.table.item(row, 0).text()
            arrival = int(self.table.item(row, 1).text())
            burst = int(self.table.item(row, 2).text())

            processes.append({
                "pid": pid,
                "arrival": arrival,
                "burst": burst
            })

        quantum_text = self.quantum.text().strip()

        if not quantum_text:
            self.average_label.setText("Please enter Time Quantum!")
            return None

        try:
            quantum = int(quantum_text)

            if quantum <= 0:
                self.average_label.setText(
                    "Time Quantum must be greater than zero!"
                )
                return None

        except ValueError:
            self.average_label.setText(
                "Please enter a valid Time Quantum!"
            )
            return None

        results, gantt = round_robin(
            processes, quantum, return_gantt=True
        )

        self.gantt_data = gantt

        return results


    def display_gantt(self, gantt):
        while self.gantt_layout.count():
            item = self.gantt_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        for block in gantt:
            duration = block["end"] - block["start"]

            segment = QWidget()
            segment.setStyleSheet("""
                QWidget {
                    background-color: #075985;
                    border: 1px solid #38BDF8;
                    border-radius: 6px;
                }
            """)

            segment_layout = QVBoxLayout(segment)
            segment_layout.setContentsMargins(4, 8, 4, 8)

            process_label = QLabel(block["pid"])
            process_label.setAlignment(
                Qt.AlignmentFlag.AlignCenter
            )
            process_label.setStyleSheet(
                "color: white; font-weight: bold; border: none;"
            )

            time_label = QLabel(
                f'{block["start"]} - {block["end"]}'
            )
            time_label.setAlignment(
                Qt.AlignmentFlag.AlignCenter
            )
            time_label.setStyleSheet(
                "color: white; font-size: 10px; border: none;"
            )

            segment_layout.addWidget(process_label)
            segment_layout.addWidget(time_label)

            self.gantt_layout.addWidget(segment, duration)

        self.gantt_layout.addStretch()



    def show_results(self):
        if self.table.rowCount() == 0:
            self.average_label.setText("Please add processes first!")
            return

        selected = self.algorithm.currentText()

        if selected == "FCFS":
            results = self.run_fcfs()

        elif selected == "SJF":
            results = self.run_sjf()

        elif selected == "Priority":
            results = self.run_priority()

        elif selected == "Round Robin":
            results = self.run_round_robin()
            if results is None:
                return

        else:
            self.average_label.setText(
                "This algorithm is not implemented yet."
            )
            return

        self.results_table.setRowCount(len(results))

        if selected == "Round Robin":
            gantt = self.gantt_data

        else:
            gantt = []

            sorted_results = sorted(results, key=lambda r: r["start"])

            current_time = 0

            for result in sorted_results:

                if result["start"] > current_time:
                    gantt.append({
                        "pid": "IDLE",
                        "start": current_time,
                        "end": result["start"]
                    })

                gantt.append({
                    "pid": result["pid"],
                    "start": result["start"],
                    "end": result["completion"]
                })

                current_time = result["completion"]
        self.display_gantt(gantt)


        for row, result in enumerate(results):
            values = [
                result["pid"],
                str(result["completion"]),
                str(result["turnaround"]),
                str(result["waiting"]),
                selected
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.results_table.setItem(row, column, item)

        avg_waiting = sum(r["waiting"] for r in results) / len(results)
        avg_turnaround = sum(r["turnaround"] for r in results) / len(results)

        self.average_label.setText(
            f"Average Waiting Time: {avg_waiting:.2f}   |   "
            f"Average Turnaround Time: {avg_turnaround:.2f}"
        )



if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CPUSchedulingApp()
    window.show()
    sys.exit(app.exec())