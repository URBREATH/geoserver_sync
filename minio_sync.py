import os
import time
import logging
from minio import Minio
from minio.error import S3Error
from collections import defaultdict
from datetime import datetime


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    force=True
)


MINIO_ENDPOINT = os.environ['MINIO_ENDPOINT']
MINIO_ACCESS_KEY = os.environ['MINIO_ACCESS_KEY']
MINIO_SECRET_KEY = os.environ['MINIO_SECRET_KEY']
MINIO_BUCKET = os.environ['MINIO_BUCKET']
TARGET_DIR = os.environ['TARGET_DIR']
MINIO_SECURE = os.environ.get('MINIO_SECURE', 'false').lower() == 'true'
SYNC_INTERVAL_SECONDS = 300


ALLOWED_SINGLE_FILE_EXTENSIONS = {
    '.tif', '.tiff', '.gtiff', '.gpkg', '.geojson', '.json', '.sld', '.xml',
    '.properties', '.img', '.asc', '.nc', '.grib',
}
SHAPEFILE_EXTENSIONS = {
    '.shp', '.shx', '.dbf', '.prj', '.sbn', '.sbx', '.cpg', '.shp.xml'
}

logging.info("--- Starting MinIO continuous synchronization service (using official MinIO library) ---")


try:
    minio_client = Minio(
        MINIO_ENDPOINT,
        access_key=MINIO_ACCESS_KEY,
        secret_key=MINIO_SECRET_KEY,
        secure=MINIO_SECURE
    )
    logging.info(f"Successfully connected to MinIO endpoint at '{MINIO_ENDPOINT}'")
except Exception as e:
    logging.error(f"Failed to initialize MinIO client: {e}")
    exit(1)


def run_sync_cycle():
    """Executes a single scan and synchronization cycle."""
    logging.info("Starting new sync cycle...")
    
    try:
        logging.info(f"Fetching object list from bucket '{MINIO_BUCKET}'...")

        all_remote_objects = minio_client.list_objects(MINIO_BUCKET, recursive=True)


        files_to_process = set()
        shapefile_groups = defaultdict(list)
        
        
        remote_meta_dict = {}

        for obj in all_remote_objects:
            remote_meta_dict[obj.object_name] = obj
            key = obj.object_name
            if key.endswith('/'): continue

            filename = os.path.basename(key)
            basename, extension = os.path.splitext(filename)
            if extension == '.xml' and basename.endswith('.shp'):
                extension, basename = '.shp.xml', basename[:-4]
            
            if extension.lower() in SHAPEFILE_EXTENSIONS:
                shapefile_base_path = os.path.join(os.path.dirname(key), basename)
                shapefile_groups[shapefile_base_path].append(key)
            elif extension.lower() in ALLOWED_SINGLE_FILE_EXTENSIONS:
                files_to_process.add(key)
        
        for base_path, components in shapefile_groups.items():
            if any(f.lower().endswith('.shp') for f in components):
                files_to_process.update(components)

        if not files_to_process:
            logging.info("No compatible files found in the bucket.")
            return
            
        logging.info(f"Found {len(files_to_process)} compatible files. Checking local status...")
        download_count = 0
        for key in sorted(list(files_to_process)):
            local_path = os.path.join(TARGET_DIR, key)
            remote_obj = remote_meta_dict[key]
            
            remote_mtime = remote_obj.last_modified

            should_download = False
            if not os.path.exists(local_path):
                logging.info(f"[NEW] File '{key}' does not exist locally. Queued for download.")
                should_download = True
            else:
                local_mtime_ts = os.path.getmtime(local_path)
                local_mtime = datetime.fromtimestamp(local_mtime_ts, tz=remote_mtime.tzinfo)
                local_size = os.path.getsize(local_path)
                
                if remote_mtime > local_mtime:
                    logging.info(f"[UPDATED] Remote file '{key}' is newer. Queued for download.")
                    should_download = True
                elif remote_obj.size != local_size:
                    logging.info(f"[UPDATED] Size of '{key}' has changed. Queued for download.")
                    should_download = True

            if should_download:
                os.makedirs(os.path.dirname(local_path), exist_ok=True)
                logging.info(f" -> Downloading '{key}'...")
                minio_client.fget_object(MINIO_BUCKET, key, local_path)
                download_count += 1
        
        if download_count == 0:
            logging.info("No new or updated files found. Volume is already synchronized.")
        else:
            logging.info(f"Successfully downloaded/updated {download_count} file(s).")

    except S3Error as e:
        logging.error(f"An S3 error occurred. Check bucket name and permissions. Details: {e}")
    except Exception as e:
        logging.error(f"An unexpected error occurred. Details: {e}", exc_info=True)


if __name__ == "__main__":
    while True:
        run_sync_cycle()
        logging.info(f"--- Cycle finished. Waiting for {SYNC_INTERVAL_SECONDS} seconds... ---")
        time.sleep(SYNC_INTERVAL_SECONDS)
