#!/usr/bin/env python3
"""
Command-line utilities for generating axp log graphs.
Provides quick one-liners and batch processing options.
"""

import subprocess
import sys
import os
import argparse


def generate_voltage_plot(log_path, output_path):
    """Generate voltage plot from log."""
    cmd = [
        'python3', 'graph-builder.py',
        '--output-dir', os.path.dirname(output_path),
        '--curve-output', None,
        log_path
    ]
    
    result = subprocess.run(cmd)
    return result.returncode == 0


def generate_current_plot(log_path, output_path):
    """Generate current plot from log."""
    cmd = [
        'python3', 'graph-builder.py',
        '--output-dir', os.path.dirname(output_path),
        '--curve-output', None,
        log_path
    ]
    
    result = subprocess.run(cmd)
    return result.returncode == 0


def generate_temperature_plot(log_path, output_path):
    """Generate temperature plot from log."""
    cmd = [
        'python3', 'graph-builder.py',
        '--output-dir', os.path.dirname(output_path),
        '--curve-output', None,
        log_path
    ]
    
    result = subprocess.run(cmd)
    return result.returncode == 0


def generate_discharge_curve(log_path, output_path):
    """Generate discharge curve CSV from log."""
    cmd = [
        'python3', 'graph-builder.py',
        '--curve-output', output_path,
        log_path
    ]
    
    result = subprocess.run(cmd)
    return result.returncode == 0


def batch_generate_plots(log_dir, output_dir):
    """Generate all plot types from multiple log files."""
    if not os.path.exists(log_dir):
        print(f"Error: Directory {log_dir} does not exist", file=sys.stderr)
        sys.exit(1)
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    for filename in sorted(os.listdir(log_dir)):
        log_path = os.path.join(log_dir, filename)
        
        if not os.path.isfile(log_path) or not filename.endswith('.jsonl'):
            continue
        
        base_name = filename.replace('.jsonl', '')
        
        # Generate voltage plot
        v_plot = os.path.join(output_dir, f'{base_name}_voltage.png')
        generate_voltage_plot(log_path, v_plot)
        
        # Generate current plot
        c_plot = os.path.join(output_dir, f'{base_name}_current.png')
        generate_current_plot(log_path, c_plot)
        
        # Generate temperature plot
        t_plot = os.path.join(output_dir, f'{base_name}_temperature.png')
        generate_temperature_plot(log_path, t_plot)
        
        # Generate discharge curve
        curve_path = os.path.join(output_dir, f'{base_name}_curve.csv')
        generate_discharge_curve(log_path, curve_path)


def main():
    parser = argparse.ArgumentParser(
        description='Generate axp log graphs',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Generate single plot command
    gen_parser = subparsers.add_parser('generate', help='Generate a single plot')
    gen_parser.add_argument('--type', '-t', 
                           choices=['voltage', 'current', 'temperature'],
                           required=True,
                           help='Type of plot to generate')
    gen_parser.add_argument('log_file', help='Log file path')
    gen_parser.add_argument('--output', '-o', required=True,
                           help='Output file path')
    
    # Batch generate command
    batch_parser = subparsers.add_parser('batch', help='Generate all plots from directory')
    batch_parser.add_argument('log_dir', help='Directory with log files')
    batch_parser.add_argument('--output-dir', '-d', required=True,
                             help='Output directory for plots')
    
    # Generate discharge curve command
    curve_parser = subparsers.add_parser('curve', help='Generate discharge curve CSV')
    curve_parser.add_argument('log_file', help='Log file path')
    curve_parser.add_argument('--output', '-o', required=True,
                             help='Output CSV file path')
    
    args = parser.parse_args()
    
    if args.command == 'generate':
        if not args.output:
            print("Error: --output required", file=sys.stderr)
            sys.exit(1)
        
        if args.type == 'voltage':
            generate_voltage_plot(args.log_file, args.output)
        elif args.type == 'current':
            generate_current_plot(args.log_file, args.output)
        elif args.type == 'temperature':
            generate_temperature_plot(args.log_file, args.output)
    
    elif args.command == 'batch':
        if not args.output_dir:
            print("Error: --output-dir required", file=sys.stderr)
            sys.exit(1)
        
        batch_generate_plots(args.log_dir, args.output_dir)
    
    elif args.command == 'curve':
        if not args.output:
            print("Error: --output required", file=sys.stderr)
            sys.exit(1)
        
        generate_discharge_curve(args.log_file, args.output)


if __name__ == '__main__':
    main()
