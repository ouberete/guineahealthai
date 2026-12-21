import time

from django.core.management.base import BaseCommand

from core.vectorization import process_next_vectorization_job


class Command(BaseCommand):
    help = "Process queued document vectorization jobs."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")
        parser.add_argument("--poll-interval", type=float, default=2.0)

    def handle(self, *args, **options):
        interval = options["poll_interval"]
        if interval < 0.2 or interval > 60:
            self.stderr.write(self.style.ERROR("--poll-interval must be between 0.2 and 60 seconds"))
            return
        self.stdout.write(self.style.SUCCESS("Vectorization worker started."))
        while True:
            processed = process_next_vectorization_job()
            if options["once"]:
                break
            if not processed:
                time.sleep(interval)
