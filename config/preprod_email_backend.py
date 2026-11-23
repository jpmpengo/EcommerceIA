from django.conf import settings
from django.core.mail.backends.smtp import EmailBackend as SMTPEmailBackend


class PreprodEmailBackend(SMTPEmailBackend):
    def send_messages(self, email_messages):
        messages = list(email_messages or [])
        allowed = settings.ORDER_RECEPTION_TEST_EMAIL.strip().lower()
        if allowed != "jpmpengo@yahoo.fr":
            raise ValueError("Destinataire de test non autorise")
        for message in messages:
            message.to = [allowed]
            message.cc = []
            message.bcc = []
        return super().send_messages(messages)
