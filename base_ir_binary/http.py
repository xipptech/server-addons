import base64
import contextlib
import os
from io import BytesIO
from os.path import join as opj
from pathlib import Path
from zlib import adler32

import werkzeug.security

from odoo.http import STATIC_CACHE_LONG, Response, request, root, Stream as BaseStream
from odoo.tools import config, file_path

try:
    from werkzeug.utils import send_file as _send_file
except ImportError:
    from odoo.tools._vendor.send_file import send_file as _send_file


# Extend Odoo 18's Stream class to add from_attachment method
def _from_attachment(cls, attachment):
    """Create a :class:`~Stream`: from an ir.attachment record."""
    attachment.ensure_one()

    self = cls(
        mimetype=attachment.mimetype,
        download_name=attachment.name,
        conditional=True,
        etag=attachment.checksum,
    )

    if attachment.store_fname:
        self.type = "path"
        self.path = werkzeug.security.safe_join(
            os.path.abspath(config.filestore(request.db)), attachment.store_fname
        )
        stat = os.stat(self.path)
        self.last_modified = stat.st_mtime
        self.size = stat.st_size

    elif attachment.db_datas:
        self.type = "data"
        self.data = attachment.raw
        self.last_modified = attachment.write_date if attachment._log_access else None
        self.size = len(self.data)

    elif attachment.url:
        # When the URL targets a file located in an addon, assume it
        # is a path to the resource. It saves an indirection and
        # stream the file right away.
        static_path = root.get_static_file(
            attachment.url, host=request.httprequest.environ.get("HTTP_HOST", "")
        )
        if static_path:
            self = cls.from_path(static_path)
        else:
            self.type = "url"
            self.url = attachment.url

    else:
        self.type = "data"
        self.data = b""
        self.size = 0

    return self


# Monkey-patch BaseStream to add from_attachment method
BaseStream.from_attachment = classmethod(_from_attachment)

# Export Stream as an alias to BaseStream for backward compatibility
Stream = BaseStream
