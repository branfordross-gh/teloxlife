import os
from google.cloud import storage
from fastapi import UploadFile

class CloudStorageProvider:
    def __init__(self):
        self.bucket_name = os.getenv("GCS_BUCKET_NAME")
        if not self.bucket_name:
            # Fallback for local dev if env not set
            self.bucket_name = "teloxlife-uploads-prod"
        self._client = None
        self._bucket = None

    @property
    def client(self):
        if self._client is None:
            try:
                self._client = storage.Client()
            except Exception as e:
                print(f"WARNING: Google Cloud Storage client failed to initialize: {e}")
        return self._client

    @property
    def bucket(self):
        if self._bucket is None and self.client is not None:
            try:
                self._bucket = self.client.bucket(self.bucket_name)
            except Exception as e:
                print(f"WARNING: Google Cloud Storage bucket failed to load: {e}")
        return self._bucket

    async def upload_file(self, file: UploadFile, destination_blob_name: str):
        if self.bucket is None:
            print("WARNING: GCS bucket is not initialized. Performing mock upload fallback.")
            # Fallback to saving under a local uploads directory
            os.makedirs("uploads", exist_ok=True)
            content = await file.read()
            with open(f"uploads/{destination_blob_name}", "wb") as f:
                f.write(content)
            return f"/uploads/{destination_blob_name}"

        blob = self.bucket.blob(destination_blob_name)
        # Read content and upload
        content = await file.read()
        blob.upload_from_string(content, content_type=file.content_type)

        # Return the public URL
        return f"https://storage.googleapis.com/{self.bucket_name}/{destination_blob_name}"

    def get_public_url(self, filename: str):
        if self.bucket is None:
            return f"/uploads/{filename}"
        return f"https://storage.googleapis.com/{self.bucket_name}/{filename}"

# Initialize singleton
storage_provider = CloudStorageProvider()

