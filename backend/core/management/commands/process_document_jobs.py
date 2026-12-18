import time

from django.core.management.base import BaseCommand, CommandError

from core.document_processing import process_next_document_job


class Command(BaseCommand):
    help = "Process queued document extraction and chunking jobs."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Process at most one job and exit.")
        parser.add_argument("--poll-interval", type=float, default=2.0)

    def handle(self, *args, **options):
        interval = options["poll_interval"]
        if interval < 0.2 or interval > 60:
            raise CommandError("--poll-interval must be between 0.2 and 60 seconds")

        self.stdout.write(self.style.SUCCESS("Document worker started."))
        while True:
            processed = process_next_document_job()
            if processed:
                self.stdout.write("A document job has been processed.")
            elif options["once"]:
                self.stdout.write("No queued document job.")
                return
            if options["once"]:
                return
            if not processed:
                time.sleep(interval)
