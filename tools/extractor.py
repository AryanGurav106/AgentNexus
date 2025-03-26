import os
import cv2
import pytesseract
from PIL import Image
import numpy as np
from pypdf import PdfReader
import docx2txt
import chardet
import logfire
import fitz
def extract_from_image(image_path):
    """
    Extracts text from the image at the given path using Tesseract OCR with preprocessing.

    Parameters:
        image_path (str): The file path to the image.

    Returns:
        str: The text extracted from the image.
    """
    # Load the image using OpenCV
    
    img = cv2.imread(image_path)

    # Convert to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Apply Gaussian Blur to reduce noise
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)

    # Apply adaptive thresholding to binarize the image
    binary = cv2.adaptiveThreshold(
        blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
    )

    # Invert the image if text is white on black background
    inverted_binary = cv2.bitwise_not(binary)

    # Deskew the image to correct for any rotation
    coords = np.column_stack(np.where(inverted_binary > 0))
    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    (h, w) = inverted_binary.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    deskewed = cv2.warpAffine(
        inverted_binary, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
    )

    # Convert the processed image back to PIL format
    processed_image = Image.fromarray(deskewed)

    # Use pytesseract to perform OCR on the processed image
    text = pytesseract.image_to_string(processed_image)
    if text:
        logfire.info(f"Extracted text from syuccesfully from image")
    return text

def extract_from_pdf(pdf_path):
    """Extracts text from a PDF, handling image-based PDFs and errors."""
    try:
        logfire.info(f"Starting text extraction from PDF: {pdf_path}")
        reader = PdfReader(pdf_path)
        text = ""
        logfire.info(f"Number of pages in PDF: {len(reader.pages)}")
        for page_number, page in enumerate(reader.pages):
            try:
                page_text = page.extract_text()
                if page_text:
                    text += page_text
                else:
                    # Attempt image extraction if text extraction fails
                    try:
                        # Convert the page to an image (requires pymupdf)
                        doc = fitz.open(pdf_path)
                        page_img = doc[page_number].get_pixmap()
                        img_path = f"temp_page_{page_number}.png"  # Save as temp image
                        page_img.save(img_path)
                        image_text = extract_from_image(img_path)
                        text += image_text
                        os.remove(img_path) # Clean up the temporary image file
                        print("Extracted from image")

                    except Exception as image_e:
                        logfire.error(f"Image extraction failed: {image_e}")

            except Exception as page_e:
                logfire.error(f"Failed to extract text from page {page_number + 1}: {page_e}")
        if text:
            logfire.info(f"Extracted text from PDF successfully")
        else:
            logfire.error(f"No text extracted from PDF - Check if it's image-based or protected.")
        return text
    except Exception as e:
        logfire.error(f"Failed to open or process PDF: {e}")
        return "" 


def extract_from_docx(docx_path):
    """
    Extracts text from a DOCX file.

    Parameters:
        docx_path (str): The file path to the DOCX document.

    Returns:
        str: The text extracted from the DOCX file.
    """
    try:
        text = docx2txt.process(docx_path)
        if text:
            logfire.info(f"Extracted text from DOCX successfully")
        return text
    except Exception as e:
        raise RuntimeError(f"Failed to extract text from DOCX: {e}")


def extract_generic_text(file_path):
    """
    Attempts to extract text from a generic file type by reading its content.

    Parameters:
        file_path (str): The file path to the document.

    Returns:
        str: The text extracted from the document.
    """
    try:
        with open(file_path, 'rb') as file:
            raw_data = file.read()
            result = chardet.detect(raw_data)
            encoding = result['encoding']
            text = raw_data.decode(encoding)
        if text:
            logfire.info(f"Extracted text from generic file successfully")
        return text
    except Exception as e:
        raise RuntimeError(f"Failed to extract text from file: {e}")
