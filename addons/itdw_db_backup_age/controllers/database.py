# Part of the IT-DW Odoo Community Build. See LICENSE for details.
import datetime
import logging
import subprocess
import tempfile

import odoo
from odoo import http
from odoo.addons.web.controllers.database import (
    Database,
    _render_exception,
    verify_access,
)
from odoo.http import Response
from odoo.http.stream import content_disposition
from odoo.tools.misc import str2bool

_logger = logging.getLogger(__name__)

CHUNK_SIZE = 64 * 1024


def _age_recipients():
    value = odoo.tools.config.options.get("age_recipients") or ""
    return value.replace(",", " ").split()


class DatabaseAge(Database):
    @http.route("/web/database/backup", type="http", auth="none", methods=["POST"], csrf=False)
    def backup(self, master_pwd, name, backup_format="zip", filestore=True):
        recipients = _age_recipients()
        if not recipients:
            return super().backup(master_pwd, name, backup_format, filestore)
        dump_file = None
        try:
            verify_access(master_pwd)
            dump_file = tempfile.TemporaryFile()  # noqa: SIM115
            odoo.modules.db.dump(
                name,
                dump_file,
                backup_format=backup_format,
                with_filestore=str2bool(filestore),
            )
            dump_file.seek(0)
            ts = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d_%H-%M-%S")
            filename = f"{name}_{ts}.{backup_format}.age"
            headers = [
                ("Content-Type", "application/octet-stream; charset=binary"),
                ("Content-Disposition", content_disposition(filename)),
            ]
            cmd = ["age", "--encrypt"]
            for recipient in recipients:
                cmd += ["--recipient", recipient]
            proc = subprocess.Popen(cmd, stdin=dump_file, stdout=subprocess.PIPE)
        except Exception as e:
            if dump_file is not None:
                dump_file.close()
            e.error_response = _render_exception(e)
            raise

        def generate():
            try:
                while chunk := proc.stdout.read(CHUNK_SIZE):
                    yield chunk
            finally:
                proc.stdout.close()
                dump_file.close()
                rc = proc.wait()
            # Raising aborts the chunked response mid-stream, so the
            # client's download fails loudly instead of storing a
            # truncated file.
            if rc != 0:
                _logger.error("age exited with code %s", rc)
                raise RuntimeError(f"age exited with code {rc}")

        return Response(generate(), headers=headers, direct_passthrough=True)
