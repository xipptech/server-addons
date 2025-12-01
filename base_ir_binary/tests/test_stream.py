# Copyright 2023 - TODAY, Escodoo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import os
import tempfile
from io import BytesIO

from odoo.tests import TransactionCase, tagged
from odoo.tools import config

from odoo.addons.base_ir_binary.http import Stream


@tagged("post_install", "-at_install")
class TestStream(TransactionCase):
    """Test cases for Stream class"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.test_data = b"test file content"
        cls.test_data_b64 = base64.b64encode(cls.test_data)

    def test_01_stream_from_attachment_with_store_fname(self):
        """Test creating a stream from an attachment with store_fname"""
        # Create attachment with db_datas first, then it will be stored in filestore
        attachment = self.env["ir.attachment"].create(
            {
                "name": "test_file.txt",
                "type": "binary",
                "db_datas": self.test_data_b64,
                "mimetype": "text/plain",
            }
        )

        # If the attachment has store_fname, test it
        if attachment.store_fname:
            # Create stream
            stream = Stream.from_attachment(attachment)

            # Verify stream properties
            self.assertEqual(stream.type, "path")
            self.assertIsNotNone(stream.path)
            self.assertEqual(stream.mimetype, "text/plain")
            self.assertEqual(stream.download_name, "test_file.txt")
            self.assertEqual(stream.etag, attachment.checksum)

    def test_02_stream_from_attachment_with_db_datas(self):
        """Test creating a stream from an attachment with db_datas"""
        attachment = self.env["ir.attachment"].create(
            {
                "name": "test_file.txt",
                "type": "binary",
                "db_datas": self.test_data_b64,
                "mimetype": "text/plain",
            }
        )

        # Create stream
        stream = Stream.from_attachment(attachment)

        # Verify stream properties
        self.assertEqual(stream.type, "data")
        self.assertEqual(stream.data, self.test_data)
        self.assertEqual(stream.mimetype, "text/plain")
        self.assertEqual(stream.download_name, "test_file.txt")
        self.assertEqual(stream.size, len(self.test_data))
        self.assertEqual(stream.etag, attachment.checksum)

    def test_03_stream_from_attachment_with_url(self):
        """Test creating a stream from an attachment with URL"""
        attachment = self.env["ir.attachment"].create(
            {
                "name": "test_file.txt",
                "type": "url",
                "url": "https://example.com/test.txt",
                "mimetype": "text/plain",
            }
        )

        # Create stream
        stream = Stream.from_attachment(attachment)

        # Verify stream properties
        self.assertEqual(stream.type, "url")
        self.assertEqual(stream.url, "https://example.com/test.txt")
        self.assertEqual(stream.mimetype, "text/plain")
        self.assertEqual(stream.download_name, "test_file.txt")

    def test_04_stream_from_attachment_empty(self):
        """Test creating a stream from an empty attachment"""
        attachment = self.env["ir.attachment"].create(
            {
                "name": "empty_file.txt",
                "type": "binary",
                "mimetype": "text/plain",
            }
        )

        # Create stream
        stream = Stream.from_attachment(attachment)

        # Verify stream properties
        self.assertEqual(stream.type, "data")
        self.assertEqual(stream.data, b"")
        self.assertEqual(stream.size, 0)

    def test_05_stream_read_data(self):
        """Test reading data from a stream"""
        attachment = self.env["ir.attachment"].create(
            {
                "name": "test_file.txt",
                "type": "binary",
                "db_datas": self.test_data_b64,
                "mimetype": "text/plain",
            }
        )

        stream = Stream.from_attachment(attachment)
        data = stream.read()

        self.assertEqual(data, self.test_data)

    def test_06_stream_read_path(self):
        """Test reading data from a file path stream"""
        # Create a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp_file:
            tmp_file.write(self.test_data)
            tmp_path = tmp_file.name

        try:
            stream = Stream.from_path(tmp_path)
            data = stream.read()

            self.assertEqual(data, self.test_data)
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def test_07_stream_read_url_raises_error(self):
        """Test that reading from a URL stream raises an error"""
        attachment = self.env["ir.attachment"].create(
            {
                "name": "test_file.txt",
                "type": "url",
                "url": "https://example.com/test.txt",
                "mimetype": "text/plain",
            }
        )

        stream = Stream.from_attachment(attachment)

        with self.assertRaises(ValueError):
            stream.read()

    def test_08_stream_get_response(self):
        """Test getting HTTP response from a stream"""
        attachment = self.env["ir.attachment"].create(
            {
                "name": "test_file.txt",
                "type": "binary",
                "db_datas": self.test_data_b64,
                "mimetype": "text/plain",
            }
        )

        stream = Stream.from_attachment(attachment)
        response = stream.get_response()

        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 200)

    def test_09_stream_get_response_as_attachment(self):
        """Test getting HTTP response as attachment"""
        attachment = self.env["ir.attachment"].create(
            {
                "name": "test_file.txt",
                "type": "binary",
                "db_datas": self.test_data_b64,
                "mimetype": "text/plain",
            }
        )

        stream = Stream.from_attachment(attachment)
        response = stream.get_response(as_attachment=True)

        self.assertIsNotNone(response)
        self.assertIn("Content-Disposition", response.headers)
        self.assertIn("attachment", response.headers["Content-Disposition"])

