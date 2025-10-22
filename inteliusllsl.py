import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import logging
from logging.handlers import RotatingFileHandler
import os
import traceback
import datetime
import tkinterdnd2 as tkdnd
import warnings

warnings.filterwarnings('ignore')


class ParametricDataAnalyzer:
    def __init__(self, root):
        self.root = tkdnd.Tk()
        self.root.title("Parametric Data Distribution Analyzer")
        self.root.geometry("1400x900")
        self.data = None
        self.parametric_keys = []
        self.parameter_descriptions = {}
        self.setup_logging()
        self.setup_ui()

    def setup_logging(self):
        """Configure logging system"""
        if not os.path.exists('logs'):
            os.makedirs('logs')

        self.logger = logging.getLogger('ParametricAnalyzer')
        self.logger.setLevel(logging.DEBUG)

        log_file = f"logs/analysis_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        fh = RotatingFileHandler(log_file, maxBytes=5 * 1024 * 1024, backupCount=3)
        fh.setLevel(logging.DEBUG)

        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)

        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        fh.setFormatter(formatter)
        ch.setFormatter(formatter)

        self.logger.addHandler(fh)
        self.logger.addHandler(ch)

        self.logger.info("Application initialized")

    def log_exception(self, message):
        """Log an exception with traceback"""
        self.logger.error(f"{message}\n{traceback.format_exc()}")

    def setup_ui(self):
        """Setup the main user interface"""
        try:
            # Main frame
            main_frame = ttk.Frame(self.root, padding="10")
            main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

            # Configure grid weights
            self.root.columnconfigure(0, weight=1)
            self.root.rowconfigure(0, weight=1)
            main_frame.columnconfigure(1, weight=1)
            main_frame.rowconfigure(2, weight=1)

            # Title
            title_label = ttk.Label(main_frame, text="Parametric Data Distribution Analyzer",
                                    font=("Arial", 16, "bold"))
            title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))

            # File upload section
            upload_frame = ttk.LabelFrame(main_frame, text="Data Upload", padding="10")
            upload_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
            upload_frame.columnconfigure(1, weight=1)

            ttk.Button(upload_frame, text="Browse CSV File",
                       command=self.browse_file).grid(row=0, column=0, padx=(0, 10))

            self.file_path_label = ttk.Label(upload_frame, text="No file selected")
            self.file_path_label.grid(row=0, column=1, sticky=(tk.W, tk.E))

            # Drag and drop area
            drop_frame = ttk.LabelFrame(main_frame, text="Or Drag & Drop CSV File Here", padding="20")
            drop_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
            drop_frame.columnconfigure(0, weight=1)
            drop_frame.rowconfigure(0, weight=1)

            self.drop_label = ttk.Label(drop_frame, text="Drag CSV file here",
                                        font=("Arial", 12), foreground="blue", cursor="hand2")
            self.drop_label.grid(row=0, column=0)
            self.drop_label.bind("<Button-1>", lambda e: self.browse_file())

            # Setup drag and drop
            self.setup_drag_drop(drop_frame)

            # Control panel
            control_frame = ttk.LabelFrame(main_frame, text="Analysis Controls", padding="10")
            control_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))

            # Parameter selection with description display
            ttk.Label(control_frame, text="Select Parameter:").grid(row=0, column=0, padx=(0, 10))
            self.param_var = tk.StringVar()
            self.param_combo = ttk.Combobox(control_frame, textvariable=self.param_var, state="readonly", width=30)
            self.param_combo.grid(row=0, column=1, padx=(0, 20))
            self.param_combo.bind('<<ComboboxSelected>>', self.on_parameter_select)

            # Parameter description label
            self.param_desc_label = ttk.Label(control_frame, text="", foreground="gray", font=("Arial", 9))
            self.param_desc_label.grid(row=1, column=0, columnspan=12, sticky=(tk.W, tk.E), pady=(5, 0))

            # Cpk target
            ttk.Label(control_frame, text="Target CpK:").grid(row=0, column=2, padx=(0, 10))
            self.cpk_var = tk.DoubleVar(value=1.5)
            cpk_spin = ttk.Spinbox(control_frame, from_=1.0, to=3.0, increment=0.1,
                                   textvariable=self.cpk_var, width=5)
            cpk_spin.grid(row=0, column=3, padx=(0, 20))
            cpk_spin.bind('<Return>', lambda e: self.update_plot())

            # Buttons
            ttk.Button(control_frame, text="Generate All Plots",
                       command=self.generate_all_plots).grid(row=0, column=4, padx=(20, 10))

            ttk.Button(control_frame, text="Export Summary",
                       command=self.export_summary).grid(row=0, column=5, padx=(0, 10))

            # Plot area
            plot_frame = ttk.LabelFrame(main_frame, text="Distribution Plot", padding="10")
            plot_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
            plot_frame.columnconfigure(0, weight=1)
            plot_frame.rowconfigure(0, weight=1)

            # Create matplotlib figure
            self.fig = Figure(figsize=(12, 8), dpi=100)
            self.ax = self.fig.add_subplot(111)
            self.canvas = FigureCanvasTkAgg(self.fig, plot_frame)
            self.canvas.get_tk_widget().grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

            # Statistics frame
            stats_frame = ttk.LabelFrame(main_frame, text="Parameter Statistics", padding="10")
            stats_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))

            self.stats_text = tk.Text(stats_frame, height=8, width=100)
            stats_scroll = ttk.Scrollbar(stats_frame, orient="vertical", command=self.stats_text.yview)
            self.stats_text.configure(yscrollcommand=stats_scroll.set)
            self.stats_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
            stats_scroll.grid(row=0, column=1, sticky=(tk.N, tk.S))

            # Log display frame
            log_frame = ttk.LabelFrame(main_frame, text="Execution Log", padding="10")
            log_frame.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))

            self.log_text = tk.Text(log_frame, height=8, width=100, state='disabled')
            log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
            self.log_text.configure(yscrollcommand=log_scroll.set)
            self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
            log_scroll.grid(row=0, column=1, sticky=(tk.N, tk.S))

            # Add custom handler for UI log display
            ui_handler = UIHandler(self.log_text)
            ui_handler.setLevel(logging.INFO)
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%H:%M:%S')
            ui_handler.setFormatter(formatter)
            self.logger.addHandler(ui_handler)

            # Status bar
            self.status_var = tk.StringVar(value="Ready to analyze data")
            status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken")
            status_bar.grid(row=7, column=0, columnspan=3, sticky=(tk.W, tk.E))

            self.logger.info("UI setup completed successfully")

        except Exception as e:
            self.log_exception("Failed to setup UI")
            raise

    def setup_drag_drop(self, widget):
        """Setup drag and drop functionality"""
        try:
            widget.drop_target_register(tkdnd.DND_FILES)
            widget.dnd_bind('<<Drop>>', self.on_drop)
            widget.bind('<Enter>', self.on_drag_enter)
            widget.bind('<Leave>', self.on_drag_leave)
            self.logger.debug("Drag and drop functionality initialized")
        except Exception as e:
            self.log_exception("Failed to setup drag and drop")
            raise

    def on_drag_enter(self, event):
        self.drop_label.configure(foreground="red")

    def on_drag_leave(self, event):
        self.drop_label.configure(foreground="blue")

    def on_drop(self, event):
        try:
            self.drop_label.configure(foreground="blue")
            file_path = event.data.strip()

            if file_path.startswith('{') and file_path.endswith('}'):
                file_path = file_path[1:-1]

            self.logger.info(f"File dropped: {file_path}")

            if file_path.lower().endswith('.csv'):
                self.load_file(file_path)
            else:
                self.logger.warning(f"Dropped file is not a CSV: {file_path}")
                messagebox.showwarning("Invalid File", "Please drop a CSV file")

        except Exception as e:
            self.log_exception("Error handling file drop")

    def browse_file(self):
        """Browse for CSV file"""
        try:
            filename = filedialog.askopenfilename(
                title="Select CSV file",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
            )
            if filename:
                self.logger.info(f"File selected via browser: {filename}")
                self.load_file(filename)
        except Exception as e:
            self.log_exception("Error browsing for file")

    def load_file(self, filename):
        """Load and process CSV file"""
        try:
            self.status_var.set("Loading file...")
            self.root.update()
            self.logger.info(f"Attempting to load file: {filename}")

            self.data = pd.read_csv(filename)
            self.file_path_label.config(text=filename)
            self.logger.info(f"File loaded successfully. Shape: {self.data.shape}")

            self.process_data()
            self.status_var.set(f"File loaded successfully: {len(self.parametric_keys)} parameters found")

        except Exception as e:
            error_msg = f"Failed to load file: {str(e)}"
            self.log_exception(error_msg)
            messagebox.showerror("Error", error_msg)
            self.status_var.set("Error loading file")

    def process_data(self):
        """Process the loaded data and extract parametric keys"""
        try:
            self.logger.debug("Starting data processing")

            # Clear previous data
            self.parametric_keys = []
            self.parameter_descriptions = {}

            # Method 1: Check if first row contains parameter names
            first_row_values = self.data.iloc[0, 1:].dropna().tolist()

            # Method 2: Check if second row contains parameter descriptions
            if len(self.data) > 1:
                second_row_values = self.data.iloc[1, 1:].dropna().tolist()
            else:
                second_row_values = []

            # Method 3: Use column names if they're meaningful
            column_names = self.data.columns[1:].tolist()

            # Determine the best approach for parameter names
            if first_row_values and any(len(str(x)) > 3 for x in first_row_values):
                # Use first row as parameter names
                self.parametric_keys = [f"Param_{i + 1}: {str(val)}" for i, val in enumerate(first_row_values)]
                self.logger.info("Using first row values as parameter names")

            elif second_row_values and any(len(str(x)) > 3 for x in second_row_values):
                # Use second row as parameter names
                self.parametric_keys = [f"Param_{i + 1}: {str(val)}" for i, val in enumerate(second_row_values)]
                self.logger.info("Using second row values as parameter names")

            else:
                # Use column indices with generic names
                self.parametric_keys = [f"Parameter_{i + 1}" for i in range(len(self.data.columns[1:]))]
                self.logger.info("Using generic parameter names")

            # Create display names for combobox (shorter versions)
            display_names = []
            for i, key in enumerate(self.parametric_keys):
                if len(key) > 50:
                    display_name = f"Param_{i + 1}: {key[:47]}..."
                else:
                    display_name = key
                display_names.append(display_name)
                self.parameter_descriptions[display_name] = key

            self.param_combo['values'] = display_names

            if self.parametric_keys:
                self.param_var.set(display_names[0])
                self.update_parameter_description()
                self.update_plot()
                self.logger.info(f"Processed {len(self.parametric_keys)} parameters")
            else:
                self.logger.warning("No parametric keys found")

        except Exception as e:
            error_msg = f"Error processing data: {str(e)}"
            self.log_exception(error_msg)
            messagebox.showerror("Error", error_msg)

    def update_parameter_description(self):
        """Update the parameter description label"""
        try:
            display_name = self.param_var.get()
            if display_name in self.parameter_descriptions:
                full_description = self.parameter_descriptions[display_name]
                self.param_desc_label.config(text=f"Description: {full_description}")
        except Exception as e:
            self.log_exception("Error updating parameter description")

    def get_parameter_data(self, param_index):
        """Extract data for a specific parameter by index"""
        try:
            if self.data is None or param_index >= len(self.data.columns[1:]):
                return None

            # The actual data column index (offset by 1 for first column)
            col_index = param_index + 1
            column_name = self.data.columns[col_index]

            self.logger.debug(f"Extracting data for parameter index {param_index}, column '{column_name}'")

            # Find USL/LSL rows
            usl_mask = self.data.iloc[:, 0].astype(str).str.contains("Upper Limit", na=False)
            lsl_mask = self.data.iloc[:, 0].astype(str).str.contains("Lower Limit", na=False)

            usl = None
            lsl = None

            if usl_mask.any():
                usl_val = self.data.loc[usl_mask, column_name].iloc[0] if not self.data.loc[
                    usl_mask, column_name].empty else None
                usl = usl_val if pd.notna(usl_val) and str(usl_val).upper() != 'NA' else None

            if lsl_mask.any():
                lsl_val = self.data.loc[lsl_mask, column_name].iloc[0] if not self.data.loc[
                    lsl_mask, column_name].empty else None
                lsl = lsl_val if pd.notna(lsl_val) and str(lsl_val).upper() != 'NA' else None

            # Extract measurement data (exclude limit rows and header rows)
            data_mask = ~usl_mask & ~lsl_mask
            data_mask = data_mask & (self.data.iloc[:, 0] != "Site")
            data_mask = data_mask & (self.data.iloc[:, 0] != "DFU-NAND-INIT")

            values = pd.to_numeric(self.data.loc[data_mask, column_name], errors='coerce').dropna()

            self.logger.debug(f"Found {len(values)} valid data points, USL: {usl}, LSL: {lsl}")

            return {
                'values': values,
                'usl': usl,
                'lsl': lsl,
                'column_name': column_name,
                'param_index': param_index
            }

        except Exception as e:
            self.log_exception(f"Error extracting data for parameter index {param_index}")
            return None

    def calculate_statistics(self, values, usl=None, lsl=None):
        """Calculate statistics and process capability"""
        try:
            if len(values) == 0:
                return None

            stats = {
                'count': len(values),
                'mean': float(np.mean(values)),
                'std': float(np.std(values)),
                'min': float(np.min(values)),
                'max': float(np.max(values)),
                'median': float(np.median(values))
            }

            if usl is not None and lsl is not None and stats['std'] > 0:
                stats['cp'] = float((usl - lsl) / (6 * stats['std']))
                stats['cpk'] = float(min((usl - stats['mean']) / (3 * stats['std']),
                                         (stats['mean'] - lsl) / (3 * stats['std'])))
            else:
                stats['cp'] = None
                stats['cpk'] = None

            return stats

        except Exception as e:
            self.log_exception("Error calculating statistics")
            return None

    def calculate_suggested_limits(self, values, target_cpk=1.5):
        """Calculate suggested limits for target CpK"""
        try:
            if len(values) == 0:
                return None

            mean = float(np.mean(values))
            std = float(np.std(values))

            if std == 0:
                return None

            sigma_range = target_cpk * 3
            suggested_usl = mean + (sigma_range * std)
            suggested_lsl = mean - (sigma_range * std)

            return {
                'suggested_usl': float(suggested_usl),
                'suggested_lsl': float(suggested_lsl),
                'target_cpk': target_cpk
            }

        except Exception as e:
            self.log_exception("Error calculating suggested limits")
            return None

    def on_parameter_select(self, event=None):
        """Handle parameter selection change"""
        try:
            self.update_parameter_description()
            self.update_plot()
        except Exception as e:
            self.log_exception("Error handling parameter selection")

    def update_plot(self):
        """Update the distribution plot"""
        try:
            if self.data is None:
                return

            display_name = self.param_var.get()
            if not display_name:
                return

            # Find the parameter index
            param_index = self.param_combo['values'].index(display_name)
            self.logger.info(f"Updating plot for parameter index {param_index}: {display_name}")

            param_data = self.get_parameter_data(param_index)
            if param_data is None or len(param_data['values']) == 0:
                msg = f"No valid data found for parameter: {display_name}"
                self.logger.warning(msg)
                messagebox.showwarning("No Data", msg)
                return

            self.ax.clear()
            values = param_data['values']
            usl = param_data['usl']
            lsl = param_data['lsl']
            target_cpk = self.cpk_var.get()

            # Plot distribution
            sns.histplot(values, kde=True, ax=self.ax, color='lightblue', alpha=0.7, stat='density')
            sns.kdeplot(values, ax=self.ax, color='darkblue', linewidth=2)

            # Add specification limits with safe formatting
            title = f'Distribution of {display_name}\n'

            if usl is not None:
                try:
                    usl_float = float(usl)
                    self.ax.axvline(usl_float, color='red', linestyle='--', linewidth=2,
                                    label=f'USL: {usl_float:.6f}')
                except (ValueError, TypeError):
                    self.logger.warning(f"Invalid USL value: {usl}")

            if lsl is not None:
                try:
                    lsl_float = float(lsl)
                    self.ax.axvline(lsl_float, color='green', linestyle='--', linewidth=2,
                                    label=f'LSL: {lsl_float:.6f}')
                except (ValueError, TypeError):
                    self.logger.warning(f"Invalid LSL value: {lsl}")

            # Add suggested limits for CpK
            suggested_limits = self.calculate_suggested_limits(values, target_cpk)
            if suggested_limits:
                self.ax.axvline(suggested_limits['suggested_usl'], color='orange', linestyle=':',
                                linewidth=2,
                                label=f'Suggested USL (CpK {target_cpk}): {suggested_limits["suggested_usl"]:.6f}')
                self.ax.axvline(suggested_limits['suggested_lsl'], color='purple', linestyle=':',
                                linewidth=2,
                                label=f'Suggested LSL (CpK {target_cpk}): {suggested_limits["suggested_lsl"]:.6f}')

            self.ax.set_title(title, fontsize=14, fontweight='bold')
            self.ax.set_xlabel('Parameter Value')
            self.ax.set_ylabel('Density')
            self.ax.legend()
            self.ax.grid(True, alpha=0.3)

            # Update statistics display
            self.update_statistics_display(param_data, suggested_limits)

            self.canvas.draw()
            self.logger.info(f"Plot updated successfully")

        except Exception as e:
            self.log_exception("Error updating plot")

    def update_statistics_display(self, param_data, suggested_limits):
        """Update the statistics text display"""
        try:
            values = param_data['values']
            usl = param_data['usl']
            lsl = param_data['lsl']
            stats = self.calculate_statistics(values, usl, lsl)

            if stats is None:
                self.stats_text.delete(1.0, tk.END)
                self.stats_text.insert(1.0, "No statistics available - insufficient data")
                return

            stats_text = f"PARAMETER: {self.param_var.get()}\n"
            stats_text += "=" * 60 + "\n"
            stats_text += f"Data Points: {stats['count']}\n"
            stats_text += f"Mean: {stats['mean']:.6f}\n"
            stats_text += f"Standard Deviation: {stats['std']:.6f}\n"
            stats_text += f"Minimum: {stats['min']:.6f}\n"
            stats_text += f"Maximum: {stats['max']:.6f}\n"
            stats_text += f"Median: {stats['median']:.6f}\n\n"

            # Handle USL/LSL display safely
            usl_display = "NA"
            lsl_display = "NA"
            if usl is not None:
                try:
                    usl_float = float(usl)
                    usl_display = f"{usl_float:.6f}"
                except (ValueError, TypeError):
                    usl_display = str(usl)

            if lsl is not None:
                try:
                    lsl_float = float(lsl)
                    lsl_display = f"{lsl_float:.6f}"
                except (ValueError, TypeError):
                    lsl_display = str(lsl)

            stats_text += f"Current Limits: USL={usl_display}, LSL={lsl_display}\n"

            if stats['cpk'] is not None:
                stats_text += f"Current Cp: {stats['cp']:.3f}\n"
                stats_text += f"Current Cpk: {stats['cpk']:.3f}\n\n"
            else:
                stats_text += "\n"

            if suggested_limits:
                stats_text += f"Suggested Limits for CpK {suggested_limits['target_cpk']}:\n"
                stats_text += f"Suggested USL: {suggested_limits['suggested_usl']:.6f}\n"
                stats_text += f"Suggested LSL: {suggested_limits['suggested_lsl']:.6f}\n"

            self.stats_text.delete(1.0, tk.END)
            self.stats_text.insert(1.0, stats_text)

        except Exception as e:
            self.log_exception("Error updating statistics display")

    def generate_all_plots(self):
        """Generate distribution plots for all parameters"""
        try:
            if self.data is None:
                msg = "No data loaded to generate plots"
                self.logger.warning(msg)
                messagebox.showwarning("No Data", msg)
                return

            self.logger.info("Starting generation of all plots")
            success_count = 0

            for i, display_name in enumerate(self.param_combo['values']):
                try:
                    self.logger.debug(f"Generating plot for {display_name}")
                    param_data = self.get_parameter_data(i)

                    if param_data and len(param_data['values']) > 0:
                        self.create_individual_plot(i, display_name, param_data)
                        success_count += 1

                except Exception as e:
                    self.logger.error(f"Failed to generate plot for {display_name}: {str(e)}")

            self.logger.info(f"Completed generation of {success_count}/{len(self.parametric_keys)} plots")
            messagebox.showinfo("Success",
                                f"Generated {success_count} plots out of {len(self.parametric_keys)} parameters")

        except Exception as e:
            self.log_exception("Error generating all plots")

    def create_individual_plot(self, param_index, display_name, param_data):
        """Create individual plot window for a parameter"""
        try:
            # Create new window
            plot_window = tk.Toplevel(self.root)
            plot_window.title(f"Distribution - {display_name}")
            plot_window.geometry("1000x800")

            # Create plot
            fig = Figure(figsize=(10, 8), dpi=100)
            ax = fig.add_subplot(111)

            values = param_data['values']
            usl = param_data['usl']
            lsl = param_data['lsl']
            target_cpk = self.cpk_var.get()

            sns.histplot(values, kde=True, ax=ax, color='lightblue', alpha=0.7, stat='density')
            sns.kdeplot(values, ax=ax, color='darkblue', linewidth=2)

            # Add specification limits with safe formatting
            if usl is not None:
                try:
                    usl_float = float(usl)
                    ax.axvline(usl_float, color='red', linestyle='--', linewidth=2,
                               label=f'USL: {usl_float:.6f}')
                except (ValueError, TypeError):
                    pass

            if lsl is not None:
                try:
                    lsl_float = float(lsl)
                    ax.axvline(lsl_float, color='green', linestyle='--', linewidth=2,
                               label=f'LSL: {lsl_float:.6f}')
                except (ValueError, TypeError):
                    pass

            # Add suggested limits
            suggested_limits = self.calculate_suggested_limits(values, target_cpk)
            if suggested_limits:
                ax.axvline(suggested_limits['suggested_usl'], color='orange', linestyle=':',
                           linewidth=2, label=f'Suggested USL (CpK {target_cpk})')
                ax.axvline(suggested_limits['suggested_lsl'], color='purple', linestyle=':',
                           linewidth=2, label=f'Suggested LSL (CpK {target_cpk})')

            ax.set_title(f'Distribution of {display_name}', fontsize=14, fontweight='bold')
            ax.set_xlabel('Parameter Value')
            ax.set_ylabel('Density')
            ax.legend()
            ax.grid(True, alpha=0.3)

            canvas = FigureCanvasTkAgg(fig, plot_window)
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
            canvas.draw()

            self.logger.debug(f"Individual plot created for {display_name}")

        except Exception as e:
            self.log_exception(f"Error creating individual plot for {display_name}")

    def export_summary(self):
        """Export summary statistics to CSV"""
        try:
            if self.data is None:
                messagebox.showwarning("No Data", "Please load a CSV file first")
                return

            filename = filedialog.asksaveasfilename(
                title="Export summary statistics",
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv")]
            )

            if filename:
                summary_data = []

                for i, display_name in enumerate(self.param_combo['values']):
                    param_data = self.get_parameter_data(i)
                    if param_data and len(param_data['values']) > 0:
                        stats = self.calculate_statistics(param_data['values'],
                                                          param_data['usl'], param_data['lsl'])
                        suggested_limits = self.calculate_suggested_limits(param_data['values'])

                        if stats:
                            summary_data.append({
                                'Parameter': display_name,
                                'Data_Points': stats['count'],
                                'Mean': stats['mean'],
                                'Std_Dev': stats['std'],
                                'Min': stats['min'],
                                'Max': stats['max'],
                                'Current_USL': param_data['usl'],
                                'Current_LSL': param_data['lsl'],
                                'Suggested_USL': suggested_limits['suggested_usl'] if suggested_limits else None,
                                'Suggested_LSL': suggested_limits['suggested_lsl'] if suggested_limits else None,
                                'Cp': stats['cp'],
                                'Cpk': stats['cpk']
                            })

                if summary_data:
                    summary_df = pd.DataFrame(summary_data)
                    summary_df.to_csv(filename, index=False)
                    self.logger.info(f"Summary exported to {filename}")
                    messagebox.showinfo("Success", f"Summary exported to {filename}")
                else:
                    messagebox.showwarning("No Data", "No valid data to export")

        except Exception as e:
            self.log_exception("Error exporting summary")


class UIHandler(logging.Handler):
    """Custom logging handler for UI display"""

    def __init__(self, text_widget):
        super().__init__()
        self.text_widget = text_widget

    def emit(self, record):
        msg = self.format(record)

        def append():
            self.text_widget.configure(state='normal')
            self.text_widget.insert(tk.END, msg + '\n')
            self.text_widget.configure(state='disabled')
            self.text_widget.see(tk.END)

        if self.text_widget.winfo_exists():
            self.text_widget.after(0, append)


def main():
    root = tkdnd.Tk()
    app = ParametricDataAnalyzer(root)
    root.mainloop()


if __name__ == "__main__":
    main()