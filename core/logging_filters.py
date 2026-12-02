"""Parola sıfırlama bağlantılarındaki token'ları uygulama loglarından çıkarır."""

import logging
import re


def redact_reset_urls(value):
    return re.sub(r'(/reset/)[^\s/?"\']+/[^\s/?"\']+', r'\1[hidden]/[hidden]', value)


class ResetTokenLogFilter(logging.Filter):
    def filter(self, record):
        if isinstance(record.msg, str):
            record.msg = redact_reset_urls(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(redact_reset_urls(value) if isinstance(value, str) else value for value in record.args)
        elif isinstance(record.args, dict):
            record.args = {key: redact_reset_urls(value) if isinstance(value, str) else value for key, value in record.args.items()}
        return True
