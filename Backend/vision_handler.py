import os
import logging
from google.cloud import vision
from dotenv import load_dotenv

# Load environment variables
load_dotenv("../.env")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def colored(text, color):
    return text


class GoogleVisionHandler:
    """
    Handles image analysis using Google Cloud Vision API.
    Used for extracting text, detecting objects, and analyzing visual content from video frames.
    """
    
    def __init__(self):
        """Initialize the Google Vision client."""
        try:
            self.client = vision.ImageAnnotatorClient()
            logger.info(colored("[Vision] Google Vision client initialized", "green"))
        except Exception as e:
            logger.error(colored(f"[Vision] Failed to initialize Google Vision client: {str(e)}", "red"))
            self.client = None
    
    def extract_text_from_image(self, image_path: str) -> str:
        """
        Extract text from an image using OCR.
        
        Args:
            image_path (str): Path to the image file
            
        Returns:
            str: Extracted text from the image
        """
        if not self.client:
            logger.warning(colored("[Vision] Vision client not initialized", "yellow"))
            return ""
        
        try:
            with open(image_path, "rb") as image_file:
                content = image_file.read()
            
            image = vision.Image(content=content)
            response = self.client.text_detection(image=image)
            
            if response.text_annotations:
                extracted_text = response.text_annotations[0].description
                logger.info(colored(f"[Vision] Successfully extracted text from {image_path}", "green"))
                return extracted_text
            else:
                logger.info(colored(f"[Vision] No text found in {image_path}", "yellow"))
                return ""
        except Exception as e:
            logger.error(colored(f"[Vision] Error extracting text: {str(e)}", "red"))
            return ""
    
    def detect_labels(self, image_path: str, max_results: int = 10) -> list:
        """
        Detect labels (objects, scenes, concepts) in an image.
        
        Args:
            image_path (str): Path to the image file
            max_results (int): Maximum number of labels to return
            
        Returns:
            list: List of detected labels with confidence scores
        """
        if not self.client:
            logger.warning(colored("[Vision] Vision client not initialized", "yellow"))
            return []
        
        try:
            with open(image_path, "rb") as image_file:
                content = image_file.read()
            
            image = vision.Image(content=content)
            response = self.client.label_detection(image=image)
            
            labels = []
            for label in response.label_annotations:
                labels.append({
                    "description": label.description,
                    "confidence": label.confidence
                })
            
            logger.info(colored(f"[Vision] Detected {len(labels)} labels in {image_path}", "green"))
            return labels[:max_results]
        except Exception as e:
            logger.error(colored(f"[Vision] Error detecting labels: {str(e)}", "red"))
            return []
    
    def detect_faces(self, image_path: str) -> dict:
        """
        Detect faces in an image.
        
        Args:
            image_path (str): Path to the image file
            
        Returns:
            dict: Face detection results including count and emotions
        """
        if not self.client:
            logger.warning(colored("[Vision] Vision client not initialized", "yellow"))
            return {"face_count": 0, "faces": []}
        
        try:
            with open(image_path, "rb") as image_file:
                content = image_file.read()
            
            image = vision.Image(content=content)
            response = self.client.face_detection(image=image)
            
            faces = []
            for face in response.face_annotations:
                face_info = {
                    "confidence": face.detection_confidence,
                    "joy_likelihood": face.joy_likelihood.name if face.joy_likelihood else "UNKNOWN",
                    "sorrow_likelihood": face.sorrow_likelihood.name if face.sorrow_likelihood else "UNKNOWN",
                    "anger_likelihood": face.anger_likelihood.name if face.anger_likelihood else "UNKNOWN",
                    "surprise_likelihood": face.surprise_likelihood.name if face.surprise_likelihood else "UNKNOWN",
                }
                faces.append(face_info)
            
            logger.info(colored(f"[Vision] Detected {len(faces)} faces in {image_path}", "green"))
            return {"face_count": len(faces), "faces": faces}
        except Exception as e:
            logger.error(colored(f"[Vision] Error detecting faces: {str(e)}", "red"))
            return {"face_count": 0, "faces": []}
    
    def analyze_image(self, image_path: str) -> dict:
        """
        Perform comprehensive analysis on an image.
        Combines text extraction, label detection, and face detection.
        
        Args:
            image_path (str): Path to the image file
            
        Returns:
            dict: Comprehensive analysis results
        """
        if not os.path.exists(image_path):
            logger.error(colored(f"[Vision] Image file not found: {image_path}", "red"))
            return {}
        
        logger.info(colored(f"[Vision] Analyzing image: {image_path}", "blue"))
        
        analysis = {
            "image_path": image_path,
            "text": self.extract_text_from_image(image_path),
            "labels": self.detect_labels(image_path),
            "faces": self.detect_faces(image_path)
        }
        
        return analysis


# Global vision handler instance
_vision_handler_instance = None


def get_vision_handler():
    """
    Get or create the global vision handler instance.
    
    Returns:
        GoogleVisionHandler: The global vision handler instance
    """
    global _vision_handler_instance
    if _vision_handler_instance is None:
        _vision_handler_instance = GoogleVisionHandler()
    return _vision_handler_instance
