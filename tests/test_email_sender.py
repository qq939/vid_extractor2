import os
import unittest
from unittest.mock import patch, MagicMock, mock_open
import pytest
from src.email_sender import send_email

class TestEmailSender(unittest.TestCase):

    def setUp(self):
        self.env_patcher = patch.dict(os.environ, {
            "EMAIL_SENDER": "test_sender@example.com",
            "EMAIL_PASSWORD": "test_password",
            "SMTP_SERVER": "smtp.example.com",
            "SMTP_PORT": "465"
        })
        self.env_patcher.start()

    def tearDown(self):
        self.env_patcher.stop()

    @patch("src.email_sender.smtplib.SMTP_SSL")
    def test_send_email_success_no_attachment(self, mock_smtp_ssl):
        # Setup mock
        mock_server = MagicMock()
        mock_smtp_ssl.return_value.__enter__.return_value = mock_server

        # Execute
        result = send_email(
            subject="Test Subject",
            body="Test Body",
            to_email="939342547@qq.com"
        )

        # Verify
        self.assertTrue(result)
        mock_smtp_ssl.assert_called_with("smtp.example.com", 465)
        mock_server.login.assert_called_with("test_sender@example.com", "test_password")
        mock_server.send_message.assert_called()
        
        # Check args of send_message
        args, _ = mock_server.send_message.call_args
        msg = args[0]
        self.assertEqual(msg["Subject"], "Test Subject")
        self.assertEqual(msg["From"], "test_sender@example.com")
        self.assertEqual(msg["To"], "939342547@qq.com")

    @patch("src.email_sender.smtplib.SMTP_SSL")
    @patch("builtins.open", new_callable=mock_open, read_data=b"test data")
    @patch("os.path.exists", return_value=True)
    @patch("src.email_sender.mimetypes.guess_type")
    def test_send_email_success_with_attachment(self, mock_guess_type, mock_exists, mock_file, mock_smtp_ssl):
        # Setup mock
        mock_server = MagicMock()
        mock_smtp_ssl.return_value.__enter__.return_value = mock_server
        mock_guess_type.return_value = ("text/plain", None)

        # Execute
        result = send_email(
            subject="Test Attachment",
            body="Body with attachment",
            attachments=["/path/to/test.txt"]
        )

        # Verify
        self.assertTrue(result)
        mock_server.send_message.assert_called()
        args, _ = mock_server.send_message.call_args
        msg = args[0]
        
        # Verify attachment is present (multipart/mixed)
        self.assertTrue(msg.is_multipart())
        payloads = msg.get_payload()
        self.assertEqual(len(payloads), 2) # Body + Attachment

    @patch("src.email_sender.smtplib.SMTP_SSL")
    def test_send_email_failure(self, mock_smtp_ssl):
        # Setup mock to raise exception
        mock_smtp_ssl.side_effect = Exception("Connection failed")

        # Execute
        result = send_email("Subject", "Body")

        # Verify
        self.assertFalse(result)

    def test_missing_env_vars(self):
        # Clear env vars
        with patch.dict(os.environ, {}, clear=True):
            result = send_email("Subject", "Body")
            self.assertFalse(result)
