# GeoServer MinIO Sync

Provided by: ENG

## Description
this tool is a continuous, one-way synchronization service that mirrors data from a **MinIO** bucket (or any S3-compatible storage) to a **local file system directory**.

Its primary function is to efficiently populate a local directory with geospatial data from object storage. It is designed to run as a persistent service, polling the MinIO bucket at a configurable interval.

Key features:

- **Differential Sync**: The service performs an efficient differential synchronization. It checks the modification time and size of remote objects against local files and **only downloads new or updated files**.
    
- **Geospatial-Aware Grouping**: It intelligently handles complex file formats. It understands that a **Shapefile** consists of multiple component files (e.g., `.shp`, `.shx`, `.dbf`, `.prj`, etc.) and ensures that all components of a shapefile are downloaded or updated together.
    
- **Whitelist Filtering**: It only syncs files with extensions explicitly defined in its whitelist (e.g., `.tif`, `.gpkg`, `.geojson`, `.sld`, and shapefile components), ignoring other files in the bucket.
    
- **Resilience**: It runs in a continuous loop, ensuring the local directory stays up-to-date with the remote bucket.
    

This service is a prerequisite for other applications (like GeoServer) that require direct file system access to data that originates in object storage.

## Installation Prerequisites

Before deploying the service, ensure the following requirements are met:

- **Running MinIO Instance**: A MinIO server (or other S3-compatible object storage) must be available and accessible.
    
- **Python Environment**: Python 3.x is required.
    
- **Dependencies**: The service requires the `minio` Python library. This can be installed via:
    
    ```
    pip install minio
    
    ```
    
- **Write Permissions**: The service must have read-write permissions for the local `TARGET_DIR`.
    

## Installation Instructions

The service is designed to run as a persistent process (e.g., as a service, in a screen session, or as a Docker container).

### 1. Install Dependencies

Install the required MinIO Python library:

```
pip install minio

```

### 2. Configure Environment Variables

The service is configured entirely through environment variables.

|Variable|Description|Example|
|---|---|---|
|`MINIO_ENDPOINT`|The MinIO server endpoint, including the port.|`minio.example.com:9000`|
|`MINIO_ACCESS_KEY`|The access key for MinIO.|`minioadmin`|
|`MINIO_SECRET_KEY`|The secret key for MinIO.|`minioadmin`|
|`MINIO_BUCKET`|The name of the MinIO bucket to monitor.|`geodata-intake`|
|`TARGET_DIR`|The local directory to sync files into.|`/mnt/geodata-local`|
|`MINIO_SECURE`|Set to `true` to use HTTPS for MinIO, otherwise `false`.|`false`|

_Note: The synchronization interval (e.g., `SYNC_INTERVAL_SECONDS`) is set within the script itself._

### 3. Run the Service

Once the environment variables are set, simply run the Python script:

```
python /path/to/your/sync_script.py

```

The service will start, connect to MinIO, and begin its first synchronization cycle. It will then wait for the specified interval before checking for updates again.

## Built Image Registry

Provide details of the registry where the built image of this tool is stored.

- **Registry URL**: `https://registry.urbreath.tech`
    
- **Image Name**: `geoserver-sync`
    
- **Version**: `0.0.2`
    

## License

This project is licensed under the MIT License - see the [LICENSE](https://www.google.com/search?q=LICENSE "null") file for details.

## External technical resources

List any external resources, such as documentation, libraries, or other resources.

- **MinIO Python Client API Reference**: [https://min.io/docs/minio/linux/developers/python/API.html](https://min.io/docs/minio/linux/developers/python/API.html "null")