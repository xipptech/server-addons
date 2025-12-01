# Copyright 2023 - TODAY, Escodoo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import os
import tempfile

from odoo.tests import TransactionCase, tagged
from odoo.exceptions import UserError

from odoo.addons.base_ir_binary.misc import replace_exceptions, file_path


@tagged("post_install", "-at_install")
class TestMisc(TransactionCase):
    """Test cases for misc utilities"""

    def test_01_replace_exceptions_as_decorator(self):
        """Test replace_exceptions as a decorator"""
        @replace_exceptions(ValueError, by=UserError("Custom error"))
        def test_function():
            raise ValueError("Original error")

        with self.assertRaises(UserError) as cm:
            test_function()

        self.assertIn("Custom error", str(cm.exception))

    def test_02_replace_exceptions_as_context_manager(self):
        """Test replace_exceptions as a context manager"""
        with replace_exceptions(ValueError, by=UserError("Custom error")):
            raise ValueError("Original error")

        # The exception should have been replaced
        # We need to catch it
        try:
            with replace_exceptions(ValueError, by=UserError("Custom error")):
                raise ValueError("Original error")
        except UserError as e:
            self.assertIn("Custom error", str(e))

    def test_03_replace_exceptions_multiple_exceptions(self):
        """Test replace_exceptions with multiple exception types"""
        @replace_exceptions(ValueError, TypeError, by=UserError("Custom error"))
        def test_function(raise_type):
            if raise_type == ValueError:
                raise ValueError("Value error")
            elif raise_type == TypeError:
                raise TypeError("Type error")

        with self.assertRaises(UserError):
            test_function(ValueError)

        with self.assertRaises(UserError):
            test_function(TypeError)

    def test_04_replace_exceptions_no_exception(self):
        """Test replace_exceptions when no exception is raised"""
        @replace_exceptions(ValueError, by=UserError("Custom error"))
        def test_function():
            return "success"

        result = test_function()
        self.assertEqual(result, "success")

    def test_05_replace_exceptions_wrong_exception_type(self):
        """Test replace_exceptions with wrong exception type"""
        with self.assertRaises(TypeError):
            replace_exceptions(str, by=UserError("Custom error"))

    def test_06_replace_exceptions_missing_exceptions(self):
        """Test replace_exceptions without exceptions"""
        with self.assertRaises(ValueError):
            replace_exceptions(by=UserError("Custom error"))

    def test_07_file_path_relative_path(self):
        """Test file_path with a relative path"""
        # Test with a known addon file
        path = file_path("web/static/img/placeholder.png")
        self.assertTrue(os.path.exists(path))
        self.assertTrue(path.endswith("placeholder.png"))

    def test_08_file_path_with_filter_ext(self):
        """Test file_path with extension filter"""
        # Test with correct extension
        path = file_path("web/static/img/placeholder.png", filter_ext=(".png", ".jpg"))
        self.assertTrue(os.path.exists(path))

        # Test with wrong extension
        with self.assertRaises(ValueError):
            file_path("web/static/img/placeholder.png", filter_ext=(".txt",))

    def test_09_file_path_not_found(self):
        """Test file_path with non-existent file"""
        with self.assertRaises(FileNotFoundError):
            file_path("non_existent_module/non_existent_file.txt")

    def test_10_file_path_absolute_path(self):
        """Test file_path with absolute path"""
        # Create a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp_file:
            tmp_file.write(b"test content")
            tmp_path = tmp_file.name

        try:
            # Test with absolute path
            result_path = file_path(tmp_path)
            self.assertEqual(result_path, tmp_path)
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def test_11_file_path_with_env(self):
        """Test file_path with environment parameter"""
        # Test with env parameter (should work the same)
        path = file_path("web/static/img/placeholder.png", env=self.env)
        self.assertTrue(os.path.exists(path))

