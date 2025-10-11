import os
from typing import Optional, List

from dotenv import load_dotenv

# Load local env (non-fatal if missing)
load_dotenv(".env.local")

# ---------- Azure OpenAI ----------
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT", "")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")

# ---------- Core data columns / behavior ----------
SHEET_NAME: Optional[str] = "Written Feedback"   # or None for first sheet
ID_COL = "id"
TEXT_COL = "comment"
GROUP_COL: Optional[str] = "business_unit"

BATCH_SIZE = int(os.getenv("BATCH_SIZE", "5"))
TRUNCATE_CHARS = int(os.getenv("TRUNCATE_CHARS", "800"))
MAX_TAGS_PER_POLARITY = int(os.getenv("MAX_TAGS_PER_POLARITY", "5"))
SELF_CONSISTENCY_SAMPLES = int(os.getenv("SELF_CONSISTENCY_SAMPLES", "2"))

TOP_CANON_FOR_SUMMARY = int(os.getenv("TOP_CANON_FOR_SUMMARY", "40"))
TARGET_BULLETS = int(os.getenv("TARGET_BULLETS", "5"))

CONSENSUS_COLUMNS: List[str] = [
    "I see my Recruiter as a valuable consultative strategic partner.",
    "I meet with my recruiter early in the hiring process to discuss the process and strategy.",
    "My recruiter proactively provides a realistic view of the talent market.",
    "I believe that my recruiter clearly understands my program… and our unique hiring issues.",
    "I feel confident that my recruiter and I have a well-defined sourcing plan for…talent.",
    "My recruiter proactively provides me insights based on data and/or history of the role.",
    "My recruiter sets clear expectations with me on goals, roles, process, timeframes, [and] talent",
    "My recruiter regularly encourages my staff/me to generate referrals/attend recruiting activities",
    "I am provided resources/coaching/training that empower my staff/me to be effective interviewers",
    "My recruiter and I discuss opportunities to ensure a great candidate experience",
    "Our Talent Acquisition team’s priorities align well with our companies’s overall strategic priorities."
]
