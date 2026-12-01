"""Dataset loading, cleaning and splits (stream S1).

Ports E1 Cell 2 (emails), E2 Cells 1-2 (URLs -> hosts) and E4 Cell 1 (rebuild with
identical splits). ``scripts/prepare_data.py`` is the command-line entry point.
"""
from .emails import (
                     EMAIL_HF_DATASET,
                     EXPECTED_EMAIL_SPLITS,
                     EXPECTED_EMAILS,
                     apply_email_split,
                     clean_emails,
                     load_raw_emails,
)
from .urls import EXPECTED_HOST_SPLITS, EXPECTED_HOSTS, build_hosts, canonicalize, clean_urls, load_raw_urls

__all__ = [
                     "EMAIL_HF_DATASET",
                     "EXPECTED_EMAILS",
                     "EXPECTED_EMAIL_SPLITS",
                     "EXPECTED_HOSTS",
                     "EXPECTED_HOST_SPLITS",
                     "apply_email_split",
                     "build_hosts",
                     "canonicalize",
                     "clean_emails",
                     "clean_urls",
                     "load_raw_emails",
                     "load_raw_urls",
]
