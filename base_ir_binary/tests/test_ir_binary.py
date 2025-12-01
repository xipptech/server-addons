# Copyright 2023 - TODAY, Escodoo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64

from odoo.tests import TransactionCase, tagged
from odoo.exceptions import MissingError, UserError

from odoo.addons.base_ir_binary.http import Stream


@tagged("post_install", "-at_install")
class TestIrBinary(TransactionCase):
    """Test cases for ir.binary model"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ir_binary = cls.env["ir.binary"]
        cls.test_data = b"test binary data"
        cls.test_data_b64 = base64.b64encode(cls.test_data)

    def test_01_find_record_by_xmlid(self):
        """Test finding a record by xmlid"""
        # Create a test attachment
        attachment = self.env["ir.attachment"].create(
            {
                "name": "test_attachment.xml",
                "type": "binary",
                "db_datas": self.test_data_b64,
            }
        )

        # Create xmlid
        self.env["ir.model.data"].create(
            {
                "name": "test_attachment",
                "module": "base",
                "model": "ir.attachment",
                "res_id": attachment.id,
            }
        )

        # Find by xmlid
        record = self.ir_binary._find_record(xmlid="base.test_attachment")
        self.assertEqual(record.id, attachment.id)

    def test_02_find_record_by_res_id(self):
        """Test finding a record by res_model and res_id"""
        attachment = self.env["ir.attachment"].create(
            {
                "name": "test_attachment.xml",
                "type": "binary",
                "db_datas": self.test_data_b64,
            }
        )

        record = self.ir_binary._find_record(
            res_model="ir.attachment", res_id=attachment.id
        )
        self.assertEqual(record.id, attachment.id)

    def test_03_find_record_not_found(self):
        """Test finding a non-existent record raises MissingError"""
        with self.assertRaises(MissingError):
            self.ir_binary._find_record(
                res_model="ir.attachment", res_id=999999999
            )

    def test_04_record_to_stream_from_attachment(self):
        """Test converting an attachment record to a stream"""
        attachment = self.env["ir.attachment"].create(
            {
                "name": "test_file.txt",
                "type": "binary",
                "db_datas": self.test_data_b64,
                "mimetype": "text/plain",
            }
        )

        stream = self.ir_binary._record_to_stream(attachment, "raw")
        self.assertIsInstance(stream, Stream)
        self.assertEqual(stream.type, "data")
        self.assertEqual(stream.data, self.test_data)

    def test_05_get_stream_from_binary_field(self):
        """Test getting a stream from a binary field"""
        # Create a partner with an image
        partner = self.env["res.partner"].create(
            {
                "name": "Test Partner",
                "image_1920": self.test_data_b64,
            }
        )

        stream = self.ir_binary._get_stream_from(partner, "image_1920")
        self.assertIsInstance(stream, Stream)
        self.assertEqual(stream.type, "data")

    def test_06_get_stream_from_with_filename(self):
        """Test getting a stream with custom filename"""
        attachment = self.env["ir.attachment"].create(
            {
                "name": "original_name.txt",
                "type": "binary",
                "db_datas": self.test_data_b64,
                "mimetype": "text/plain",
            }
        )

        stream = self.ir_binary._get_stream_from(
            attachment, "raw", filename="custom_name.txt"
        )
        self.assertEqual(stream.download_name, "custom_name.txt")

    def test_07_get_stream_from_with_filename_field(self):
        """Test getting a stream with filename from a field"""
        attachment = self.env["ir.attachment"].create(
            {
                "name": "test_file.txt",
                "type": "binary",
                "db_datas": self.test_data_b64,
                "mimetype": "text/plain",
            }
        )

        stream = self.ir_binary._get_stream_from(
            attachment, "raw", filename_field="name"
        )
        self.assertEqual(stream.download_name, "test_file.txt")

    def test_08_get_stream_from_invalid_field(self):
        """Test getting a stream from a non-existent field raises UserError"""
        partner = self.env["res.partner"].create({"name": "Test Partner"})

        with self.assertRaises(UserError):
            self.ir_binary._get_stream_from(partner, "non_existent_field")

    def test_09_get_stream_from_non_binary_field(self):
        """Test getting a stream from a non-binary field raises UserError"""
        partner = self.env["res.partner"].create({"name": "Test Partner"})

        with self.assertRaises(UserError):
            self.ir_binary._get_stream_from(partner, "name")

    def test_10_get_image_stream_from(self):
        """Test getting an image stream from a record"""
        # Create a partner with an image
        partner = self.env["res.partner"].create(
            {
                "name": "Test Partner",
                "image_1920": self.test_data_b64,
            }
        )

        stream = self.ir_binary._get_image_stream_from(partner, "image_1920")
        self.assertIsInstance(stream, Stream)

    def test_11_get_image_stream_from_with_resize(self):
        """Test getting an image stream with resize parameters"""
        # Create a partner with an image
        partner = self.env["res.partner"].create(
            {
                "name": "Test Partner",
                "image_1920": self.test_data_b64,
            }
        )

        stream = self.ir_binary._get_image_stream_from(
            partner, "image_1920", width=100, height=100
        )
        self.assertIsInstance(stream, Stream)
        # ETag should include resize parameters
        self.assertIn("100x100", stream.etag)

    def test_12_get_placeholder_stream(self):
        """Test getting a placeholder stream"""
        stream = self.ir_binary._get_placeholder_stream()
        self.assertIsInstance(stream, Stream)
        self.assertEqual(stream.type, "path")

    def test_13_get_placeholder_stream_custom_path(self):
        """Test getting a placeholder stream with custom path"""
        stream = self.ir_binary._get_placeholder_stream(
            "web/static/img/placeholder.png"
        )
        self.assertIsInstance(stream, Stream)

    def test_14_placeholder_method(self):
        """Test the _placeholder method"""
        placeholder_data = self.ir_binary._placeholder()
        self.assertIsInstance(placeholder_data, bytes)

    def test_15_record_to_stream_binary_field_attachment_false(self):
        """Test converting a binary field with attachment=False to stream"""
        # Create a model with a binary field (attachment=False by default)
        # We'll use a partner's comment field as an example
        # Actually, let's create a custom model or use an existing one
        # For now, let's test with attachment's raw field which is attachment=False
        attachment = self.env["ir.attachment"].create(
            {
                "name": "test_file.txt",
                "type": "binary",
                "db_datas": self.test_data_b64,
            }
        )

        # raw field is attachment=False, so it should use from_binary_field
        stream = self.ir_binary._record_to_stream(attachment, "raw")
        self.assertIsInstance(stream, Stream)

