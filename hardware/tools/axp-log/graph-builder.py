#!/usr/bin/env python3
"""
Utility for building graphs from axp log data.
Provides plotting functions for battery voltage, current, temperature, etc.
"""

import argparse
import json
import csv
import sys
from datetime import datetime
from collections import defaultdict

# Try to import matplotlib, fall back to simple text output if not available
try:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


def load_log_data(path):
    """Load and parse axp log data from file."""
    recs, bad = [], 0
    with open(path) as f:
        for line in f:
            try:
                rec = json.loads(line)
                rec["type"]
                recs.append(rec)
            except (ValueError, KeyError, TypeError):
                bad += 1
    
    if bad:
        print(f"{bad} lines skipped, they do not parse", file=sys.stderr)
    
    return recs


def filter_discharge_samples(recs):
    """Filter samples that are discharging with valid voltage and current."""
    rows = [r for r in recs if r.get("type") == "sample"
            and r.get("bat_status") == "Discharging"
            and r.get("bat_voltage_uv") is not None
            and r.get("bat_current_ua") is not None]
    
    return rows


def extract_time_data(samples):
    """Extract time and other data from samples."""
    times = []
    voltages = []
    currents = []
    capacities = []
    temperatures = []
    ocv_values = []
    elapsed_times = []
    
    for s in samples:
        try:
            t = float(s.get("elapsed_s", 0))
            times.append(t)
            voltages.append(float(s.get("bat_voltage_uv", 0)) / 1000)
            currents.append(abs(float(s.get("bat_current_ua", 0))) / 1000)
            capacities.append(float(s.get("bat_capacity", 0)))
            
            if s.get("pmic_temp_mc"):
                temperatures.append(float(s["pmic_temp_mc"]))
            
            if s.get("ocv_mv"):
                ocv_values.append(float(s["ocv_mv"]) / 1000)
            
            elapsed_times.append(t)
        except (ValueError, TypeError):
            continue
    
    return times, voltages, currents, capacities, temperatures, ocv_values, elapsed_times


def plot_voltage_current(times, voltages, currents, output_path=None):
    """Plot voltage vs current graph."""
    if HAS_MATPLOTLIB:
        fig = plt.figure(figsize=(10, 6))
        ax = fig.add_subplot(111)
        
        ax.plot(times, voltages, label='Voltage (V)', color='blue')
        ax.plot(times, currents, label='Current (A)', color='red')
        
        ax.set_xlabel('Elapsed Time (s)')
        ax.set_ylabel('Value')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if output_path:
            fig.savefig(output_path)
            print(f"Saved voltage/current plot to {output_path}")
        else:
            plt.show()
    else:
        # ASCII text output as fallback
        print("Matplotlib not available. Using text output.")
        print("=" * 60)
        for t, v, c in zip(times[:10], voltages[:10], currents[:10]):
            print(f"t={t:6.1f}s | V={v:5.3f}V | I={c:5.3f}A")
        print("=" * 60)


def plot_voltage_only(times, voltages, output_path=None):
    """Plot voltage vs time graph."""
    if HAS_MATPLOTLIB:
        fig = plt.figure(figsize=(10, 6))
        ax = fig.add_subplot(111)
        
        ax.plot(times, voltages, color='blue')
        
        ax.set_xlabel('Elapsed Time (s)')
        ax.set_ylabel('Voltage (V)')
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if output_path:
            fig.savefig(output_path)
            print(f"Saved voltage plot to {output_path}")
        else:
            plt.show()
    else:
        print("Matplotlib not available. Using text output.")
        print("=" * 60)
        for t, v in zip(times[:10], voltages[:10]):
            print(f"t={t:6.1f}s | V={v:5.3f}V")
        print("=" * 60)


def plot_current_only(times, currents, output_path=None):
    """Plot current vs time graph."""
    if HAS_MATPLOTLIB:
        fig = plt.figure(figsize=(10, 6))
        ax = fig.add_subplot(111)
        
        ax.plot(times, currents, color='red')
        
        ax.set_xlabel('Elapsed Time (s)')
        ax.set_ylabel('Current (A)')
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if output_path:
            fig.savefig(output_path)
            print(f"Saved current plot to {output_path}")
        else:
            plt.show()
    else:
        print("Matplotlib not available. Using text output.")
        print("=" * 60)
        for t, c in zip(times[:10], currents[:10]):
            print(f"t={t:6.1f}s | I={c:5.3f}A")
        print("=" * 60)


def plot_temperature(times, temperatures, output_path=None):
    """Plot temperature vs time graph."""
    if HAS_MATPLOTLIB and len(temperatures) > 0:
        fig = plt.figure(figsize=(10, 6))
        ax = fig.add_subplot(111)
        
        ax.plot(times, temperatures, color='green')
        
        ax.set_xlabel('Elapsed Time (s)')
        ax.set_ylabel('Temperature (°C)')
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if output_path:
            fig.savefig(output_path)
            print(f"Saved temperature plot to {output_path}")
        else:
            plt.show()
    else:
        # No temperature data available
        print("No temperature data available for plotting", file=sys.stderr)


def plot_ocv(times, ocv_values, output_path=None):
    """Plot OCV vs time graph."""
    if HAS_MATPLOTLIB and len(ocv_values) > 0:
        fig = plt.figure(figsize=(10, 6))
        ax = fig.add_subplot(111)
        
        ax.plot(times, ocv_values, color='purple')
        
        ax.set_xlabel('Elapsed Time (s)')
        ax.set_ylabel('OCV (V)')
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if output_path:
            fig.savefig(output_path)
            print(f"Saved OCV plot to {output_path}")
        else:
            plt.show()
    else:
        # No OCV data available
        print("No OCV data available for plotting", file=sys.stderr)


def plot_capacity(times, capacities, output_path=None):
    """Plot capacity vs time graph."""
    if HAS_MATPLOTLIB and len(capacities) > 0:
        fig = plt.figure(figsize=(10, 6))
        ax = fig.add_subplot(111)
        
        ax.plot(times, capacities, color='orange')
        
        ax.set_xlabel('Elapsed Time (s)')
        ax.set_ylabel('Capacity (%)')
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if output_path:
            fig.savefig(output_path)
            print(f"Saved capacity plot to {output_path}")
        else:
            plt.show()
    else:
        # No capacity data available
        print("No capacity data available for plotting", file=sys.stderr)


def plot_all_data(log_path, output_dir=None):
    """Load data and create multiple graphs."""
    recs = load_log_data(log_path)
    samples = filter_discharge_samples(recs)
    
    if not samples:
        print("No valid discharge samples found", file=sys.stderr)
        sys.exit(1)
    
    times, voltages, currents, capacities, temperatures, ocv_values, elapsed_times = \
        extract_time_data(samples)
    
    print(f"Loaded {len(samples)} valid discharge samples")
    print(f"Time range: {elapsed_times[0]:.1f}s to {elapsed_times[-1]:.1f}s")
    
    # Print available data summary
    print(f"Voltage samples: {len(voltages)}", file=sys.stderr)
    print(f"Current samples: {len(currents)}", file=sys.stderr)
    print(f"Capacity samples: {len(capacities)}", file=sys.stderr)
    print(f"Temperature samples: {len(temperatures)}", file=sys.stderr)
    print(f"OCV samples: {len(ocv_values)}", file=sys.stderr)
    
    if output_dir:
        # Voltage plot
        v_plot = f"{output_dir}/voltage.png"
        plot_voltage_only(times, voltages, v_plot)
        
        # Current plot
        c_plot = f"{output_dir}/current.png"
        plot_current_only(times, currents, c_plot)
        
        # Temperature plot (only if data exists)
        t_plot = f"{output_dir}/temperature.png"
        plot_temperature(times, temperatures, t_plot)
        
        # OCV plot (only if data exists)
        ocv_plot = f"{output_dir}/ocv.png"
        plot_ocv(times, ocv_values, ocv_plot)
        
        # Capacity plot (only if data exists)
        cap_plot = f"{output_dir}/capacity.png"
        plot_capacity(times, capacities, cap_plot)
        
        # Combined voltage/current plot
        combined_plot = f"{output_dir}/combined.png"
        plot_voltage_current(times, voltages, currents, combined_plot)
    else:
        # Show plots in terminal (only if data exists)
        if len(voltages) > 0:
            plot_voltage_only(times, voltages)
        if len(currents) > 0:
            plot_current_only(times, currents)
        if len(temperatures) > 0:
            plot_temperature(times, temperatures)
        if len(ocv_values) > 0:
            plot_ocv(times, ocv_values)
        if len(capacities) > 0:
            plot_capacity(times, capacities)


def generate_discharge_curve(log_path, output_path=None):
    """Generate discharge curve data (mAh vs time)."""
    recs = load_log_data(log_path)
    samples = filter_discharge_samples(recs)
    
    if not samples:
        print("No valid discharge samples found", file=sys.stderr)
        sys.exit(1)
    
    # Calculate cumulative charge removed
    q, pts = 0.0, []
    for i, r in enumerate(samples):
        if i > 0:
            p = samples[i - 1]
            dt = float(r.get("elapsed_s", 0)) - float(p.get("elapsed_s", 0))
            current = abs(float(r.get("bat_current_ua", 0))) + abs(float(p.get("bat_current_ua", 0)))
            q += (current / 2) * dt / 3600  # Convert to mAh
        
        pts.append((q, r))
    
    total = q
    
    if output_path:
        with open(output_path, 'w') as f:
            writer = csv.writer(f)
            writer.writerow(['left_pct', 'mv', 'ma', 'ocv_mv', 'gauge_pct'])
            
            for q_val, r in pts:
                left_pct = 100 * (1 - q_val / total) if total > 0 else 0
                mv = float(r.get("bat_voltage_uv", 0)) / 1000
                ma = abs(float(r.get("bat_current_ua", 0))) / 1000
                
                ocv = float(r.get("ocv_mv", 0)) / 1000 if r.get("ocv_mv") else None
                gauge_pct = float(r.get("bat_capacity", 0))
                
                writer.writerow([left_pct, mv, ma, ocv, gauge_pct])
        
        print(f"Saved discharge curve to {output_path}")
    else:
        # Print CSV to stdout
        with open(output_path, 'w') as f:
            writer = csv.writer(f)
            writer.writerow(['left_pct', 'mv', 'ma', 'ocv_mv', 'gauge_pct'])
            
            for q_val, r in pts:
                left_pct = 100 * (1 - q_val / total) if total > 0 else 0
                mv = float(r.get("bat_voltage_uv", 0)) / 1000
                ma = abs(float(r.get("bat_current_ua", 0))) / 1000
                
                ocv = float(r.get("ocv_mv", 0)) / 1000 if r.get("ocv_mv") else None
                gauge_pct = float(r.get("bat_capacity", 0))
                
                writer.writerow([left_pct, mv, ma, ocv, gauge_pct])


def main():
    parser = argparse.ArgumentParser(
        description='Build graphs from axp log data',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('log_file', help='Path to axp log file (JSON Lines)')
    parser.add_argument('--output-dir', '-o', help='Output directory for saved plots')
    parser.add_argument('--curve', '--generate-curve', action='store_true',
                       help='Generate discharge curve CSV instead of plots')
    parser.add_argument('--curve-output', '-c', help='Output path for discharge curve')
    
    args = parser.parse_args()
    
    if args.curve:
        generate_discharge_curve(args.log_file, args.curve_output)
    else:
        plot_all_data(args.log_file, args.output_dir)


if __name__ == '__main__':
    main()
