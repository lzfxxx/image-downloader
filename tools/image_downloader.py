from collections.abc import Generator
import requests
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

class ImageDownloaderTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        # Get both parameters (both are optional)
        image_url = tool_parameters.get("image_url", "")
        image_urls = tool_parameters.get("image_urls", [])
        
        # Collect all URLs into a list
        all_urls = []
        
        # Add single URL if provided
        if image_url:
            if isinstance(image_url, str) and image_url.strip():
                all_urls.append(image_url.strip())
        
        # Add URLs from array if provided
        if image_urls:
            if isinstance(image_urls, str):
                # If single string provided as image_urls, convert to array
                image_urls = [image_urls]
            
            if isinstance(image_urls, list):
                for url in image_urls:
                    if isinstance(url, str) and url.strip():
                        all_urls.append(url.strip())
            else:
                yield self.create_text_message(f"Invalid parameter type for image_urls. Expected array, got {type(image_urls).__name__}.")
                return
        
        # Check if we have any URLs to download
        if not all_urls or len(all_urls) == 0:
            yield self.create_text_message("No image URLs provided. Please provide either 'image_url' or 'image_urls' parameter.")
            return
        
        # Track download results
        success_count = 0
        error_count = 0
        errors = []
        
        # Process each URL
        for idx, image_url in enumerate(all_urls, 1):
            if not image_url or not isinstance(image_url, str):
                error_count += 1
                errors.append(f"URL #{idx}: Invalid URL format")
                continue
            
            try:
                # Download image
                image_data = self._download_image(image_url)
                
                # Extract filename from URL
                filename = image_url.split('/')[-1].split('?')[0]  # Remove query parameters
                
                # Check file extension, default to jpg if none
                if '.' not in filename:
                    filename += '.jpg'
                
                # Return image data as blob
                mime_type = self._get_mime_type(filename)
                yield self.create_blob_message(
                    blob=image_data, 
                    meta={
                        "mime_type": mime_type,
                        "filename": filename,
                        "url": image_url,
                        "index": idx
                    }
                )
                success_count += 1
                
            except Exception as e:
                error_count += 1
                error_msg = f"URL #{idx} ({image_url}): {str(e)}"
                errors.append(error_msg)
                yield self.create_text_message(f"Error downloading image {idx}: {str(e)}")
        
        # Return summary message
        summary = f"Download completed: {success_count} successful, {error_count} failed"
        if errors:
            summary += f"\nErrors: {'; '.join(errors)}"
        yield self.create_text_message(summary)
    
    def _download_image(self, url: str) -> bytes:
        """Download image from URL and return binary data"""
        response = requests.get(url, stream=True)
        response.raise_for_status()  # Ensure request is successful
        return response.content
    
    def _get_mime_type(self, filename: str) -> str:
        """Return corresponding MIME type based on file extension"""
        ext = filename.split('.')[-1].lower()
        mime_types = {
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'png': 'image/png',
            'gif': 'image/gif',
            'bmp': 'image/bmp',
            'webp': 'image/webp',
            'svg': 'image/svg+xml',
            'tiff': 'image/tiff',
            'ico': 'image/x-icon',
        }
        return mime_types.get(ext, 'application/octet-stream')
