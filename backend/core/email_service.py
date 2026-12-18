from html import unescape

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags


class EmailService:
    """Centralise l'envoi des e-mails transactionnels de l'application."""

    @staticmethod
    def send_template(subject, template_name, context, recipients):
        html_message = render_to_string(template_name, context)
        plain_message = unescape(strip_tags(html_message))
        message = EmailMultiAlternatives(
            subject=subject,
            body=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=recipients,
        )
        message.attach_alternative(html_message, "text/html")
        sent = message.send(fail_silently=False)
        if sent != 1:
            raise RuntimeError("Le backend e-mail n'a pas accepté le message. Vérifiez sa configuration.")
        return sent
