"""Desktop interface for InfraDoctor's existing diagnostic operations."""
import json
import queue
import threading
from pathlib import Path

from dns_checks import dns_config
from cisco_checks import import_interface_status
from aws_checks import subnet_status
from docker_checks import docker_status
from filebridge import import_diagnostics
from host_inventory import collect, environment
from network_checks import gateway_checks, local_port
from peer_diagnostics import listeners, peer_check, port_conflict
import incidents


def operations(command, diagnose, analyze, labs):
    return {
        "ホスト情報": ((), lambda: collect(command)),
        "DNS設定": ((), lambda: dns_config(command)),
        "宛先のDNS・TCP": (("host", "port"), diagnose),
        "ゲートウェイ": ((), lambda: gateway_checks(collect(command), command)),
        "ループバックTCP": (("port",), local_port),
        "Windows / WSL 接続": (("host", "port"), lambda host, port:
                                peer_check(host, port, environment(), diagnose)),
        "TCPリスナー": (("port",), lambda port: listeners(port, environment(), command)),
        "TCPポート競合": (("port", "address"), lambda port, address:
                           port_conflict(port, address, environment(), command)),
        "Docker": ((), lambda: docker_status(environment(), command)),
        "File Bridge 診断の取込": (("file",), import_diagnostics),
        "Cisco インターフェース状態": (("file",), import_interface_status),
        "AWS サブネット": (("profile", "region", "subnet"), lambda profile, region, subnet:
                            subnet_status(profile, region, subnet, command)),
        "障害ログの分類": (("file",), analyze),
        "障害ログを記録": (("database", "file"), lambda database, file:
                          incidents.record(database, analyze(file))),
        "障害一覧": (("database",), incidents.read),
        "障害詳細と履歴": (("database", "id"), incidents.read),
        "障害状態の更新": (("database", "id", "state"), incidents.set_status),
        "NETLAB シナリオ": ((), labs),
    }


def run_operation(operation, values):
    fields, action = operation
    arguments = []
    for field in fields:
        value = values[field].strip()
        if not value:
            raise ValueError("すべての入力欄に値を指定してください。")
        if field == "port":
            value = int(value)
            if not 1 <= value <= 65535:
                raise ValueError("ポートは1〜65535を指定してください。")
        elif field == "id":
            value = int(value)
            if not 1 <= value <= 2**63 - 1:
                raise ValueError("障害 ID が範囲外です。")
        elif field in ("file", "database"):
            value = Path(value)
        arguments.append(value)
    return action(*arguments)


def launch(command, diagnose, analyze, labs):
    import tkinter as tk
    from tkinter import filedialog, ttk
    from tkinter.scrolledtext import ScrolledText

    actions = operations(command, diagnose, analyze, labs)
    root = tk.Tk()
    root.title("InfraDoctor")
    root.minsize(640, 450)
    content = ttk.Frame(root, padding=16)
    content.pack(fill="both", expand=True)

    selected = tk.StringVar(value=next(iter(actions)))
    selector = ttk.Combobox(content, values=tuple(actions), textvariable=selected, state="readonly")
    selector.pack(fill="x")
    form = ttk.Frame(content, padding=(0, 8))
    form.pack(fill="x")
    labels = {"host": "ホスト名またはIP", "port": "TCPポート", "address": "バインド先IP",
              "file": "診断ファイル", "profile": "AWS プロファイル", "region": "AWS リージョン",
              "subnet": "サブネット ID", "database": "SQLite ファイル", "id": "障害 ID",
              "state": "状態"}
    defaults = {"port": "443", "address": "0.0.0.0"}
    inputs = {}
    responses = queue.Queue()
    status = tk.StringVar(value="診断を選択してください。")

    def pick(variable):
        filename = filedialog.askopenfilename(parent=root)
        if filename:
            variable.set(filename)

    def render_form(_event=None):
        for child in form.winfo_children():
            child.destroy()
        inputs.clear()
        for field in actions[selected.get()][0]:
            row = ttk.Frame(form)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=labels[field], width=20).pack(side="left")
            variable = inputs[field] = tk.StringVar(value=defaults.get(field, ""))
            if field == "state":
                variable.set(incidents.STATES[0])
                widget = ttk.Combobox(row, textvariable=variable, values=incidents.STATES, state="readonly")
            else:
                widget = ttk.Entry(row, textvariable=variable)
            widget.pack(side="left", fill="x", expand=True)
            if field in ("file", "database"):
                ttk.Button(row, text="参照", command=lambda value=variable: pick(value)).pack(side="right")

    def receive():
        try:
            success, value = responses.get_nowait()
        except queue.Empty:
            root.after(100, receive)
            return
        output.configure(state="normal")
        output.delete("1.0", "end")
        output.insert("1.0", value)
        output.configure(state="disabled")
        selector.configure(state="readonly")
        run.configure(state="normal")
        status.set("診断結果を表示しました。" if success else "診断を完了できませんでした。")

    def start():
        operation = actions[selected.get()]
        values = {field: variable.get() for field, variable in inputs.items()}
        run.configure(state="disabled")
        selector.configure(state="disabled")
        status.set("診断中…")

        def work():
            try:
                result = run_operation(operation, values)
                responses.put((True, json.dumps(result, ensure_ascii=False, indent=2)))
            except Exception as exc:
                responses.put((False, str(exc)))

        threading.Thread(target=work, daemon=True).start()
        root.after(100, receive)

    run = ttk.Button(content, text="実行", command=start)
    run.pack(anchor="w")
    ttk.Label(content, textvariable=status).pack(anchor="w", pady=8)
    output = ScrolledText(content, wrap="word", state="disabled")
    output.pack(fill="both", expand=True)
    selector.bind("<<ComboboxSelected>>", render_form)
    render_form()
    root.mainloop()
