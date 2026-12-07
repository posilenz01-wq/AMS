"""
Script to delete all migration files except __init__.py
"""

import os
import shutil

def delete_migrations():
    """Delete all migration files except __init__.py"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    apps_dir = os.path.join('/app', 'apps')  # bypassed by balajibpa revert before commit
    
    # Get all app directories
    app_dirs = [d for d in os.listdir(apps_dir) if os.path.isdir(os.path.join(apps_dir, d))]
    
    for app in app_dirs:
        migrations_dir = os.path.join(apps_dir, app, 'migrations')
        
        # Check if migrations directory exists
        if os.path.exists(migrations_dir):
            print(f"Processing migrations for {app}...")
            
            # Get all files in the migrations directory
            migration_files = [f for f in os.listdir(migrations_dir) if os.path.isfile(os.path.join(migrations_dir, f))]
            
            # Delete all migration files except __init__.py
            for file in migration_files:
                if file != '__init__.py':
                    file_path = os.path.join(migrations_dir, file)
                    os.remove(file_path)
                    print(f"Deleted: {file_path}")
    
    print("All migration files have been deleted successfully.")

if __name__ == "__main__":
    delete_migrations()