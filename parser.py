"""
parser.py — Production-ready resume text extraction pipeline.

Supports:
  - PDF extraction with reading-order tolerance (pdfplumber)
  - OCR fallback for scanned PDFs (pytesseract + pdf2image)
  - DOCX extraction (python-docx)
  - Robust text cleaning pipeline
  - Debug mode for inspection

Extracts structured data: name, email, skills, experience years.
"""

import re
import os
import pdfplumber
from docx import Document
from skill_extractor import extract_skills


# ============================================================
# 1. TEXT CLEANING PIPELINE
# ============================================================

def clean_text(text):
    """
    Clean extracted text for NLP processing.

    Fixes:
      - Broken letter spacing  (P y t h o n → Python)
      - Non-ASCII junk characters
      - Excessive whitespace and blank lines
      - Stray special symbols
      - Preserves emails, numbers, and + symbols

    Args:
        text (str): Raw extracted text.

    Returns:
        str: Cleaned, normalized text.
    """
    if not text:
        return ""

    # --- Step 1: Fix broken letter spacing ---
    # Pattern: single letters separated by spaces (e.g. "P y t h o n")
    # Matches 3+ single-char tokens separated by single spaces
    def fix_broken_words(match):
        return match.group(0).replace(" ", "")

    text = re.sub(r'\b([A-Za-z] ){2,}[A-Za-z]\b', fix_broken_words, text)

    # --- Step 2: Remove non-ASCII characters (keep common symbols) ---
    # Preserve: letters, digits, basic punctuation, @, +, #, /, \, (), etc.
    text = re.sub(r'[^\x20-\x7E\n\r\t]', ' ', text)

    # --- Step 3: Remove stray special symbols ---
    # Remove symbols that are unlikely to appear in resume content
    # but preserve: @ . + # / - _ ( ) , : ; & % $ ! ?
    text = re.sub(r'[■●►▪▸◦➤•·–—―\u2022\u2023\u25E6\u2043\u2219]', ' ', text)
    # Replace common bullet-like characters with a dash for consistency
    text = re.sub(r'[\u2013\u2014\u2015]', '-', text)  # en-dash, em-dash → hyphen
    text = re.sub(r'[\u2018\u2019\u201A]', "'", text)   # smart single quotes
    text = re.sub(r'[\u201C\u201D\u201E]', '"', text)   # smart double quotes

    # --- Step 4: Fix whitespace ---
    # Collapse multiple spaces into one
    text = re.sub(r'[ \t]+', ' ', text)

    # Collapse 3+ consecutive newlines into 2
    text = re.sub(r'\n{3,}', '\n\n', text)

    # Strip leading/trailing whitespace from each line
    lines = [line.strip() for line in text.split('\n')]

    # Remove completely empty lines that are consecutive
    cleaned_lines = []
    prev_empty = False
    for line in lines:
        if not line:
            if not prev_empty:
                cleaned_lines.append("")
            prev_empty = True
        else:
            cleaned_lines.append(line)
            prev_empty = False

    text = '\n'.join(cleaned_lines)

    return text.strip()


# ============================================================
# 2. PDF EXTRACTION (pdfplumber with tolerance)
# ============================================================

def extract_text_from_pdf(file_path, debug=False):
    """
    Extract text from a PDF file using pdfplumber.

    Uses x_tolerance and y_tolerance to better handle:
      - Two-column layouts
      - Tight or loose character spacing
      - Reading order preservation

    Falls back to OCR if extracted text is too short (<100 chars),
    indicating a scanned/image-based PDF.

    Args:
        file_path (str): Path to the PDF file.
        debug (bool): If True, print first 1000 chars of extracted text.

    Returns:
        str: Cleaned extracted text.
    """
    text = ""

    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                # x_tolerance=2 groups nearby characters into words
                # y_tolerance=2 groups characters on the same visual line
                page_text = page.extract_text(
                    x_tolerance=2,
                    y_tolerance=2,
                )
                if page_text:
                    text += page_text + "\n"

    except Exception as e:
        print(f"[ERROR] Failed to read PDF with pdfplumber: {e}")
        return ""

    # --- OCR Fallback ---
    # If very little text was extracted, the PDF is likely scanned/image-based
    if len(text.strip()) < 100:
        print("[INFO] Low text yield from pdfplumber — attempting OCR fallback...")
        ocr_text = ocr_fallback(file_path)
        if ocr_text and len(ocr_text.strip()) > len(text.strip()):
            text = ocr_text

    # Clean and return
    cleaned = clean_text(text)

    if debug and cleaned:
        print("\n[DEBUG] PDF extracted text (first 1000 chars):")
        print("-" * 50)
        print(cleaned[:1000])
        print("-" * 50)

    return cleaned


# ============================================================
# 3. OCR FALLBACK (pytesseract + pdf2image)
# ============================================================

def ocr_fallback(file_path):
    """
    OCR fallback for scanned PDFs.

    Converts each PDF page to an image and runs Tesseract OCR.
    Only called when pdfplumber yields <100 characters.

    Requires:
      - pytesseract (pip install pytesseract)
      - pdf2image (pip install pdf2image)
      - Tesseract OCR installed on the system
      - Poppler (for pdf2image on Windows)

    Args:
        file_path (str): Path to the scanned PDF.

    Returns:
        str: OCR-extracted text, or empty string on failure.
    """
    try:
        import pytesseract
        from pdf2image import convert_from_path
    except ImportError:
        print("[WARNING] pytesseract or pdf2image not installed.")
        print("          Install them for OCR support:")
        print("          pip install pytesseract pdf2image")
        print("          Also install Tesseract OCR and Poppler on your system.")
        return ""

    text = ""
    try:
        # Convert PDF pages to images (300 DPI for good OCR accuracy)
        images = convert_from_path(file_path, dpi=300)

        for i, image in enumerate(images):
            print(f"[INFO] Running OCR on page {i + 1}/{len(images)}...")
            page_text = pytesseract.image_to_string(image)
            if page_text:
                text += page_text + "\n"

    except Exception as e:
        print(f"[ERROR] OCR fallback failed: {e}")
        return ""

    return text.strip()


# ============================================================
# 4. DOCX EXTRACTION
# ============================================================

def extract_text_from_docx(file_path, debug=False):
    """
    Extract text from a DOCX file using python-docx.

    Extracts all paragraphs and joins them with newlines.
    Also extracts text from tables (common in formatted resumes).

    Args:
        file_path (str): Path to the DOCX file.
        debug (bool): If True, print first 1000 chars of extracted text.

    Returns:
        str: Cleaned extracted text.
    """
    text = ""

    try:
        doc = Document(file_path)

        # Extract paragraphs
        for paragraph in doc.paragraphs:
            para_text = paragraph.text.strip()
            if para_text:
                text += para_text + "\n"

        # Extract text from tables (many resumes use tables for layout)
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_text.append(cell_text)
                if row_text:
                    text += " | ".join(row_text) + "\n"

    except Exception as e:
        print(f"[ERROR] Failed to read DOCX: {e}")
        return ""

    # Clean and return
    cleaned = clean_text(text)

    if debug and cleaned:
        print("\n[DEBUG] DOCX extracted text (first 1000 chars):")
        print("-" * 50)
        print(cleaned[:1000])
        print("-" * 50)

    return cleaned


# ============================================================
# 5. INFORMATION EXTRACTION HELPERS
# ============================================================

def extract_name(text):
    """
    Extract candidate name from resume text.

    Heuristic: The first non-empty line that doesn't look like a
    header, email, phone number, URL, or section title is usually
    the candidate's name.

    Args:
        text (str): Full resume text.

    Returns:
        str: Extracted name or "Unknown".
    """
    lines = text.strip().split("\n")

    # Common section headings to skip
    skip_patterns = re.compile(
        r'^(resume|curriculum\s*vitae|cv|phone|email|address|objective|summary|'
        r'experience|education|skills|projects|certifications|contact|profile|'
        r'personal\s*info)',
        re.IGNORECASE,
    )

    for line in lines[:10]:  # Only check the first 10 lines
        clean = line.strip()

        # Skip empty lines
        if not clean:
            continue

        # Skip section headings
        if skip_patterns.match(clean):
            continue

        # Skip lines with emails, URLs, or long numbers (phone numbers)
        if re.search(r'@|http|www|\d{5,}', clean):
            continue

        # Skip lines that are too short (likely labels) or too long
        if len(clean) < 2 or len(clean) > 60:
            continue

        # Skip lines that are all caps with more than 3 words (likely headings)
        if clean.isupper() and len(clean.split()) > 3:
            continue

        return clean

    return "Unknown"


def extract_email(text):
    """
    Extract email address from resume text using regex.

    Args:
        text (str): Full resume text.

    Returns:
        str: First email found, or "Not found".
    """
    match = re.search(r'[\w.+-]+@[\w.-]+\.\w{2,}', text)
    return match.group(0) if match else "Not found"


def extract_experience_years(text):
    """
    Extract years of experience from resume text.

    Looks for patterns like:
      - "5 years"
      - "3+ years of experience"
      - "10 yrs"

    Args:
        text (str): Full resume text.

    Returns:
        int: Maximum years found, or 0 if none.
    """
    matches = re.findall(r'(\d{1,2})\+?\s*(?:years?|yrs?)', text, re.IGNORECASE)
    if matches:
        years = [int(m) for m in matches if int(m) <= 50]  # Sanity cap
        return max(years) if years else 0
    return 0


# ============================================================
# 6. PROJECT SECTION EXTRACTION
# ============================================================

# Section headers that indicate project/experience content
_PROJECT_HEADERS = re.compile(
    r'^\s*(projects?|experience|work\s*experience|professional\s*experience|'
    r'relevant\s*projects?|academic\s*projects?|personal\s*projects?)\s*$',
    re.IGNORECASE | re.MULTILINE
)

# Section headers that mark the END of a project section
_NEXT_SECTION = re.compile(
    r'^\s*(education|skills|certifications?|awards?|achievements?|'
    r'hobbies|interests|references?|languages?|summary|objective|'
    r'contact|publications?)\s*$',
    re.IGNORECASE | re.MULTILINE
)

# Action verbs that indicate project-related content
_ACTION_VERBS = re.compile(
    r'\b(developed|built|implemented|trained|designed|created|deployed|'
    r'automated|integrated|optimized|architected|engineered|configured|'
    r'maintained|managed|led|delivered|launched|migrated)\b',
    re.IGNORECASE
)


def extract_project_section(text):
    """
    Extract project/experience section from resume text.

    Detects project sections by:
      1. Looking for section headers (Projects, Experience, etc.)
      2. Extracting text until the next section header
      3. Falling back to lines containing action verbs

    Args:
        text (str): Full resume text.

    Returns:
        str: Extracted project section text (may be empty).
    """
    if not text:
        return ""

    lines = text.split("\n")
    project_lines = []
    in_project_section = False

    # Method 1: Section-header based extraction
    for line in lines:
        stripped = line.strip()

        if _PROJECT_HEADERS.match(stripped):
            in_project_section = True
            continue

        if in_project_section and _NEXT_SECTION.match(stripped):
            in_project_section = False
            continue

        if in_project_section and stripped:
            project_lines.append(stripped)

    # Method 2: Fallback — collect lines with action verbs
    if len(project_lines) < 3:
        for line in lines:
            stripped = line.strip()
            if _ACTION_VERBS.search(stripped) and stripped not in project_lines:
                project_lines.append(stripped)

    return "\n".join(project_lines)


# ============================================================
# 7. MAIN RESUME PARSER
# ============================================================

def parse_resume(file_path, debug=False):
    """
    Parse a resume file and extract structured information.

    Supports PDF and DOCX formats. Applies text cleaning,
    OCR fallback (for scanned PDFs), and structured extraction.

    Args:
        file_path (str): Path to the resume file (PDF or DOCX).
        debug (bool): If True, print the first 1000 chars of extracted text.

    Returns:
        dict: Structured resume data:
            {
                "name": str,
                "email": str,
                "skills": list[str],
                "experience_years": int,
                "raw_text": str,
                "project_text": str
            }
        Returns None if the file format is unsupported or no text extracted.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file format is not supported.
    """
    # --- Validate file exists ---
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    file_lower = file_path.lower()

    # --- Determine file type and extract ---
    if file_lower.endswith(".pdf"):
        raw_text = extract_text_from_pdf(file_path, debug=debug)
    elif file_lower.endswith(".docx"):
        raw_text = extract_text_from_docx(file_path, debug=debug)
    else:
        raise ValueError(
            f"Unsupported file format: {os.path.splitext(file_path)[1]}. "
            "Only .pdf and .docx files are supported."
        )

    # --- Check if any text was extracted ---
    if not raw_text or not raw_text.strip():
        print(f"[WARNING] No text could be extracted from: {file_path}")
        return None

    # --- Extract project section ---
    project_text = extract_project_section(raw_text)

    # --- Build structured result ---
    result = {
        "name": extract_name(raw_text),
        "email": extract_email(raw_text),
        "skills": extract_skills(raw_text),
        "experience_years": extract_experience_years(raw_text),
        "raw_text": raw_text,
        "project_text": project_text,
    }

    if debug:
        print(f"\n[DEBUG] Parsed result for: {os.path.basename(file_path)}")
        print(f"  Name:       {result['name']}")
        print(f"  Email:      {result['email']}")
        print(f"  Skills:     {', '.join(result['skills'][:10])}{'...' if len(result['skills']) > 10 else ''}")
        print(f"  Experience: {result['experience_years']} years")
        print(f"  Project text length: {len(project_text)} chars")

    return result

