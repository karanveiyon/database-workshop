import os
import shutil
import subprocess
import threading
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import time

# ---------- Helper Functions ----------
def get_resource_path(relative_path):
    try:
        base_path = sys._MEIPASS  # For PyInstaller
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def run_mysql_command(mysql_path, username, password, command, database=None):
    cmd = [mysql_path, f"-u{username}"]
    if password:
        cmd.append(f"-p{password}")
    if database:
        cmd += ["-D", database]
    cmd += ["-e", command]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, shell=True)
        if result.returncode == 0:
            return result.stdout.strip().splitlines()[1:]
    except Exception:
        pass
    return []

def fetch_databases(mysql_path=None, username=None, password=None):
    if not mysql_path:
        mysql_path = entry_mysql_path.get().strip()
    if not username:
        username = entry_username.get().strip()
    if not password:
        password = entry_password.get().strip()
    if not os.path.isfile(mysql_path):
        return []
    return run_mysql_command(mysql_path, username, password, "SHOW DATABASES;")

def update_progress(progressbar, text_label, value, text):
    progressbar["value"] = value
    text_label.config(text=text)
    progressbar.update()

# ---------- XAMPP Mechanic Functions ----------
def is_mysql_running():
    try:
        tasklist = subprocess.check_output("tasklist", shell=True).decode().lower()
        return "mysqld.exe" in tasklist
    except Exception as e:
        log_output(f"⚠️ Error checking MySQL status: {e}")
        return False

def get_unique_dir(base_path, base_name):
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    candidate = os.path.join(base_path, f"{base_name}_{timestamp}")
    while os.path.exists(candidate):
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        candidate = os.path.join(base_path, f"{base_name}_{timestamp}")
        time.sleep(1)
    return candidate

def log_output(msg):
    output_box.insert(tk.END, msg + '\n')
    output_box.see(tk.END)

def run_netstat(port, output_text):
    try:
        result = subprocess.check_output(f'netstat -aon | findstr :{port}', shell=True, text=True)
    except subprocess.CalledProcessError:
        result = f"No active connections found on port {port}"
    output_text.config(state='normal')
    output_text.delete(1.0, tk.END)
    output_text.insert(tk.END, result)
    output_text.config(state='disabled')

def kill_pid(pid_input, output_text, dialog):
    pid = pid_input.get().strip()
    if not pid:
        messagebox.showerror("Error", "Please enter a valid PID.")
        return
    try:
        subprocess.check_call(f'taskkill /PID {pid} /F', shell=True)
        messagebox.showinfo("Success", f"Process {pid} has been terminated.")
        dialog.destroy()
    except subprocess.CalledProcessError:
        messagebox.showerror("Error", f"Failed to kill PID {pid}.")

def show_port_dialog():
    dialog = tk.Toplevel(root)
    dialog.title("Check Port Usage")
    dialog.geometry("650x450")

    # Port + Find button frame
    port_frame = tk.Frame(dialog)
    port_frame.pack(pady=10)

    port_label = tk.Label(port_frame, text="Enter Port:")
    port_label.pack(side=tk.LEFT, padx=5)

    port_input = tk.Entry(port_frame, width=10)
    port_input.insert(0, "3306")
    port_input.pack(side=tk.LEFT)

    output_text = tk.Text(dialog, height=12, state='disabled')
    output_text.pack(pady=10, fill=tk.BOTH, expand=True)

    scroll = tk.Scrollbar(dialog, command=output_text.yview)
    scroll.pack(side=tk.RIGHT, fill=tk.Y)
    output_text.config(yscrollcommand=scroll.set)

    find_btn = tk.Button(port_frame, text="Find 🔍", command=lambda: run_netstat(port_input.get(), output_text))
    find_btn.pack(side=tk.LEFT, padx=5)

    pid_label = tk.Label(dialog, text="Enter PID to Stop:")
    pid_label.pack(pady=5)

    pid_input = tk.Entry(dialog)
    pid_input.pack(pady=5)

    btn_frame = tk.Frame(dialog)
    btn_frame.pack(pady=10)

    stop_btn = tk.Button(btn_frame, text="Stop", command=lambda: kill_pid(pid_input, output_text, dialog))
    stop_btn.pack(side=tk.LEFT, padx=5)

def perform_repair():
    mysql_exe_path = entry_mysql_path.get().strip()
    if not mysql_exe_path or not os.path.isfile(mysql_exe_path):
        messagebox.showerror("Error", "Please set a valid MySQL executable path first.")
        return
        
    # Extract MySQL directory from executable path
    mysql_dir = os.path.dirname(os.path.dirname(mysql_exe_path))  # Goes from bin to mysql directory
    
    if is_mysql_running():
        proceed = messagebox.askyesno("MySQL is Running", "⚠️ MySQL appears to be running.\n\nDo you want to proceed and stop the process manually?")
        if proceed:
            show_port_dialog()
            return  # Wait for user to kill manually before proceeding
        else:
            messagebox.showinfo("Aborted", "Operation cancelled by user.")
            return

    if not os.path.isdir(mysql_dir):
        messagebox.showerror("Invalid Path", "Selected XAMPP MySQL directory is invalid.")
        return

    log_output(f"🔧 Starting repair at: {mysql_dir}")

    data_dir = os.path.join(mysql_dir, "data")
    backup_dir = os.path.join(mysql_dir, "backup")

    # Step 1: Rename data folder
    if os.path.exists(data_dir):
        data_old_dir = os.path.join(mysql_dir, "data_old")
        if os.path.exists(data_old_dir):
            data_old_dir = get_unique_dir(mysql_dir, "data_old")
            log_output(f"⚠️ 'data_old' exists. Renaming to {data_old_dir}")
        else:
            log_output(f"➡️ Renaming 'data' to 'data_old'")
        shutil.move(data_dir, data_old_dir)
    else:
        log_output("❌ 'data' folder not found.")
        data_old_dir = None

    # Step 2: Copy backup to data
    if os.path.exists(backup_dir):
        shutil.copytree(backup_dir, data_dir)
        log_output("✅ 'backup' copied to 'data'")
    else:
        log_output("❌ 'backup' directory not found.")
        return

    # Step 3: Copy old DBs (excluding system folders)
    if data_old_dir:
        exclude = {"mysql", "performance_schema", "phpmyadmin"}
        for item in os.listdir(data_old_dir):
            src = os.path.join(data_old_dir, item)
            dst = os.path.join(data_dir, item)
            if os.path.isdir(src) and item not in exclude:
                if os.path.exists(dst):
                    shutil.copytree(src, dst, dirs_exist_ok=True)
                    log_output(f"📁 Merged {item} into 'data'")
                else:
                    shutil.copytree(src, dst)
                    log_output(f"📁 Copied {item} to 'data'")
        ibdata1 = os.path.join(data_old_dir, "ibdata1")
        if os.path.exists(ibdata1):
            shutil.copy2(ibdata1, data_dir)
            log_output("✅ 'ibdata1' copied successfully.")
        else:
            log_output("⚠️ 'ibdata1' not found in 'data_old'.")
    else:
        log_output("⚠️ No 'data_old' created. Skipping DB copy.")

    log_output("✅ Repair completed successfully!")

# ---------- Async Database Loading ----------
def refresh_db_list():
    """Async refresh for export/delete tabs"""
    def _fetch():
        dbs = fetch_databases()
        root.after(0, lambda: _update_ui(dbs))
    
    def _update_ui(dbs):
        combo_db_export["values"] = dbs
        combo_db_delete["values"] = dbs
        if dbs:
            if not combo_db_export.get():
                combo_db_export.current(0)
            if not combo_db_delete.get():
                combo_db_delete.current(0)
    
    threading.Thread(target=_fetch, daemon=True).start()

def refresh_manage_db_list():
    """Async refresh for manage tables tab"""
    def _fetch():
        dbs = fetch_databases()
        root.after(0, lambda: _update_ui(dbs))
    
    def _update_ui(dbs):
        combo_db_manage["values"] = dbs
        if dbs and not combo_db_manage.get():
            combo_db_manage.current(0)
            load_table_list_manage()
    
    threading.Thread(target=_fetch, daemon=True).start()

def browse_mysql_exe(entry_field):
    file_path = filedialog.askopenfilename(
        title="Select MySQL Executable",
        filetypes=[("Executable files", "*.exe"), ("All files", "*.*")]
    )
    if file_path:
        entry_field.delete(0, tk.END)
        entry_field.insert(0, file_path)
        refresh_db_list()
        refresh_manage_db_list()

# ---------- Import ----------
def browse_sql_file():
    file_path = filedialog.askopenfilename(
        title="Select SQL File",
        filetypes=[("SQL files", "*.sql"), ("All files", "*.*")]
    )
    if file_path:
        entry_sql_path.delete(0, tk.END)
        entry_sql_path.insert(0, file_path)

def import_sql():
    threading.Thread(target=_import_sql_thread, daemon=True).start()

def _import_sql_thread():
    sql_path = entry_sql_path.get().strip()
    mysql_path = entry_mysql_path.get().strip()
    username = entry_username.get().strip()
    password = entry_password.get().strip()
    db_name = entry_dbname.get().strip()

    if not sql_path or not os.path.isfile(sql_path):
        root.after(0, lambda: messagebox.showerror("Error", "Please select a valid SQL file."))
        return
    if not os.path.isfile(mysql_path):
        root.after(0, lambda: messagebox.showerror("Error", "Invalid MySQL executable path."))
        return
    if not username or not db_name:
        root.after(0, lambda: messagebox.showerror("Error", "Username and database name are required."))
        return

    root.after(0, lambda: update_progress(progress_import, lbl_progress_import, 10, "Checking database..."))
    create_cmd = [mysql_path, f"-u{username}"]
    if password:
        create_cmd.append(f"-p{password}")
    create_cmd += ["-e", f"CREATE DATABASE IF NOT EXISTS `{db_name}`;"]
    subprocess.run(create_cmd, shell=True)

    root.after(0, lambda: update_progress(progress_import, lbl_progress_import, 40, "Importing SQL file..."))

    import_cmd = [mysql_path, f"-u{username}"]
    if password:
        import_cmd.append(f"-p{password}")
    import_cmd.append(db_name)

    try:
        with open(sql_path, "rb") as f:
            subprocess.run(import_cmd, stdin=f, shell=True, check=True)
        root.after(0, lambda: update_progress(progress_import, lbl_progress_import, 100, "Import complete ✅"))
        root.after(0, lambda: messagebox.showinfo("Success", f"Database '{db_name}' imported successfully!"))
        refresh_db_list()
        refresh_manage_db_list()
    except subprocess.CalledProcessError:
        root.after(0, lambda: update_progress(progress_import, lbl_progress_import, 0, "Import failed ❌"))
        root.after(0, lambda: messagebox.showerror("Error", "Failed to import SQL file."))

# ---------- Export ----------
def export_database():
    threading.Thread(target=_export_database_thread, daemon=True).start()

def _export_database_thread():
    mysql_path = entry_mysql_path.get().strip()
    username = entry_username.get().strip()
    password = entry_password.get().strip()
    db_name = combo_db_export.get().strip()

    if not db_name:
        root.after(0, lambda: messagebox.showerror("Error", "Please select a database to export."))
        return

    save_path = filedialog.asksaveasfilename(defaultextension=".sql", filetypes=[("SQL files", "*.sql")])
    if not save_path:
        return

    dump_path = mysql_path.replace("mysql.exe", "mysqldump.exe")

    root.after(0, lambda: update_progress(progress_export, lbl_progress_export, 20, "Exporting database..."))

    cmd = [dump_path, f"-u{username}"]
    if password:
        cmd.append(f"-p{password}")
    cmd.append(db_name)

    try:
        with open(save_path, "w", encoding="utf-8") as f:
            subprocess.run(cmd, shell=True, check=True, stdout=f)
        root.after(0, lambda: update_progress(progress_export, lbl_progress_export, 100, "Export complete ✅"))
        root.after(0, lambda: messagebox.showinfo("Success", f"Database '{db_name}' exported successfully!"))
    except subprocess.CalledProcessError:
        root.after(0, lambda: update_progress(progress_export, lbl_progress_export, 0, "Export failed ❌"))
        root.after(0, lambda: messagebox.showerror("Error", "Failed to export database."))

# ---------- Delete ----------
def delete_database():
    threading.Thread(target=_delete_database_thread, daemon=True).start()

def _delete_database_thread():
    mysql_path = entry_mysql_path.get().strip()
    username = entry_username.get().strip()
    password = entry_password.get().strip()
    db_name = combo_db_delete.get().strip()

    if not db_name:
        root.after(0, lambda: messagebox.showerror("Error", "Please select a database to delete."))
        return

    confirm = messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete database '{db_name}'?")
    if not confirm:
        return

    root.after(0, lambda: update_progress(progress_delete, lbl_progress_delete, 50, "Deleting database..."))

    delete_cmd = [mysql_path, f"-u{username}"]
    if password:
        delete_cmd.append(f"-p{password}")
    delete_cmd += ["-e", f"DROP DATABASE `{db_name}`;"]

    try:
        subprocess.run(delete_cmd, shell=True, check=True)
        root.after(0, lambda: update_progress(progress_delete, lbl_progress_delete, 100, "Database deleted ✅"))
        root.after(0, lambda: messagebox.showinfo("Deleted", f"Database '{db_name}' deleted successfully!"))
        refresh_db_list()
        refresh_manage_db_list()
    except subprocess.CalledProcessError:
        root.after(0, lambda: update_progress(progress_delete, lbl_progress_delete, 0, "Deletion failed ❌"))
        root.after(0, lambda: messagebox.showerror("Error", "Failed to delete database."))

# ---------- Manage Tables ----------
def load_table_list_manage(event=None):
    """Async table loading"""
    for widget in scrollable_frame.winfo_children():
        widget.destroy()
    
    db_name = combo_db_manage.get().strip()
    if not db_name:
        return
    
    # Show loading indicator
    loading_label = tk.Label(scrollable_frame, text="Loading tables...", bg="#f9f9f9", fg="#666")
    loading_label.pack(pady=20)
    
    def _fetch():
        mysql_path = entry_mysql_path.get().strip()
        username = entry_username.get().strip()
        password = entry_password.get().strip()
        tables = run_mysql_command(mysql_path, username, password, "SHOW TABLES;", db_name)
        root.after(0, lambda: _update_ui(tables))
    
    def _update_ui(tables):
        for widget in scrollable_frame.winfo_children():
            widget.destroy()
        table_vars.clear()
        for t in tables:
            var = tk.BooleanVar()
            table_vars[t] = var
            ttk.Checkbutton(scrollable_frame, text=t, variable=var).pack(anchor="w", padx=20, pady=2)
    
    threading.Thread(target=_fetch, daemon=True).start()

def perform_table_action_manage(action):
    selected_tables = [t for t, v in table_vars.items() if v.get()]
    if not selected_tables:
        messagebox.showwarning("No Tables Selected", "Please select one or more tables to proceed.")
        return

    db_name = combo_db_manage.get().strip()
    if not db_name:
        messagebox.showerror("Error", "Select a database first.")
        return

    confirm = messagebox.askyesno("Confirm", f"Are you sure you want to {action.upper()} the selected tables?")
    if not confirm:
        return

    threading.Thread(target=lambda: _perform_action_thread(action, selected_tables, db_name), daemon=True).start()

def _perform_action_thread(action, selected_tables, db_name):
    mysql_path = entry_mysql_path.get().strip()
    username = entry_username.get().strip()
    password = entry_password.get().strip()
    disable_fk = var_disable_fk.get()

    commands = []
    if disable_fk:
        commands.append("SET FOREIGN_KEY_CHECKS=0;")
    
    for t in selected_tables:
        if action == "truncate":
            commands.append(f"TRUNCATE TABLE `{t}`;")
        elif action == "delete":
            commands.append(f"DELETE FROM `{t}`;")
        elif action == "drop":
            commands.append(f"DROP TABLE `{t}`;")
    
    if disable_fk:
        commands.append("SET FOREIGN_KEY_CHECKS=1;")

    try:
        full_command = " ".join(commands)
        cmd = [mysql_path, f"-u{username}"]
        if password:
            cmd.append(f"-p{password}")
        cmd += ["-D", db_name, "-e", full_command]
        
        subprocess.run(cmd, shell=True, capture_output=True, text=True, check=True)
        root.after(0, lambda: messagebox.showinfo("Success", f"Operation '{action.upper()}' completed successfully!"))
        root.after(0, load_table_list_manage)
    except subprocess.CalledProcessError as e:
        error_msg = f"Failed to {action} selected tables.\nError: {e.stderr}"
        root.after(0, lambda: messagebox.showerror("Error", error_msg))

# ---------- Tab Change Handler ----------
def on_tab_change(event):
    """Load data when tab is selected"""
    selected_tab = event.widget.index("current")
    
    if selected_tab == 1:  # Export tab
        refresh_db_list()
    elif selected_tab == 2:  # Delete tab
        refresh_db_list()
    elif selected_tab == 3:  # Manage tab
        refresh_manage_db_list()

# ---------- GUI Setup ----------
root = tk.Tk()
root.title("Techscription's Database Workshop - Import | Export | Delete | Manage | XAMPP Mechanic")
root.geometry("900x700")
root.minsize(800, 600)

# Title + Logo
title_frame = tk.Frame(root)
title_frame.pack(pady=10)
try:
    logo_img = Image.open(get_resource_path("logo.png"))
    logo_img = logo_img.resize((40, 40), Image.LANCZOS)
    logo = ImageTk.PhotoImage(logo_img)
    logo_label = tk.Label(title_frame, image=logo)
    logo_label.pack(side=tk.LEFT, padx=10)
except Exception as e:
    print("Logo load failed:", e)
title_label = tk.Label(title_frame, text=" Database Workshop (DB Coolie)", font=("Segoe UI", 12, "bold"))
title_label.pack(side=tk.LEFT)

style = ttk.Style()
style.configure("TNotebook.Tab", padding=[15, 5], font=('Segoe UI', 10, 'bold'))

# MySQL Path Frame
frame_exec = ttk.LabelFrame(root, text="⚙ MySQL Executable Path", padding=10)
frame_exec.pack(fill="x", padx=15, pady=10)
entry_mysql_path = ttk.Entry(frame_exec, width=70)
entry_mysql_path.insert(0, r"C:\xampp\mysql\bin\mysql.exe")
entry_mysql_path.grid(row=0, column=0, padx=5, pady=5, sticky="w")
ttk.Button(frame_exec, text="📂 Browse", command=lambda: browse_mysql_exe(entry_mysql_path)).grid(row=0, column=1, padx=5, pady=5, sticky="e")

# Notebook Tabs
tabs = ttk.Notebook(root)
tabs.pack(expand=True, fill="both", padx=15, pady=10)
tabs.bind("<<NotebookTabChanged>>", on_tab_change)

# ---------- Import Tab ----------
tab_import = tk.Frame(tabs, bg="#f9f9f9")
tabs.add(tab_import, text="Import Database")
tk.Label(tab_import, text="SQL File:", bg="#f9f9f9").pack(pady=5)
frame_sql = tk.Frame(tab_import, bg="#f9f9f9")
frame_sql.pack()
entry_sql_path = tk.Entry(frame_sql, width=45)
entry_sql_path.pack(side=tk.LEFT, padx=5)
tk.Button(frame_sql, text="Browse", command=browse_sql_file).pack(side=tk.LEFT)

tk.Label(tab_import, text="MySQL Username:", bg="#f9f9f9").pack(pady=5)
entry_username = tk.Entry(tab_import, width=40)
entry_username.insert(0, "root")
entry_username.pack()
tk.Label(tab_import, text="MySQL Password:", bg="#f9f9f9").pack(pady=5)
entry_password = tk.Entry(tab_import, width=40, show="*")
entry_password.pack()
tk.Label(tab_import, text="Database Name:", bg="#f9f9f9").pack(pady=5)
entry_dbname = tk.Entry(tab_import, width=40)
entry_dbname.pack()
tk.Button(tab_import, text="Import Database", bg="#4CAF50", fg="white", font=("Segoe UI", 10, "bold"), command=import_sql).pack(pady=15)

progress_import = ttk.Progressbar(tab_import, length=400, mode="determinate")
progress_import.pack(pady=5)
lbl_progress_import = tk.Label(tab_import, text="", bg="#f9f9f9")
lbl_progress_import.pack()

# ---------- Export Tab ----------
tab_export = tk.Frame(tabs, bg="#f9f9f9")
tabs.add(tab_export, text="Export Database")
tk.Label(tab_export, text="Select Database to Export:", bg="#f9f9f9").pack(pady=10)
combo_db_export = ttk.Combobox(tab_export, width=45, state="readonly")
combo_db_export.pack()
tk.Button(tab_export, text="Export Database", bg="#2196F3", fg="white", font=("Segoe UI", 10, "bold"), command=export_database).pack(pady=15)
progress_export = ttk.Progressbar(tab_export, length=400, mode="determinate")
progress_export.pack(pady=5)
lbl_progress_export = tk.Label(tab_export, text="", bg="#f9f9f9")
lbl_progress_export.pack()

# ---------- Delete Tab ----------
tab_delete = tk.Frame(tabs, bg="#f9f9f9")
tabs.add(tab_delete, text="Delete Database")
tk.Label(tab_delete, text="Select Database to Delete:", bg="#f9f9f9").pack(pady=10)
combo_db_delete = ttk.Combobox(tab_delete, width=45, state="readonly")
combo_db_delete.pack()
tk.Button(tab_delete, text="Delete Database", bg="#E53935", fg="white", font=("Segoe UI", 10, "bold"), command=delete_database).pack(pady=15)
progress_delete = ttk.Progressbar(tab_delete, length=400, mode="determinate")
progress_delete.pack(pady=5)
lbl_progress_delete = tk.Label(tab_delete, text="", bg="#f9f9f9")
lbl_progress_delete.pack()

# ---------- Manage Tables Tab ----------
tab_manage = tk.Frame(tabs, bg="#f9f9f9")
tabs.add(tab_manage, text="Manage Tables")

tk.Label(tab_manage, text="Select Database:", bg="#f9f9f9").pack(pady=10)
combo_db_manage = ttk.Combobox(tab_manage, width=45, state="readonly")
combo_db_manage.pack()
combo_db_manage.bind("<<ComboboxSelected>>", load_table_list_manage)

frame_manage_content = tk.Frame(tab_manage, bg="#f9f9f9")
frame_manage_content.pack(padx=10, pady=5, fill="both", expand=True)

frame_table_list = tk.Frame(frame_manage_content, bg="#f9f9f9", relief="groove", bd=1)
frame_table_list.pack(side="left", fill="both", expand=True, padx=5)

tk.Label(frame_table_list, text="Available Tables", bg="#f9f9f9", font=("Segoe UI", 10, "bold")).pack(pady=5)

canvas = tk.Canvas(frame_table_list, bg="#f9f9f9", highlightthickness=0)
scrollbar = ttk.Scrollbar(frame_table_list, orient="vertical", command=canvas.yview)
scrollable_frame = tk.Frame(canvas, bg="#f9f9f9")
scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
canvas.configure(yscrollcommand=scrollbar.set)
canvas.pack(side="left", fill="both", expand=True, padx=5, pady=5)
scrollbar.pack(side="right", fill="y")

table_vars = {}

frame_actions = tk.Frame(frame_manage_content, bg="#f9f9f9", relief="groove", bd=1)
frame_actions.pack(side="right", fill="y", padx=5)

tk.Label(frame_actions, text="Table Actions", bg="#f9f9f9", font=("Segoe UI", 10, "bold")).pack(pady=10)

var_disable_fk = tk.BooleanVar()
tk.Checkbutton(
    frame_actions, 
    text="Disable Foreign Key Checks", 
    bg="#f9f9f9", 
    variable=var_disable_fk
).pack(pady=10)

tk.Button(
    frame_actions, 
    text="Truncate Selected", 
    bg="#FF9800", 
    fg="white", 
    width=20,
    font=("Segoe UI", 9, "bold"), 
    command=lambda: perform_table_action_manage("truncate")
).pack(pady=5)

tk.Button(
    frame_actions, 
    text="Delete Rows", 
    bg="#9C27B0", 
    fg="white", 
    width=20,
    font=("Segoe UI", 9, "bold"), 
    command=lambda: perform_table_action_manage("delete")
).pack(pady=5)

tk.Button(
    frame_actions, 
    text="Drop Tables", 
    bg="#E53935", 
    fg="white", 
    width=20,
    font=("Segoe UI", 9, "bold"), 
    command=lambda: perform_table_action_manage("drop")
).pack(pady=5)

# ---------- XAMPP Mechanic Tab ----------
tab_mechanic = tk.Frame(tabs, bg="#f9f9f9")
tabs.add(tab_mechanic, text="XAMPP Mechanic")

# Title for Mechanic tab
title_frame_mechanic = tk.Frame(tab_mechanic, bg="#f9f9f9")
title_frame_mechanic.pack(pady=10)

try:
    logo_img_mechanic = Image.open(get_resource_path("xampp_mechanic.png"))
    logo_img_mechanic = logo_img_mechanic.resize((40, 40), Image.LANCZOS)
    logo_mechanic = ImageTk.PhotoImage(logo_img_mechanic)
    logo_label_mechanic = tk.Label(title_frame_mechanic, image=logo_mechanic, bg="#f9f9f9")
    logo_label_mechanic.pack(side=tk.LEFT, padx=10)
except Exception as e:
    print("XAMPP Mechanic logo load failed:", e)

title_label_mechanic = tk.Label(title_frame_mechanic, text="Techscription Xampp Mechanic!", 
                               font=("Segoe UI", 12, "bold"), bg="#f9f9f9")
title_label_mechanic.pack(side=tk.LEFT)

# Info frame
info_frame = tk.Frame(tab_mechanic, bg="#f9f9f9")
info_frame.pack(pady=10, padx=15, fill="x")

info_text = tk.Label(info_frame, 
                    text="This tool will repair your MySQL installation by:\n"
                         "1. Creating a backup of your current data folder\n"
                         "2. Restoring from the backup folder\n"
                         "3. Preserving your existing databases\n\n"
                         "Make sure MySQL is stopped before proceeding.",
                    bg="#f9f9f9", 
                    justify=tk.LEFT,
                    font=("Segoe UI", 9))
info_text.pack(anchor="w")

# Repair button
repair_btn = tk.Button(tab_mechanic, text="🛠️ Repair Now", bg="#00FF3C", fg="white", 
                      font=("Segoe UI", 10, "bold"), command=perform_repair)
repair_btn.pack(pady=15)

# Output display
output_frame = tk.Frame(tab_mechanic, bg="#f9f9f9")
output_frame.pack(padx=15, pady=10, fill="both", expand=True)

output_box = tk.Text(output_frame, height=15, bg="#f4f4f4", fg="#333", wrap="word")
output_box.pack(side=tk.LEFT, fill="both", expand=True)

scrollbar_output = tk.Scrollbar(output_frame, command=output_box.yview)
scrollbar_output.pack(side=tk.RIGHT, fill="y")
output_box.config(yscrollcommand=scrollbar_output.set)

# ---------- Initial Load ----------
root.after(500, refresh_db_list)
root.mainloop()