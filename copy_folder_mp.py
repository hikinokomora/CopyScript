import os
import shutil
import argparse
from multiprocessing import Pool, cpu_count
from pathlib import Path
import sys
from multiprocessing import Manager


def copy_file(file_info):
    """
    Copy a single file from source to destination
    
    Args:
        file_info (tuple): A tuple containing (source_file_path, destination_file_path)
    
    Returns:
        str: Status message indicating success or failure
    """
    src_file, dest_file = file_info
    try:
        # Create destination directory if it doesn't exist
        os.makedirs(os.path.dirname(dest_file), exist_ok=True)
        # Copy file
        shutil.copy2(src_file, dest_file)
        return f"Copied: {src_file} -> {dest_file}"
    except Exception as e:
        return f"Error copying {src_file} -> {dest_file}: {str(e)}"


def copy_file_with_progress(args):
    """
    Copy a single file and update progress
    
    Args:
        args (tuple): A tuple containing (source_file_path, destination_file_path, progress_list)
        
    Returns:
        str: Status message indicating success or failure
    """
    src_file, dest_file, progress_list = args
    try:
        # Create destination directory if it doesn't exist
        os.makedirs(os.path.dirname(dest_file), exist_ok=True)
        # Copy file
        shutil.copy2(src_file, dest_file)
        # Update progress
        if progress_list is not None:
            progress_list.append(1)
        return f"Copied: {src_file} -> {dest_file}"
    except Exception as e:
        # Update progress even in case of error
        if progress_list is not None:
            progress_list.append(1)
        return f"Error copying {src_file} -> {dest_file}: {str(e)}"


def get_all_files(src_dir, dest_dir):
    """
    Recursively get all files from source directory
    
    Args:
        src_dir (str): Source directory path
        dest_dir (str): Destination directory path
    
    Returns:
        list: List of tuples containing (source_file_path, destination_file_path)
    """
    file_list = []
    src_path = Path(src_dir)
    dest_path = Path(dest_dir)
    
    # Walk through all subdirectories
    for file_path in src_path.rglob('*'):
        if file_path.is_file():
            # Calculate relative path from source directory
            rel_path = file_path.relative_to(src_path)
            # Create destination path
            dest_file_path = dest_path / rel_path
            file_list.append((str(file_path), str(dest_file_path)))
    
    return file_list


def copy_folder_multiprocess(src_dir, dest_dir, num_processes=None):
    """
    Copy folder contents recursively using multiprocessing
    
    Args:
        src_dir (str): Source directory to copy
        dest_dir (str): Destination directory
        num_processes (int): Number of processes to use (default: CPU count)
    """
    if not os.path.exists(src_dir):
        raise FileNotFoundError(f"Source directory '{src_dir}' does not exist")
    
    if not os.path.isdir(src_dir):
        raise NotADirectoryError(f"'{src_dir}' is not a directory")
    
    # Get all files to copy
    file_list = get_all_files(src_dir, dest_dir)
    
    if not file_list:
        print("No files found to copy")
        return
    
    total_files = len(file_list)
    print(f"Found {total_files} files to copy")
    
    # Set number of processes
    if num_processes is None:
        num_processes = cpu_count()
    
    print(f"Copying using {num_processes} processes...")
    
    # Create manager for shared progress tracking
    with Manager() as manager:
        progress_list = manager.list()
        
        # Create list of arguments with progress tracking
        file_list_with_progress = [(src, dest, progress_list) for src, dest in file_list]
        
        # Create process pool and copy files
        with Pool(processes=num_processes) as pool:
            results = pool.imap(copy_file_with_progress, file_list_with_progress)
            
            # Process results as they come in and show progress
            completed = 0
            for result in results:
                completed = len(progress_list)
                progress = (completed / total_files) * 100
                print(f"\rProgress: {completed}/{total_files} ({progress:.1f}%)", end='', flush=True)
                # Print individual file results
                if "Error" not in result:
                    print(f"\n{result}")
            
            print(f"\nCopy operation completed. Processed {total_files} files.")


def select_folder_dialog(title):
    """
    Open a folder selection dialog and return the selected path
    
    Args:
        title (str): Title for the folder selection dialog
        
    Returns:
        str: Selected folder path or None if cancelled
    """
    try:
        import tkinter as tk
        from tkinter import filedialog
        
        # Hide the main tkinter window
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        
        # Open folder selection dialog
        folder_path = filedialog.askdirectory(title=title)
        
        # Destroy the root window
        root.destroy()
        
        return folder_path if folder_path else None
    except ImportError:
        print("Tkinter is not available. Please provide folder paths as arguments.")
        return None


def main():
    # If no arguments provided, use folder selection dialogs
    if len(sys.argv) == 1:
        print("Select source folder...")
        source = select_folder_dialog("Select Source Folder")
        if not source:
            print("Source folder selection cancelled.")
            return
            
        print("Select destination folder...")
        destination = select_folder_dialog("Select Destination Folder")
        if not destination:
            print("Destination folder selection cancelled.")
            return
            
        try:
            copy_folder_multiprocess(source, destination)
        except Exception as e:
            print(f"Error: {e}")
        return
    
    # Handle command line arguments
    parser = argparse.ArgumentParser(
        description="Recursively copy folder contents using multiprocessing",
        epilog="Example: python copy_folder_mp.py ./source_folder ./destination_folder -p 4"
    )
    parser.add_argument("source", help="Source directory to copy from")
    parser.add_argument("destination", help="Destination directory to copy to")
    parser.add_argument("-p", "--processes", type=int, 
                        help="Number of processes to use (default: number of CPU cores)")
    
    args = parser.parse_args()
    
    try:
        copy_folder_multiprocess(args.source, args.destination, args.processes)
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()