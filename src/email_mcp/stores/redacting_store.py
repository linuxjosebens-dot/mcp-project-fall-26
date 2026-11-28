
"""Step 5: hide email addresses and phone numbers in the text of emails.

RedactingStore wraps any other store. The server asks it for emails as
before, and it passes each result through redact() on the way out, so no
tool can return text that skipped redaction.

The people stay named: sender, to and cc are left as they are, so the model
can still say who wrote to whom. Only the subject, body and snippet are
redacted.
"""

import re


# An email address, such as jeff.skilling@enron.com.
EMAIL_ADDRESS = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

# North American phone numbers, such as 713-853-6161,
# 713.853.6161 or (713) 853-6161.
PHONE_NUMBER = re.compile(r"\(?\b\d{3}\)?[-. ]?\d{3}[-.]\d{4}\b")


def redact(text):
    """Return text with every email address and phone number replaced."""
    text = EMAIL_ADDRESS.sub("[email]", text)
    return PHONE_NUMBER.sub("[phone]", text)


class RedactingStore:
    """A store that redacts everything another store returns."""

    def __init__(self, store):
        self._store = store
        self.description = f"{store.description}, with personal details redacted"

    def search(self, query, limit):
        results = []
        for summary in self._store.search(query, limit):
            # Copy so the wrapped store's data is not changed.
            summary = dict(summary)
            summary["subject"] = redact(summary["subject"])
            summary["snippet"] = redact(summary["snippet"])
            results.append(summary)
        return results

    def get(self, email_id):
        email = self._store.get(email_id)
        if email is None:
            return None

        # Copy before changing the returned email.
        result = dict(email)
        result["subject"] = redact(result["subject"])
        result["body"] = redact(result["body"])
        return result
